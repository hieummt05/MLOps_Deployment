"""Existing PostgreSQL/MySQL tables, without engine creation at import."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base

Base = declarative_base()
BaseHitl = declarative_base()


class HitlComment(BaseHitl):
    __tablename__ = "hitl_comments"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, index=True)
    text = Column(String(1000))
    sentiment_label = Column(String(50))
    auditor_username = Column(String(100))
    audit_notes = Column(String(1000))
    timestamp = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="user")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    username = Column(String)
    action = Column(String)
    details = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)
    project_id = Column(Integer, nullable=True)


class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String, unique=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(String)
    api_key = Column(String, unique=True, index=True)
    owner_id = Column(Integer, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    slack_webhook = Column(String, nullable=True)
    support_email = Column(String, nullable=True)
    source_epoch = Column(String, nullable=False, default="initial")
    monitor_strategy = Column(String, nullable=True)  # "crawler", "webhook"
    apply_mode = Column(
        String, default="manual"
    )  # per-workspace routing: manual | auto
    model_key = Column(
        String, default="basic"
    )  # per-workspace selected tier (manual mode)


class AlertRule(Base):
    __tablename__ = "alert_rules"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, index=True)
    name = Column(String)
    threshold = Column(Integer)
    channel = Column(String)
    destination = Column(String)


class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, index=True)
    review_text = Column(String)
    sentiment_score = Column(String)
    status = Column(String, default="Open")
    created_at = Column(DateTime, default=datetime.utcnow)
    assigned_to = Column(String, nullable=True)


class DataSource(Base):
    __tablename__ = "data_sources"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, index=True)
    platform = Column(String)
    app_id = Column(String)
    schedule = Column(String, default="daily")
    status = Column(String, default="active")


class SystemConfig(Base):
    __tablename__ = "system_config"
    id = Column(Integer, primary_key=True)
    current_model_key = Column(
        String, default="basic"
    )  # basic, pro, vip
    model_url = Column(String, default="http://model-service:8000")
    apply_mode = Column(String, default="manual")  # manual | auto
