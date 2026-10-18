"""MongoDB prediction history persistence, shared by all input channels."""

from db.runtime import preds_log_col


def find(*args, **kwargs):
    return preds_log_col.find(*args, **kwargs)


def find_one(*args, **kwargs):
    return preds_log_col.find_one(*args, **kwargs)


def insert_one(*args, **kwargs):
    return preds_log_col.insert_one(*args, **kwargs)


def insert_many(*args, **kwargs):
    return preds_log_col.insert_many(*args, **kwargs)


def update_one(*args, **kwargs):
    return preds_log_col.update_one(*args, **kwargs)


def find_one_and_update(*args, **kwargs):
    return preds_log_col.find_one_and_update(*args, **kwargs)


def delete_many(*args, **kwargs):
    return preds_log_col.delete_many(*args, **kwargs)


def count_documents(*args, **kwargs):
    return preds_log_col.count_documents(*args, **kwargs)
