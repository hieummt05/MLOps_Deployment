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


def audited_rows(project_id, name=None):
    scope = {"project_id": project_id, "source": "hitl_audit"}
    if name is not None:
        scope["dataset_name"] = name
    return mongo_db["training_datasets"].find(
        scope, {"text": 1, "emotion": 1, "dataset_name": 1, "verified_by": 1}
    ).sort("_id", 1)


def remember_snapshot(digest, project_id, name):
    # Only provenance, never review text, features or preview tokens.
    mongo_db["training_sources"].update_one(
        {"_id": digest}, {"$setOnInsert": {"project_id": project_id, "batch": name}}, upsert=True
    )


def snapshots(digests):
    return mongo_db["training_sources"].find({"_id": {"$in": list(digests)}})


def save_preview(ticket):
    previews = mongo_db["training_previews"]
    previews.create_index("expires", expireAfterSeconds=0)
    previews.insert_one(ticket)


def preview(scope):
    return mongo_db["training_previews"].find_one(scope)
