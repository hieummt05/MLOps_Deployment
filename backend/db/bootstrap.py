"""Existing schema/bootstrap operations, run explicitly during app startup."""

import uuid
import secrets
from sqlalchemy import text
from core import config
from core.security import pwd_context, validate_admin_password
from db.models import *
from db.runtime import SessionLocal, preds_log_col, mongo_db, runtime


def ensure_admin(db):
    """Create an explicitly configured admin, never overwrite an existing account."""
    username = config.BOOTSTRAP_ADMIN_USERNAME.strip()
    if not username:
        raise RuntimeError("BOOTSTRAP_ADMIN_USERNAME must not be empty")
    admin = db.query(User).filter(User.username == username).first()
    if admin is not None:
        if admin.role != "admin":
            raise RuntimeError("Configured bootstrap account is not an admin")
        return admin
    try:
        validate_admin_password(config.BOOTSTRAP_ADMIN_PASSWORD)
    except ValueError:
        raise RuntimeError(
            "Set BOOTSTRAP_ADMIN_PASSWORD for the first startup: "
            "12+ characters, at most 72 UTF-8 bytes"
        ) from None
    admin = User(
        username=username,
        hashed_password=pwd_context.hash(config.BOOTSTRAP_ADMIN_PASSWORD),
        role="admin",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def ensure_training_index(collection):
    # Install the replacement before retiring only our legacy cross-project constraint.
    keys = [("project_id", 1), ("source", 1), ("dataset_name", 1), ("text", 1)]
    collection.create_index(keys, name="training_per_workspace", unique=True)
    old = collection.index_information().get("text_1_dataset_name_1", {})
    if old.get("unique") and old.get("key") == [("text", 1), ("dataset_name", 1)]:
        collection.drop_index("text_1_dataset_name_1")


def migrate_db():
    db = SessionLocal()
    try:
        db.execute(text("ALTER TABLE projects ADD COLUMN IF NOT EXISTS source_epoch VARCHAR NOT NULL DEFAULT 'initial'"))
        db.commit()
        preds_log_col.create_index([(k,1) for k in ("project_id","source_epoch","platform","app_id","store_review_id")],
            unique=True,partialFilterExpression={"store_review_id":{"$exists":True}},name="per_source_review")
        ensure_training_index(mongo_db["training_datasets"])

        # Add columns if missing
        for col in [
            "uuid",
            "api_key",
            "slack_webhook",
            "support_email",
            "monitor_strategy",
        ]:
            try:
                db.execute(text(f"ALTER TABLE projects ADD COLUMN {col} VARCHAR"))
                db.commit()
            except:
                db.rollback()

        # Special handling for owner_id as Integer
        try:
            db.execute(text("ALTER TABLE projects ADD COLUMN owner_id INTEGER"))
            db.commit()
        except:
            db.rollback()

        # Per-workspace model selection (manual/auto + tier)
        for col, default in [("apply_mode", "manual"), ("model_key", "basic")]:
            try:
                db.execute(
                    text(
                        f"ALTER TABLE projects ADD COLUMN {col} VARCHAR DEFAULT '{default}'"
                    )
                )
                db.commit()
            except:
                db.rollback()

        # Create system_config table if not exists
        Base.metadata.create_all(bind=runtime.engine)

        # Add apply_mode column to existing system_config table (Auto Apply)
        try:
            db.execute(
                text(
                    "ALTER TABLE system_config ADD COLUMN apply_mode VARCHAR DEFAULT 'manual'"
                )
            )
            db.commit()
        except:
            db.rollback()

        # Initialize default config
        cfg = db.query(SystemConfig).first()
        if not cfg:
            cfg = SystemConfig(
                current_model_key="basic", model_url="http://model-service:8000"
            )
            db.add(cfg)
            db.commit()

        admin = ensure_admin(db)

        # Migrate existing projects
        projects = db.query(Project).all()
        for p in projects:
            if not p.uuid:
                p.uuid = str(uuid.uuid4())[:8]
            if not p.api_key:
                p.api_key = secrets.token_hex(16)
            if p.owner_id is None:
                p.owner_id = admin.id  # Assign to admin
        db.commit()
    finally:
        db.close()
