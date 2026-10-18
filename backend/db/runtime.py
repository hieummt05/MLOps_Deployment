"""Lazy infrastructure handles. Tests may replace runtime resources explicitly."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.config import (
    DATABASE_URL, MYSQL_URL, MONGO_URL, REDIS_HOST, REDIS_PORT, validate_runtime_config,
)


class Runtime:
    def __init__(self):
        self.engine = None
        self.engine_hitl = None
        self.session_factory = None
        self.hitl_session_factory = None
        self.mongo_client = None
        self.mongo_database = None
        self.redis = None

    def initialize(self):
        if self.session_factory is None or self.hitl_session_factory is None:
            validate_runtime_config()
        if self.session_factory is None:
            self.engine = create_engine(DATABASE_URL)
            self.session_factory = sessionmaker(
                autocommit=False, autoflush=False, bind=self.engine
            )
        if self.hitl_session_factory is None:
            self.engine_hitl = create_engine(MYSQL_URL)
            self.hitl_session_factory = sessionmaker(
                autocommit=False, autoflush=False, bind=self.engine_hitl
            )
        if self.mongo_database is None:
            from pymongo import MongoClient

            self.mongo_client = MongoClient(MONGO_URL, connect=False)
            self.mongo_database = self.mongo_client["sentiment_db"]

    def close(self):
        for resource in (self.redis, self.mongo_client):
            if resource is not None:
                resource.close()
        for engine in (self.engine, self.engine_hitl):
            if engine is not None:
                engine.dispose()
        self.__init__()


runtime = Runtime()


def SessionLocal():
    runtime.initialize()
    return runtime.session_factory()


def SessionLocalHitl():
    runtime.initialize()
    return runtime.hitl_session_factory()


def redis_client():
    if runtime.redis is None:
        import redis

        runtime.redis = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0)
    return runtime.redis


class DatabaseHandle:
    def __getitem__(self, name):
        runtime.initialize()
        return runtime.mongo_database[name]


class CollectionHandle:
    def __init__(self, name):
        self.name = name

    def __getattr__(self, operation):
        return getattr(mongo_db[self.name], operation)


mongo_db = DatabaseHandle()
preds_log_col = CollectionHandle("predictions_log")
feedback_col = CollectionHandle("human_feedback")
