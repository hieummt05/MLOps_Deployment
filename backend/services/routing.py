"""Routing workflows; HTTP handling is in api.routes."""

from clients.model import predict as model_predict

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


def get_current_model_url(db: Session):
    cfg = repository.find_system_config(db)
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
    cfg = repository.find_system_config(db)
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
