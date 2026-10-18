"""Notifications workflows; HTTP handling is in api.routes."""

from repositories import predictions as prediction_repository

from fastapi import HTTPException
from sqlalchemy.orm import Session
from db.models import AlertRule, Project, User
from clients import http as requests
from services.access import verify_project_access
from repositories import notifications as repository
from clients.notifications import send_email
from db.runtime import redis_client


def check_and_trigger_alerts(pid: int, db_session: Session):
    # 1. Calculate current negativity rate (last 100 items)
    cursor = (
        prediction_repository.find({"project_id": {"$in": [pid, str(pid)]}})
        .sort("timestamp", -1)
        .limit(100)
    )
    history = list(cursor)
    if len(history) < 10:
        return  # Need some baseline

    neg_count = sum(
        1
        for item in history
        if (item.get("sentiment_corrected") or item.get("sentiment")) == "negative"
    )
    neg_rate = (neg_count / len(history)) * 100

    # 2. Get Rules
    rules = repository.list_alert_rule_for_project(db_session, pid)
    project = repository.find_project_by_id(db_session, pid)
    if not project:
        return

    r_client = redis_client()
    for rule in rules:
        if neg_rate >= rule.threshold:
            # Check cooldown in Redis (key: alert_cooldown_{rule_id})
            cooldown_key = f"alert_cooldown_{rule.id}"
            if not r_client.get(cooldown_key):
                # Trigger Alert
                msg = f"⚠️ *[THRESHOLD BREACH]* for project *{project.name}*\nRule: {rule.name}\nCurrent Negativity: {neg_rate:.1f}%\nThreshold: {rule.threshold}%"

                if project.slack_webhook:
                    try:
                        requests.post(
                            project.slack_webhook, json={"text": msg}, timeout=5
                        )
                    except:
                        pass

                if project.support_email:
                    send_email(
                        project.support_email,
                        f"⚠️ Alert: Threshold Breached for {project.name}",
                        msg + "\n\nPlease check the dashboard.",
                    )

                # Set 30 min cooldown to avoid spam
                r_client.setex(cooldown_key, 1800, "active")


def get_alerts(project_id: int, db: Session = None, current_user: User = None):
    verify_project_access(project_id, current_user, db)
    return repository.list_alert_rule_for_project(db, project_id)


def create_alert(
    project_id: int,
    name: str,
    threshold: int,
    channel: str,
    db: Session = None,
    current_user: User = None,
):
    verify_project_access(project_id, current_user, db)
    rule = AlertRule(
        project_id=project_id, name=name, threshold=threshold, channel=channel
    )
    db.add(rule)
    db.commit()
    return rule


def delete_alert(alert_id: int, db: Session = None, current_user: User = None):
    rule = repository.find_alert_rule_by_id(alert_id, db)
    if not rule:
        raise HTTPException(status_code=404)
    verify_project_access(rule.project_id, current_user, db)
    db.delete(rule)
    db.commit()
    return {"status": "success"}


def test_alert_rule(alert_id: int, db: Session = None, current_user: User = None):
    rule = repository.find_alert_rule_by_id(alert_id, db)
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    p = verify_project_access(rule.project_id, current_user, db)

    msg = f"🧪 *[TEST ALERT]* Triggered for *{p.name}*\nRule: {rule.name} (Threshold: {rule.threshold}%)"

    slack_success = False
    if p.slack_webhook:
        try:
            res = requests.post(p.slack_webhook, json={"text": msg}, timeout=5)
            slack_success = res.status_code == 200
        except:
            pass

    email_success = False
    if p.support_email:
        email_success = send_email(
            p.support_email,
            f"🧪 Test Alert: {p.name}",
            f"This is a test notification for your alert rule: {rule.name}\n\nProject: {p.name}\nThreshold: {rule.threshold}%",
        )

    return {
        "status": "success",
        "slack_notified": slack_success,
        "email_notified": email_success,
        "details": f"Attempted Slack: {bool(p.slack_webhook)}, Email: {bool(p.support_email)}",
    }


def get_tickets(project_id: int, db: Session = None, current_user: User = None):
    verify_project_access(project_id, current_user, db)
    return repository.list_ticket_for_project(db, project_id)


def forward_tickets_to_support(
    project_id: int, db: Session = None, current_user: User = None
):
    p = verify_project_access(project_id, current_user, db)
    if not p.support_email:
        raise HTTPException(status_code=400, detail="Support email not configured")

    # Fetch 100 most recent negative comments
    cursor = (
        prediction_repository.find(
            {
                "project_id": {"$in": [project_id, str(project_id)]},
                "sentiment": "negative",
            }
        )
        .sort("timestamp", -1)
        .limit(100)
    )

    negative_feedbacks = list(cursor)
    if not negative_feedbacks:
        return {"status": "success", "message": "No negative feedback found to forward"}

    report_body = f"Critical Sentiment Report for {p.name}\n"
    report_body += "=" * 40 + "\n\n"
    for i, f in enumerate(negative_feedbacks, 1):
        ts = (
            f.get("timestamp").strftime("%Y-%m-%d %H:%M")
            if f.get("timestamp") and hasattr(f.get("timestamp"), "strftime")
            else "N/A"
        )
        report_body += f"{i}. [{ts}] Rating: {f.get('rating', 'N/A')}\n"
        report_body += f"   Text: {f.get('text')}\n\n"

    success = send_email(
        p.support_email, f"🚨 Critical Feedback Batch: {p.name}", report_body
    )

    if p.slack_webhook:
        try:
            requests.post(
                p.slack_webhook,
                json={
                    "text": f"✅ Forwarded {len(negative_feedbacks)} negative comments to support: {p.support_email}"
                },
            )
        except:
            pass

    return {
        "status": "success",
        "forwarded_count": len(negative_feedbacks),
        "email_sent": success,
    }
