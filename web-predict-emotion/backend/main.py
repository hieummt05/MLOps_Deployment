from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Dict

import httpx
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

MODEL_URL = os.getenv("MODEL_URL", "http://model-service:8000")
EVIDENTLY_SERVICE_URL = os.getenv("EVIDENTLY_SERVICE_URL", "http://evidently-service:8085")
DVC_WORKDIR = Path(os.getenv("DVC_WORKDIR", "data/dvc-workdir"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(DVC_WORKDIR / "uploads")))
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", "reports"))
DEPLOYMENT_DIR = Path(os.getenv("DEPLOYMENT_DIR", "deployment"))
ANALYTICS_DIR = Path(os.getenv("ANALYTICS_DIR", "data/runtime"))
DVC_TRACK_UPLOADS = os.getenv("DVC_TRACK_UPLOADS", "true").lower() in {"1", "true", "yes", "on"}
DVC_AUTO_PUSH = os.getenv("DVC_AUTO_PUSH", "false").lower() in {"1", "true", "yes", "on"}
DVC_REMOTE_NAME = os.getenv("DVC_REMOTE_NAME", "local")
DVC_REMOTE_URL = os.getenv("DVC_REMOTE_URL", "")
AUTO_TRIGGER_TRAIN_ON_UPLOAD = os.getenv("AUTO_TRIGGER_TRAIN_ON_UPLOAD", "false").lower() in {"1", "true", "yes", "on"}
MIN_TRAIN_ROWS = int(os.getenv("MIN_TRAIN_ROWS", "10"))
BACKEND_DATA_MOUNT = Path(os.getenv("BACKEND_DATA_MOUNT", "/app/data"))
TRAIN_DATA_MOUNT = Path(os.getenv("TRAIN_DATA_MOUNT", "/workspace"))
GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY", "Hiunehihi/MLOps_Deployment")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
TRAIN_WORKFLOW = os.getenv("TRAIN_WORKFLOW", "train-and-promote.yaml")
TRAIN_BRANCH = os.getenv("TRAIN_BRANCH", "main")
SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "28800"))
PROMOTION_MACRO_F1 = float(os.getenv("PROMOTION_MACRO_F1", "0.65"))
PROMOTION_MIN_CLASS_F1 = float(os.getenv("PROMOTION_MIN_CLASS_F1", "0.30"))

USERS_PATH = ANALYTICS_DIR / "users.json"
SESSIONS_PATH = ANALYTICS_DIR / "sessions.jsonl"
REVOKED_TOKENS_PATH = ANALYTICS_DIR / "revoked_tokens.jsonl"
DATASETS_PATH = ANALYTICS_DIR / "datasets.jsonl"
TRAINING_RUNS_PATH = ANALYTICS_DIR / "training_runs.jsonl"
PREDICTIONS_PATH = ANALYTICS_DIR / "predictions.jsonl"
REVIEW_QUEUE_PATH = ANALYTICS_DIR / "review_queue.jsonl"
AUDIT_LOG_PATH = ANALYTICS_DIR / "audit_log.jsonl"

TEXT_COLUMNS = {"text", "cleaned_text", "comment", "review", "content"}
LABEL_COLUMNS = {"label_name", "emotion", "label"}

app = FastAPI(title="english-emotion-mlops backend", root_path="/api")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ALLOW_ORIGINS", "*").split(","),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PredictRequest(BaseModel):
    text: str


class LoginRequest(BaseModel):
    username: str
    password: str
    role: str | None = None


class TriggerRequest(BaseModel):
    dataset_uri: str
    dataset_sha: str = ""
    requested_by: str = "frontend"
    max_samples: int = 0


class ReviewRequest(BaseModel):
    corrected_label: str = ""
    reviewer_note: str = ""
    decision: str = "keep"


class ExportReportRequest(BaseModel):
    format: str = "markdown"
    scope: str = "summary"


def now_ts() -> float:
    return time.time()


def iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def today() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime())


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def password_hash(password: str) -> str:
    return hashlib.sha256(f"emotionops::{password}".encode("utf-8")).hexdigest()


def append_jsonl(path: Path, item: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def rewrite_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for item in rows:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def run_command(args: list[str], cwd: Path, timeout: int = 120) -> dict:
    try:
        completed = subprocess.run(
            args,
            cwd=str(cwd),
            check=False,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
    except FileNotFoundError:
        return {"ok": False, "command": args, "error": f"{args[0]} is not installed"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "command": args, "error": f"timeout after {timeout}s"}
    return {
        "ok": completed.returncode == 0,
        "command": args,
        "returncode": completed.returncode,
        "stdout": completed.stdout[-4000:],
        "stderr": completed.stderr[-4000:],
    }


def track_dataset_with_dvc(dataset_path: Path) -> dict:
    if not DVC_TRACK_UPLOADS:
        return {"enabled": False, "status": "skipped"}

    DVC_WORKDIR.mkdir(parents=True, exist_ok=True)
    init_result = {"ok": True, "status": "already_initialized"}
    if not (DVC_WORKDIR / ".dvc").exists():
        init_result = run_command(["dvc", "init", "--no-scm", "-f"], DVC_WORKDIR)
        if not init_result.get("ok"):
            return {"enabled": True, "status": "failed", "step": "init", "result": init_result}

    remote_result = None
    if DVC_REMOTE_URL:
        remote_result = run_command(["dvc", "remote", "add", "-d", "-f", DVC_REMOTE_NAME, DVC_REMOTE_URL], DVC_WORKDIR)
        if not remote_result.get("ok"):
            return {"enabled": True, "status": "failed", "step": "remote", "result": remote_result}

    try:
        relative_dataset = dataset_path.resolve().relative_to(DVC_WORKDIR.resolve())
    except ValueError:
        return {
            "enabled": True,
            "status": "failed",
            "error": f"dataset_path must be inside DVC_WORKDIR ({DVC_WORKDIR})",
        }

    add_result = run_command(["dvc", "add", str(relative_dataset)], DVC_WORKDIR, timeout=300)
    if not add_result.get("ok"):
        return {"enabled": True, "status": "failed", "step": "add", "result": add_result}

    push_result = None
    if DVC_AUTO_PUSH:
        push_result = run_command(["dvc", "push"], DVC_WORKDIR, timeout=900)
        if not push_result.get("ok"):
            return {"enabled": True, "status": "failed", "step": "push", "result": push_result}

    return {
        "enabled": True,
        "status": "tracked",
        "workdir": str(DVC_WORKDIR),
        "dataset_relpath": str(relative_dataset),
        "dvc_file": str(DVC_WORKDIR / f"{relative_dataset}.dvc"),
        "remote": DVC_REMOTE_URL or "local-cache-only",
        "init": init_result,
        "remote_config": remote_result,
        "add": add_result,
        "push": push_result,
    }


def trainer_visible_uri(dataset_path: Path) -> str:
    try:
        rel = dataset_path.resolve().relative_to(BACKEND_DATA_MOUNT.resolve())
    except ValueError:
        return str(dataset_path)
    return str(TRAIN_DATA_MOUNT / rel)


def ensure_users() -> dict[str, dict]:
    if not USERS_PATH.exists():
        USERS_PATH.parent.mkdir(parents=True, exist_ok=True)
        USERS_PATH.write_text(
            json.dumps(
                {
                    "admin": {
                        "username": "admin",
                        "password_hash": password_hash("admin123"),
                        "role": "admin",
                        "display_name": "Admin",
                    },
                    "customer01": {
                        "username": "customer01",
                        "password_hash": password_hash("demo123"),
                        "role": "customer",
                        "display_name": "Customer 01",
                    },
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    return json.loads(USERS_PATH.read_text(encoding="utf-8"))


def audit(action: str, user: dict | None, details: dict | None = None) -> None:
    append_jsonl(
        AUDIT_LOG_PATH,
        {
            "audit_id": f"audit_{uuid.uuid4().hex[:12]}",
            "ts": now_ts(),
            "date": today(),
            "action": action,
            "username": (user or {}).get("username", "anonymous"),
            "role": (user or {}).get("role", "anonymous"),
            "details": details or {},
        },
    )


def session_from_token(token: str) -> dict | None:
    if not token:
        return None
    revoked = {item.get("token") for item in read_jsonl(REVOKED_TOKENS_PATH)}
    if token in revoked:
        return None
    matches = [item for item in read_jsonl(SESSIONS_PATH) if item.get("token") == token]
    if not matches:
        return None
    session = matches[-1]
    if float(session.get("expires_at", 0)) < now_ts():
        return None
    return session


def auth_user(authorization: str | None = Header(default=None)) -> dict:
    token = (authorization or "").replace("Bearer ", "").strip()
    session = session_from_token(token)
    if not session:
        raise HTTPException(status_code=401, detail="unauthorized")
    return {"username": session["username"], "role": session["role"], "token": token}


def optional_user(authorization: str | None = Header(default=None)) -> dict | None:
    token = (authorization or "").replace("Bearer ", "").strip()
    session = session_from_token(token)
    if not session:
        return None
    return {"username": session["username"], "role": session["role"], "token": token}


def admin_user(user: dict = Depends(auth_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="admin role required")
    return user


def visible_to_user(row: dict, user: dict) -> bool:
    return user["role"] == "admin" or row.get("owner") == user["username"]


def find_text_column(columns: list[str]) -> str | None:
    return next((name for name in columns if name in TEXT_COLUMNS), None)


def quality_report_for_csv(payload: bytes, output_dir: Path) -> tuple[dict, Path]:
    decoded = payload.decode("utf-8-sig", errors="replace").splitlines()
    reader = csv.DictReader(decoded)
    fieldnames = reader.fieldnames or []
    text_col = find_text_column(fieldnames)
    if text_col is None:
        raise HTTPException(status_code=400, detail=f"CSV must contain one of text columns: {sorted(TEXT_COLUMNS)}")

    rows = list(reader)
    if not rows:
        raise HTTPException(status_code=400, detail="CSV has no data rows")

    texts = [(row.get(text_col) or "").strip() for row in rows]
    non_empty_texts = [text for text in texts if text]
    duplicates = len(non_empty_texts) - len({text.lower() for text in non_empty_texts})
    label_col = next((name for name in fieldnames if name in LABEL_COLUMNS), None)
    label_distribution: dict[str, int] = {}
    if label_col:
        for row in rows:
            label = (row.get(label_col) or "missing").strip() or "missing"
            label_distribution[label] = label_distribution.get(label, 0) + 1

    confidence_col = next((name for name in ("confidence", "score", "teacher_score") if name in fieldnames), None)
    low_confidence = 0
    if confidence_col:
        for row in rows:
            try:
                low_confidence += float(row.get(confidence_col) or 0) < 0.65
            except ValueError:
                low_confidence += 1

    quality = {
        "rows": len(rows),
        "columns": fieldnames,
        "text_column": text_col,
        "missing_text_rows": len(rows) - len(non_empty_texts),
        "duplicate_text_rows": duplicates,
        "duplicate_rate": duplicates / max(len(rows), 1),
        "label_column": label_col,
        "label_distribution": label_distribution,
        "confidence_column": confidence_col,
        "low_confidence_rows": low_confidence,
        "unlabeled_rows": 0 if label_col else len(rows),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    quality_path = output_dir / "quality_report.json"
    quality_path.write_text(json.dumps(quality, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path = output_dir / "quality_report.md"
    md_path.write_text(
        "\n".join(
            [
                "# Dataset Quality Report",
                "",
                f"- Rows: `{quality['rows']}`",
                f"- Text column: `{quality['text_column']}`",
                f"- Missing text rows: `{quality['missing_text_rows']}`",
                f"- Duplicate text rows: `{quality['duplicate_text_rows']}`",
                f"- Duplicate rate: `{quality['duplicate_rate']:.2%}`",
                f"- Label column: `{quality['label_column'] or ''}`",
                f"- Unlabeled rows: `{quality['unlabeled_rows']}`",
                f"- Low-confidence rows: `{quality['low_confidence_rows']}`",
                "",
                "## Label Distribution",
                "",
                "| Label | Rows |",
                "|---|---:|",
                *[f"| `{label}` | {count} |" for label, count in sorted(label_distribution.items())],
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return quality, quality_path


async def trigger_github_workflow(inputs: dict) -> dict:
    if not GITHUB_TOKEN:
        return {
            "status": "not_triggered",
            "reason": "GITHUB_TOKEN is not configured in backend environment",
            "workflow": TRAIN_WORKFLOW,
            "inputs": inputs,
        }
    url = f"https://api.github.com/repos/{GITHUB_REPOSITORY}/actions/workflows/{TRAIN_WORKFLOW}/dispatches"
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            url,
            headers={
                "Authorization": f"Bearer {GITHUB_TOKEN}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            json={"ref": TRAIN_BRANCH, "inputs": inputs},
        )
    if response.status_code not in (200, 201, 204):
        raise HTTPException(status_code=502, detail=f"GitHub workflow dispatch failed: {response.status_code} {response.text}")
    return {"status": "triggered", "workflow": TRAIN_WORKFLOW, "inputs": inputs}


def current_release() -> dict | None:
    path = DEPLOYMENT_DIR / "current" / "release.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def archived_releases() -> list[dict]:
    releases = []
    root = DEPLOYMENT_DIR / "releases"
    if root.exists():
        for path in sorted(root.glob("*/release.json"), reverse=True):
            try:
                releases.append(json.loads(path.read_text(encoding="utf-8")))
            except json.JSONDecodeError:
                continue
    return releases


def candidate_runs() -> list[dict]:
    return [row for row in read_jsonl(TRAINING_RUNS_PATH) if row.get("status") in {"requested", "completed", "candidate", "rejected"}]


def gate_candidate(candidate: dict) -> tuple[bool, list[str]]:
    metrics = candidate.get("metrics") or {}
    reasons = []
    macro_f1 = float(metrics.get("macro_f1") or 0.0)
    if macro_f1 < PROMOTION_MACRO_F1:
        reasons.append(f"macro_f1 {macro_f1:.4f} < {PROMOTION_MACRO_F1:.4f}")
    current = current_release() or {}
    current_macro = float((current.get("metrics") or {}).get("macro_f1") or 0.0)
    if current_macro and macro_f1 < current_macro - 0.02:
        reasons.append(f"candidate macro_f1 {macro_f1:.4f} is more than 0.02 below current {current_macro:.4f}")
    low_classes = {
        label: score
        for label, score in (metrics.get("per_class_f1") or {}).items()
        if float(score) < PROMOTION_MIN_CLASS_F1
    }
    if low_classes:
        reasons.append(f"per-class F1 below threshold: {low_classes}")
    return not reasons, reasons


def write_current_release(release: dict) -> None:
    current_dir = DEPLOYMENT_DIR / "current"
    releases_dir = DEPLOYMENT_DIR / "releases"
    previous = current_release()
    if previous:
        release_id = previous.get("release_id") or f"archived_{int(now_ts())}"
        archive_dir = releases_dir / release_id
        archive_dir.mkdir(parents=True, exist_ok=True)
        (archive_dir / "release.json").write_text(json.dumps(previous, indent=2, ensure_ascii=False), encoding="utf-8")
    current_dir.mkdir(parents=True, exist_ok=True)
    (current_dir / "release.json").write_text(json.dumps(release, indent=2, ensure_ascii=False), encoding="utf-8")


async def request_training_for_dataset(dataset: dict, user: dict, max_samples: int = 0) -> dict:
    training_run_id = f"tr_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
    inputs = {
        "dataset_uri": dataset["dataset_uri"],
        "dataset_sha": dataset["dataset_sha"],
        "requested_by": user["username"],
        "max_samples": str(max_samples or 0),
    }
    trigger_result = await trigger_github_workflow(inputs)
    run = {
        "training_run_id": training_run_id,
        "dataset_id": dataset.get("dataset_id", ""),
        "owner": user["username"],
        "status": "requested" if trigger_result.get("status") == "triggered" else "not_triggered",
        "created_at": iso_now(),
        "dataset_uri": dataset["dataset_uri"],
        "dataset_sha": dataset["dataset_sha"],
        "trigger": trigger_result,
        "metrics": {},
    }
    append_jsonl(TRAINING_RUNS_PATH, run)
    audit("trigger_train", user, {"training_run_id": training_run_id, "dataset_id": dataset.get("dataset_id"), "status": run["status"]})
    return run


@app.get("/health")
@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "english-emotion-backend"}


@app.post("/auth/login")
@app.post("/api/auth/login")
def login(req: LoginRequest) -> Dict[str, Any]:
    users = ensure_users()
    record = users.get(req.username)
    if not record or record.get("password_hash") != password_hash(req.password):
        audit("login_failed", None, {"username": req.username})
        raise HTTPException(status_code=401, detail="invalid username or password")
    if req.role and record.get("role") != req.role:
        raise HTTPException(status_code=403, detail="selected role does not match user role")
    token = f"tok_{uuid.uuid4().hex}"
    session = {
        "token": token,
        "username": record["username"],
        "role": record["role"],
        "display_name": record.get("display_name", record["username"]),
        "created_at": now_ts(),
        "expires_at": now_ts() + SESSION_TTL_SECONDS,
    }
    append_jsonl(SESSIONS_PATH, session)
    audit("login", {"username": record["username"], "role": record["role"]}, {})
    return {"token": token, "user": {k: session[k] for k in ("username", "role", "display_name", "expires_at")}}


@app.get("/auth/me")
@app.get("/api/auth/me")
def me(user: dict = Depends(auth_user)) -> Dict[str, Any]:
    return {"user": {"username": user["username"], "role": user["role"]}}


@app.post("/auth/logout")
@app.post("/api/auth/logout")
def logout(user: dict = Depends(auth_user)) -> Dict[str, str]:
    append_jsonl(REVOKED_TOKENS_PATH, {"token": user["token"], "revoked_at": now_ts()})
    audit("logout", user, {})
    return {"status": "logged_out"}


@app.post("/predict")
@app.post("/api/predict")
async def predict(req: PredictRequest, user: dict | None = Depends(optional_user)) -> Dict[str, Any]:
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="text is empty")

    started = time.time()
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(f"{MODEL_URL}/predict", json={"text": req.text})
            response.raise_for_status()
            result = response.json()
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"model-service error: {exc}")

        try:
            await client.post(
                f"{EVIDENTLY_SERVICE_URL}/iterate",
                json={"text": req.text, "prediction": result.get("label"), "score": result.get("score"), "ts": now_ts()},
                timeout=2.0,
            )
        except httpx.HTTPError:
            pass

    prediction_id = f"pred_{uuid.uuid4().hex[:14]}"
    result["prediction_id"] = prediction_id
    result["latency_ms"] = int((time.time() - started) * 1000)
    owner = (user or {}).get("username", "anonymous")
    record = {
        "prediction_id": prediction_id,
        "owner": owner,
        "ts": now_ts(),
        "date": today(),
        "text": req.text,
        "label": result.get("label"),
        "score": result.get("score"),
        "low_confidence": result.get("low_confidence"),
        "latency_ms": result.get("latency_ms"),
    }
    append_jsonl(PREDICTIONS_PATH, record)
    if result.get("low_confidence"):
        append_jsonl(REVIEW_QUEUE_PATH, {**record, "status": "pending", "review": None})
    audit("predict_comment", user, {"prediction_id": prediction_id, "label": result.get("label")})
    return result


@app.post("/datasets/upload")
@app.post("/api/datasets/upload")
async def upload_dataset(file: UploadFile = File(...), user: dict = Depends(auth_user)) -> Dict[str, Any]:
    payload = await file.read()
    dataset_sha = sha256_bytes(payload)
    dataset_id = f"ds_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
    safe_name = Path(file.filename or "uploaded_dataset.csv").name.replace(" ", "_")
    target_dir = UPLOAD_DIR / dataset_id
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / safe_name
    quality, quality_path = quality_report_for_csv(payload, target_dir)
    target_path.write_bytes(payload)
    dvc_result = track_dataset_with_dvc(target_path)
    manifest = {
        "dataset_id": dataset_id,
        "owner": user["username"],
        "dataset_uri": trainer_visible_uri(target_path),
        "backend_dataset_path": str(target_path),
        "dataset_sha": dataset_sha,
        "rows": quality["rows"],
        "columns": quality["columns"],
        "created_at": iso_now(),
        "uploaded_at": iso_now(),
        "status": "uploaded",
        "quality_report_path": str(quality_path),
        "quality": quality,
        "dvc": dvc_result,
    }
    (target_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    append_jsonl(DATASETS_PATH, manifest)
    append_jsonl(ANALYTICS_DIR / "uploads.jsonl", {"ts": now_ts(), "date": today(), **manifest})
    audit("upload_dataset", user, {"dataset_id": dataset_id, "rows": quality["rows"]})
    if AUTO_TRIGGER_TRAIN_ON_UPLOAD and quality["rows"] >= MIN_TRAIN_ROWS:
        manifest["training_run"] = await request_training_for_dataset(manifest, user)
    return manifest


@app.get("/datasets")
@app.get("/api/datasets")
def list_datasets(user: dict = Depends(auth_user)) -> Dict[str, Any]:
    rows = [row for row in read_jsonl(DATASETS_PATH) if visible_to_user(row, user)]
    rows.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return {"count": len(rows), "datasets": rows}


@app.get("/datasets/{dataset_id}")
@app.get("/api/datasets/{dataset_id}")
def dataset_detail(dataset_id: str, user: dict = Depends(auth_user)) -> Dict[str, Any]:
    matches = [row for row in read_jsonl(DATASETS_PATH) if row.get("dataset_id") == dataset_id]
    if not matches:
        raise HTTPException(status_code=404, detail="dataset not found")
    dataset = matches[-1]
    if not visible_to_user(dataset, user):
        raise HTTPException(status_code=403, detail="forbidden")
    runs = [row for row in read_jsonl(TRAINING_RUNS_PATH) if row.get("dataset_id") == dataset_id]
    return {"dataset": dataset, "training_runs": runs}


@app.get("/datasets/{dataset_id}/quality")
@app.get("/api/datasets/{dataset_id}/quality")
def dataset_quality(dataset_id: str, user: dict = Depends(auth_user)) -> Dict[str, Any]:
    detail = dataset_detail(dataset_id, user)
    dataset = detail["dataset"]
    quality_path = Path(dataset["quality_report_path"])
    quality = json.loads(quality_path.read_text(encoding="utf-8")) if quality_path.exists() else dataset.get("quality", {})
    return {"dataset_id": dataset_id, "quality": quality}


@app.post("/datasets/{dataset_id}/train")
@app.post("/api/datasets/{dataset_id}/train")
async def train_dataset(dataset_id: str, req: TriggerRequest | None = None, user: dict = Depends(auth_user)) -> Dict[str, Any]:
    detail = dataset_detail(dataset_id, user)
    dataset = detail["dataset"]
    return await request_training_for_dataset(dataset, user, max_samples=(req.max_samples if req else 0) or 0)


@app.post("/training/trigger")
@app.post("/api/training/trigger")
async def trigger_training(req: TriggerRequest, user: dict = Depends(auth_user)) -> Dict[str, Any]:
    inputs = {
        "dataset_uri": req.dataset_uri,
        "dataset_sha": req.dataset_sha,
        "requested_by": req.requested_by or user["username"],
        "max_samples": str(req.max_samples),
    }
    result = await trigger_github_workflow(inputs)
    append_jsonl(
        TRAINING_RUNS_PATH,
        {
            "training_run_id": f"tr_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}",
            "dataset_id": "",
            "owner": user["username"],
            "status": "requested" if result.get("status") == "triggered" else "not_triggered",
            "created_at": iso_now(),
            "dataset_uri": req.dataset_uri,
            "dataset_sha": req.dataset_sha,
            "trigger": result,
            "metrics": {},
        },
    )
    audit("trigger_train", user, {"dataset_uri": req.dataset_uri, "status": result.get("status")})
    return result


@app.get("/training/runs")
@app.get("/api/training/runs")
def list_training_runs(user: dict | None = Depends(optional_user)) -> Dict[str, Any]:
    runs = read_jsonl(TRAINING_RUNS_PATH)
    if user:
        runs = [run for run in runs if visible_to_user(run, user)]
    runs.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return {"current": current_release(), "releases": archived_releases()[:20], "training_runs": runs[:50]}


@app.get("/review-queue")
@app.get("/api/review-queue")
def review_queue(user: dict = Depends(auth_user)) -> Dict[str, Any]:
    rows = [row for row in read_jsonl(REVIEW_QUEUE_PATH) if visible_to_user(row, user)]
    rows.sort(key=lambda item: item.get("ts", 0), reverse=True)
    return {"count": len(rows), "items": rows}


@app.post("/review-queue/{prediction_id}/review")
@app.post("/api/review-queue/{prediction_id}/review")
def review_prediction(prediction_id: str, req: ReviewRequest, user: dict = Depends(auth_user)) -> Dict[str, Any]:
    rows = read_jsonl(REVIEW_QUEUE_PATH)
    found = False
    for row in rows:
        if row.get("prediction_id") == prediction_id:
            if not visible_to_user(row, user):
                raise HTTPException(status_code=403, detail="forbidden")
            row["status"] = "reviewed"
            row["review"] = {
                "corrected_label": req.corrected_label,
                "reviewer_note": req.reviewer_note,
                "decision": req.decision,
                "reviewer": user["username"],
                "reviewed_at": iso_now(),
            }
            found = True
            break
    if not found:
        raise HTTPException(status_code=404, detail="prediction not found")
    rewrite_jsonl(REVIEW_QUEUE_PATH, rows)
    audit("review_prediction", user, {"prediction_id": prediction_id, "decision": req.decision})
    return {"status": "reviewed", "prediction_id": prediction_id}


@app.post("/review-queue/export")
@app.post("/api/review-queue/export")
def export_review_queue(user: dict = Depends(auth_user)) -> Dict[str, Any]:
    rows = [row for row in read_jsonl(REVIEW_QUEUE_PATH) if visible_to_user(row, user) and row.get("status") == "reviewed"]
    output_dir = REPORTS_DIR / "exports"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"review_queue_{user['username']}_{int(now_ts())}.csv"
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["prediction_id", "text", "predicted_label", "corrected_label", "decision", "reviewer_note"])
        writer.writeheader()
        for row in rows:
            review = row.get("review") or {}
            writer.writerow(
                {
                    "prediction_id": row.get("prediction_id"),
                    "text": row.get("text"),
                    "predicted_label": row.get("label"),
                    "corrected_label": review.get("corrected_label"),
                    "decision": review.get("decision"),
                    "reviewer_note": review.get("reviewer_note"),
                }
            )
    audit("export_review_queue", user, {"path": str(output_path), "rows": len(rows)})
    return {"path": str(output_path), "rows": len(rows)}


@app.get("/models/current")
@app.get("/api/models/current")
def model_current(user: dict = Depends(auth_user)) -> Dict[str, Any]:
    return {"current": current_release()}


@app.get("/models/releases")
@app.get("/api/models/releases")
def model_releases(user: dict = Depends(auth_user)) -> Dict[str, Any]:
    return {"releases": archived_releases()}


@app.get("/models/candidates")
@app.get("/api/models/candidates")
def model_candidates(user: dict = Depends(admin_user)) -> Dict[str, Any]:
    candidates = candidate_runs()
    return {"candidates": [{**item, "gate": {"passed": gate_candidate(item)[0], "reasons": gate_candidate(item)[1]}} for item in candidates]}


@app.post("/models/{release_id}/promote")
@app.post("/api/models/{release_id}/promote")
def promote_model(release_id: str, user: dict = Depends(admin_user)) -> Dict[str, Any]:
    candidates = candidate_runs()
    candidate = next((item for item in candidates if item.get("training_run_id") == release_id or item.get("release_id") == release_id), None)
    if not candidate:
        raise HTTPException(status_code=404, detail="candidate not found")
    passed, reasons = gate_candidate(candidate)
    if not passed:
        audit("promote_rejected", user, {"release_id": release_id, "reasons": reasons})
        raise HTTPException(status_code=400, detail={"message": "promotion gate failed", "reasons": reasons})
    release = {
        "release_id": candidate.get("release_id") or f"rel_{release_id}",
        "generated_at": iso_now(),
        "model_name": "english-emotion-roberta",
        "model_uri": candidate.get("model_uri", ""),
        "model_version": candidate.get("model_version", candidate.get("training_run_id", "")),
        "metrics": candidate.get("metrics", {}),
        "dataset": {"dataset_id": candidate.get("dataset_id"), "dataset_uri": candidate.get("dataset_uri"), "dataset_sha": candidate.get("dataset_sha")},
        "promoted_by": user["username"],
    }
    write_current_release(release)
    audit("promote_model", user, {"release_id": release["release_id"]})
    return {"status": "promoted", "release": release}


@app.post("/models/{release_id}/rollback")
@app.post("/api/models/{release_id}/rollback")
def rollback_model(release_id: str, user: dict = Depends(admin_user)) -> Dict[str, Any]:
    release = next((item for item in archived_releases() if item.get("release_id") == release_id), None)
    if not release:
        raise HTTPException(status_code=404, detail="release not found")
    release = {**release, "rolled_back_by": user["username"], "rolled_back_at": iso_now()}
    write_current_release(release)
    audit("rollback_model", user, {"release_id": release_id})
    return {"status": "rolled_back", "release": release}


@app.get("/reports")
@app.get("/api/reports")
def list_reports(user: dict | None = Depends(optional_user)) -> Dict[str, Any]:
    files = []
    if REPORTS_DIR.exists():
        for path in sorted(REPORTS_DIR.rglob("*.md"), key=lambda item: item.stat().st_mtime, reverse=True)[:100]:
            files.append({"path": str(path), "name": path.name, "modified": int(path.stat().st_mtime)})
    return {"count": len(files), "files": files}


@app.post("/reports/export")
@app.post("/api/reports/export")
def export_report(req: ExportReportRequest, user: dict = Depends(auth_user)) -> Dict[str, Any]:
    summary = analytics_summary(user)
    output_dir = REPORTS_DIR / "exports"
    output_dir.mkdir(parents=True, exist_ok=True)
    fmt = req.format.lower()
    if fmt not in {"json", "csv", "markdown"}:
        raise HTTPException(status_code=400, detail="format must be json, csv, or markdown")
    output_path = output_dir / f"{req.scope}_{user['username']}_{int(now_ts())}.{ 'md' if fmt == 'markdown' else fmt }"
    if fmt == "json":
        output_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    elif fmt == "csv":
        with output_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["metric", "value"])
            writer.writeheader()
            for key, value in summary.items():
                if key != "by_day":
                    writer.writerow({"metric": key, "value": value})
    else:
        output_path.write_text(
            "\n".join(
                [
                    "# EmotionOps System Report",
                    "",
                    f"- Total predictions: `{summary['total_predictions']}`",
                    f"- Total uploads: `{summary['total_uploads']}`",
                    f"- Low-confidence predictions: `{summary['low_confidence_predictions']}`",
                    f"- Model accuracy: `{summary.get('model_accuracy')}`",
                    f"- Model macro-F1: `{summary.get('model_macro_f1')}`",
                    f"- Current model: `{summary.get('current_model')}`",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
    audit("export_report", user, {"path": str(output_path), "format": fmt})
    return {"path": str(output_path), "format": fmt}


@app.get("/audit-log")
@app.get("/api/audit-log")
def audit_log(user: dict = Depends(admin_user)) -> Dict[str, Any]:
    rows = read_jsonl(AUDIT_LOG_PATH)
    rows.sort(key=lambda item: item.get("ts", 0), reverse=True)
    return {"count": len(rows), "items": rows[:200]}


@app.get("/analytics/summary")
@app.get("/api/analytics/summary")
def analytics_summary(user: dict | None = Depends(optional_user)) -> Dict[str, Any]:
    predictions = read_jsonl(PREDICTIONS_PATH)
    uploads = read_jsonl(ANALYTICS_DIR / "uploads.jsonl")
    if user and user.get("role") != "admin":
        predictions = [item for item in predictions if item.get("owner") == user["username"]]
        uploads = [item for item in uploads if item.get("owner") == user["username"]]
    by_day: dict[str, dict[str, int]] = {}
    for item in predictions:
        day = item.get("date", "unknown")
        by_day.setdefault(day, {"predictions": 0, "uploads": 0})
        by_day[day]["predictions"] += 1
    for item in uploads:
        day = item.get("date", "unknown")
        by_day.setdefault(day, {"predictions": 0, "uploads": 0})
        by_day[day]["uploads"] += 1
    current = current_release() or {}
    metrics = current.get("metrics", {})
    return {
        "total_predictions": len(predictions),
        "total_uploads": len(uploads),
        "low_confidence_predictions": sum(1 for item in predictions if item.get("low_confidence")),
        "model_accuracy": metrics.get("accuracy"),
        "model_macro_f1": metrics.get("macro_f1"),
        "current_model": current.get("model_version") or current.get("model_uri"),
        "by_day": [{"date": day, **counts} for day, counts in sorted(by_day.items())],
    }
