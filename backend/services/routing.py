"""Routing workflows; HTTP handling is in api.routes."""

from services.prediction_fields import emotion_of
from time import monotonic, sleep
from random import uniform
import re
import os
import json
from requests.exceptions import RequestException
from clients.model import predict_checked
from sqlalchemy.orm import Session
from core.config import (
    ROUTER_URL,
    TIER_URLS,
)
from repositories import routing as repository
from repositories.system_config import find_system_config


def get_current_model_url(db: Session):
    cfg = find_system_config(db)
    return TIER_URLS[active_tier(cfg.current_model_key if cfg else "basic")]


def active_tier(key):
    # Legacy database rows may still point at retired services.
    return key if key in TIER_URLS else "basic"


def resolve_project_routing(project_id, db: Session):
    """Resolve the effective routing for a request. Per-workspace config takes
    precedence: a project runs in manual mode (a fixed tier) or auto mode
    (Basic → VIP). The global SystemConfig is used for
    the global hub (project_id 0) or a project with no explicit selection yet.
    Returns (apply_mode, manual_url, manual_tier)."""
    try:
        pid_int = int(project_id)
    except (TypeError, ValueError):
        pid_int = 0
    proj = repository.find_project_by_id(db, pid_int) if pid_int != 0 else None
    cfg = find_system_config(db)
    if proj is not None and getattr(proj, "apply_mode", None):
        apply_mode = proj.apply_mode
        model_key = proj.model_key or (cfg.current_model_key if cfg else "basic")
    else:
        apply_mode = getattr(cfg, "apply_mode", "manual") if cfg else "manual"
        model_key = cfg.current_model_key if cfg else "basic"
    model_key = active_tier(model_key)
    return apply_mode, TIER_URLS[model_key], model_key


class TierUnavailable(Exception):
    pass


def batch_tier(predict, tier, review, project_id, *, timeout=3):
    """Retry rejected requests only. Never re-route or replay an ambiguous timeout."""
    deadline = monotonic() + timeout
    remaining = timeout
    for attempt in range(5):
        try:
            return predict(tier, review, project_id, timeout=remaining)
        except TierUnavailable as exc:
            response = getattr(exc.__cause__, "response", None)
            if getattr(response, "status_code", None) != 429 or attempt == 4:
                raise
            delay = uniform(0.05, 0.10) * (2 ** attempt)
            retry_after = response.headers.get("Retry-After")
            if retry_after:
                if not retry_after.isdecimal():
                    raise
                delay = max(delay, float(retry_after))
            if monotonic() + delay >= deadline:
                raise
            sleep(delay)
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise


def auto_route_predict(review_text: str, pid_param: str) -> dict:
    """Bulk only: select once and run exactly one emotion model."""
    try:
        choice = predict_checked(ROUTER_URL, review_text, pid_param, timeout=3)
    except (RequestException, ValueError) as exc:
        raise TierUnavailable("Bulk router unavailable") from exc
    tier = choice.get("tier") if isinstance(choice, dict) else None
    if not isinstance(tier, str) or tier not in TIER_URLS:
        raise TierUnavailable("Bulk router returned an invalid tier")
    result = batch_tier(call_emotion_tier, tier, review_text, pid_param)
    return {
        **result, "status": "ok",
        "routing": {"attempted_tiers": [tier], "final_tier": tier,
                    "router_version": choice.get("router_version")},
    }


BASIC_THRESHOLD = 0.95  # fallback when a pair has no validated override
PAIR_THRESHOLDS = json.loads(os.getenv("AUTO_PAIR_THRESHOLDS","{}"))
VIP_VERSION = os.getenv("AUTO_VIP_VERSION","single-50k-v1")


def threshold_for(result):
    key = str(result.get("model_version")) + ":" + VIP_VERSION
    value=PAIR_THRESHOLDS.get(key,BASIC_THRESHOLD)
    return value if type(value) in (float,int) and 0<=value<=1 else BASIC_THRESHOLD


def basic_score(result):
    score = result.get("confidence")
    if (re.fullmatch(r"single-50k-v[1-9][0-9]*", str(result.get("model_version")))
            and result.get("tier") == "basic"
            and result.get("confidence_source") == "uncalibrated_single_label"
            and type(score) in (float, int) and 0 <= score <= 1):
        return score
    return None


def predict_two_tier(call_model, accept_basic, *, time_left=lambda: True):
    attempted = []

    def finish(result, tier, status="ok"):
        score = basic_score(basic or {})
        return {
            **result,
            "status": status,
            "routing": {
                "attempted_tiers": attempted.copy(),
                "final_tier": tier,
                **({"basic_score": score, "threshold": threshold_for(basic)}
                   if score is not None and accept_basic is should_accept_basic else {}),
            },
        }

    attempted.append("basic")
    try:
        basic = call_model("basic")
    except TierUnavailable:
        basic = None

    if basic is not None and accept_basic(basic):
        return finish(basic, "basic")

    if not time_left():
        if basic is not None:
            return finish(basic, "basic", status="degraded")
        raise TierUnavailable("Serving deadline exhausted")
    attempted.append("vip")
    try:
        vip = call_model("vip")
    except TierUnavailable:
        if basic is not None:
            return finish(basic, "basic", status="degraded")
        raise TierUnavailable("Neither tier returned a valid prediction")

    return finish(vip, "vip")

def call_emotion_tier(tier, review, project_id, *, timeout=3):
    url = TIER_URLS[tier]

    try:
        result = predict_checked(url, review, project_id, timeout=timeout)

        if not isinstance(result, dict) or "emotion_labels" not in result:
            raise TierUnavailable(f"{tier}: model response is missing emotion_labels")

        if result.get("tier", tier) != tier:
            raise TierUnavailable(f"{tier}: unexpected tier in response")
        emotion = emotion_of(result)
        if not emotion or result.get("task", "single_label_emotion") != "single_label_emotion":
            raise TierUnavailable(f"{tier}: expected exactly one valid emotion")
        result = {k: v for k, v in result.items() if not k.startswith("sentiment")}
        result["emotion"] = emotion
    except (RequestException, ValueError) as exc:
        raise TierUnavailable(f"Không lấy được dự đoán từ {tier}") from exc

    return result

def should_accept_basic(result: dict) -> bool:
    # Frozen validation policy for this bundle only; unknown versions keep the old fallback.
    score = basic_score(result)
    return score is not None and score >= threshold_for(result)


def predict_review_two_tier(review, project_id, *, accept_basic=None):
    # One monotonic model-call budget shared by API and worker. Requests' socket
    # timeout is not a hard interrupt: discard a response that arrived too late.
    started=monotonic()
    deadline = started + 5
    basic_seen=None

    def call_model(tier):
        nonlocal basic_seen
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TierUnavailable("Serving deadline exhausted")
        result = call_emotion_tier(tier, review, project_id, timeout=min(3, remaining))
        if monotonic() > deadline:
            raise TierUnavailable(f"{tier}: response after deadline")
        if tier=="basic":
            basic_seen=result
        return result

    policy = should_accept_basic if accept_basic is None else accept_basic
    result=predict_two_tier(call_model, policy, time_left=lambda: monotonic() < deadline)
    route=result["routing"]
    route["total_ms"]=round((monotonic()-started)*1000,2)
    route["reason"]=("basic_unavailable" if not basic_seen else
        "basic_accepted" if route["attempted_tiers"]==["basic"] and result["status"]=="ok" else
        "unverified_score" if basic_score(basic_seen) is None else "below_threshold")
    return result
