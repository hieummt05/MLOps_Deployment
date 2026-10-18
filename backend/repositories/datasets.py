"""Persistence for named training datasets; no labeling policy lives here."""

from db.runtime import mongo_db


def distinct(*args, **kwargs):
    return mongo_db["training_datasets"].distinct(*args, **kwargs)


def count_documents(*args, **kwargs):
    return mongo_db["training_datasets"].count_documents(*args, **kwargs)


def insert_one(*args, **kwargs):
    return mongo_db["training_datasets"].insert_one(*args, **kwargs)


def update_one(*args, **kwargs):
    return mongo_db["training_datasets"].update_one(*args, **kwargs)


def create_index(*args, **kwargs):
    return mongo_db["training_datasets"].create_index(*args, **kwargs)
