"""Shared lookup of the global system configuration."""

from db.models import SystemConfig


def find_system_config(db):
    return db.query(SystemConfig).first()
