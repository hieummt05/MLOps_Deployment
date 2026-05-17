"""Evidently Collector — nhận prediction từ backend, định kỳ build report data drift.

Endpoint chính:
- POST /iterate   — nhận 1 sự kiện dự đoán
- POST /flush     — ép build snapshot ngay (test)
- GET  /health    — health probe + buffer size
- GET  /reports   — danh sách snapshot đã tạo
"""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List

import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("evidently-collector")

WORKSPACE = Path(os.getenv("EVIDENTLY_WORKSPACE", "/workspace"))
PROJECT_NAME = os.getenv("PROJECT_NAME", "spotify-sentiment")
REFERENCE_PATH = Path(os.getenv("REFERENCE_PATH", "/reference/reference.parquet"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "20"))

PROJECT_DIR = WORKSPACE / PROJECT_NAME
DATASETS_DIR = PROJECT_DIR / "datasets"
SNAPSHOTS_DIR = PROJECT_DIR / "snapshots"
DATASETS_DIR.mkdir(parents=True, exist_ok=True)
SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="evidently-collector v2")
_buffer: List[Dict[str, Any]] = []
_lock = Lock()


class Event(BaseModel):
    text: str
    prediction: str
    score: float
    ts: float | None = None


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "buffer": len(_buffer),
        "reference_exists": REFERENCE_PATH.exists(),
        "snapshots_count": len(list(SNAPSHOTS_DIR.glob("*.html"))),
    }


@app.post("/iterate")
def iterate_event(ev: Event) -> Dict[str, Any]:
    """Backend gọi vào đây mỗi lần predict."""
    with _lock:
        _buffer.append({
            "text": ev.text,
            "prediction": ev.prediction,
            "score": float(ev.score),
            "ts": ev.ts or time.time(),
        })
        size = len(_buffer)
        if size >= BATCH_SIZE:
            try:
                _flush_locked()
            except Exception as exc:
                log.exception("flush failed: %s", exc)
    return {"buffered": size, "batch_size": BATCH_SIZE}


@app.post("/flush")
def flush() -> Dict[str, Any]:
    """Ép build snapshot ngay (dùng khi test)."""
    with _lock:
        try:
            return _flush_locked()
        except Exception as exc:
            return {"error": str(exc), "buffer_size": len(_buffer)}


@app.get("/reports")
def list_reports() -> Dict[str, Any]:
    snaps = sorted(SNAPSHOTS_DIR.glob("*.html"), key=lambda p: p.stat().st_mtime, reverse=True)
    return {"count": len(snaps), "files": [s.name for s in snaps[:50]]}


def _flush_locked() -> Dict[str, Any]:
    global _buffer
    if not _buffer:
        return {"flushed": 0}

    df = pd.DataFrame(_buffer)
    _buffer = []

    ts = int(time.time())
    cur_path = DATASETS_DIR / f"current_{ts}.parquet"
    df.to_parquet(cur_path)
    log.info("Saved %d events → %s", len(df), cur_path)

    snapshot_info: Dict[str, Any] = {
        "flushed": int(len(df)),
        "current_dataset": cur_path.name,
    }

    if REFERENCE_PATH.exists():
        try:
            from evidently.metric_preset import DataDriftPreset
            from evidently.report import Report

            ref = pd.read_parquet(REFERENCE_PATH)
            # Chỉ giữ cột chung
            shared = [c for c in ["text", "prediction", "score"] if c in ref.columns and c in df.columns]
            cur = df[shared]
            ref_aligned = ref[shared].sample(min(len(ref), max(len(cur) * 5, 100)), random_state=42)

            report = Report(metrics=[DataDriftPreset()])
            report.run(reference_data=ref_aligned, current_data=cur)

            html_path = SNAPSHOTS_DIR / f"drift_{ts}.html"
            report.save_html(str(html_path))
            log.info("Saved drift report → %s", html_path)
            snapshot_info["snapshot"] = html_path.name
        except Exception as exc:
            log.exception("build report failed")
            snapshot_info["report_error"] = str(exc)
    else:
        snapshot_info["warning"] = f"reference dataset không tồn tại: {REFERENCE_PATH}"

    return snapshot_info
