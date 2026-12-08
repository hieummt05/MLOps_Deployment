"""Routing workflows; HTTP handling is in api.routes."""

from time import monotonic
from clients.model import predict as model_predict
from requests.exceptions import RequestException
from clients.model import predict_checked
from sqlalchemy.orm import Session
from core.config import (
    AUTO_CONF_THRESHOLD,
    AUTO_ESCALATION_NEXT,
    MODEL_API_URL,
    ROUTER_URL,
    TIER_LADDER,
    TIER_URLS,
    USE_LEARNED_ROUTER,
)
from repositories import routing as repository
from repositories.system_config import find_system_config


def get_current_model_url(db: Session):
    cfg = find_system_config(db)
    return cfg.model_url if cfg else MODEL_API_URL


def resolve_project_routing(project_id, db: Session):
    """Resolve the effective routing for a request. Per-workspace config takes
    precedence: a project runs in manual mode (a fixed tier) or auto mode
    (difficulty router + confidence cascade). The global SystemConfig is used for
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
    manual_url = TIER_URLS.get(model_key, MODEL_API_URL)
    return apply_mode, manual_url, model_key


def route_difficulty_heuristic(review_text: str) -> str:
    """Fallback difficulty classifier (length + negation/contrast cues), used when
    the learned router service is unreachable or disabled."""
    t = (review_text or "").strip().lower()
    n = len(t.split())
    negation = any(
        k in f" {t} "
        for k in (
            " not ",
            "n't",
            " no ",
            " never ",
            " but ",
            " however",
            " although",
            " mixed",
        )
    )
    if n <= 6 and not negation:
        return "basic"
    if n <= 20 and not negation:
        return "standard"
    if negation or n <= 40:
        return "pro"
    return "premium"


def route_difficulty(review_text: str) -> str:
    """Pick the cheapest START tier for a comment. Prefers the learned router
    service (Sentiment_Router_Model); falls back to the heuristic on any error."""
    if USE_LEARNED_ROUTER:
        try:
            res = model_predict(ROUTER_URL, review_text, "default", timeout=5)
            tier = res.get("tier")
            if tier in TIER_LADDER:
                return tier
        except Exception as e:
            print(f"⚠️ [ROUTER] learned router unreachable, using heuristic: {e}")
    return route_difficulty_heuristic(review_text)


def call_tier(tier: str, review_text: str, pid_param: str) -> dict:
    url = TIER_URLS.get(tier, MODEL_API_URL)
    return model_predict(url, review_text, pid_param, timeout=10)


def auto_route_predict(review_text: str, pid_param: str) -> dict:
    """Predict from the router's start tier, escalating on low confidence.

    AUTO_ESCALATION_NEXT is the source of truth for jumps (the existing default
    is basic -> standard -> vip). Preserve per-tier thresholds from config.
    Return the final model response plus the actual routing path.
    """
    start = route_difficulty(review_text)
    path = []
    result = {"sentiment": "neutral", "confidence": 0.0}
    tier = start
    seen = set()
    while tier and tier not in seen:
        seen.add(tier)
        try:
            res = call_tier(tier, review_text, pid_param)
        except Exception as e:
            res = {
                "sentiment": "neutral",
                "confidence": 0.0,
                "error": f"tier_unreachable: {e}",
            }
        conf = res.get("confidence", 0.0) or 0.0
        path.append({"tier": tier, "confidence": round(float(conf), 4)})
        result = res
        if conf >= AUTO_CONF_THRESHOLD.get(tier, 0.0):
            break
        tier = AUTO_ESCALATION_NEXT.get(tier)  # skip-level jump (None -> stop)
    result = dict(result)
    result["auto_routing"] = {
        "router_start": start,
        "final_tier": path[-1]["tier"] if path else start,
        "escalations": max(0, len(path) - 1),
        "path": path,
    }
    return result

class TierUnavailable(Exception):
    pass


def predict_two_tier(call_model, accept_basic, *, time_left=lambda: True):
    attempted = []

    def finish(result, tier, status="ok"):
        return {
            **result,
            "status": status,
            "routing": {
                "attempted_tiers": attempted.copy(),
                "final_tier": tier,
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

        labels = result["emotion_labels"]
        if not isinstance(labels, list) or not labels:
            raise TierUnavailable(f"{tier}: emotion_labels must be a non-empty list")
    except (RequestException, ValueError) as exc:
        raise TierUnavailable(f"Không lấy được dự đoán từ {tier}") from exc

    return result

def should_accept_basic(result: dict) -> bool:
    # Until a validation-calibrated policy is released, try VIP.
    return False


def predict_review_two_tier(review, project_id, *, accept_basic=None):
    # One monotonic model-call budget shared by API and worker. Requests' socket
    # timeout is not a hard interrupt: discard a response that arrived too late.
    deadline = monotonic() + 5

    def call_model(tier):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TierUnavailable("Serving deadline exhausted")
        result = call_emotion_tier(tier, review, project_id, timeout=min(3, remaining))
        if monotonic() > deadline:
            raise TierUnavailable(f"{tier}: response after deadline")
        return result

    policy = should_accept_basic if accept_basic is None else accept_basic
    return predict_two_tier(call_model, policy, time_left=lambda: monotonic() < deadline)
