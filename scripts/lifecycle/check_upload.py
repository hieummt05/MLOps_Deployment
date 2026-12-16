"""Exercise the real deployed trainer code offline, with no Airflow or MLflow writes."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from fastapi import HTTPException
from install_upload_index import build

sys.path[:0] = [sys.argv[1], "scripts/single_emotion"]
import trainer as tr
import upload_batch as batch


def deny(body, dest):
    try:
        batch.claim(tr.ROOT, body, dest)
    except HTTPException as exc:
        assert exc.status_code == 410
        return
    raise AssertionError("Invalid claim accepted")


with TemporaryDirectory() as temp:
    tr.ROOT = Path(temp)
    batch.ARTIFACTS = Path("data/process/models/emotion_single_50k_v1_refit")
    tr.BUNDLE = batch.ARTIFACTS / "private-features-50k.npz"
    tr.model = lambda: tr.joblib.load(batch.ARTIFACTS / "basic/basic.joblib")
    (tr.ROOT / "upload.index").write_bytes(build(Path("data/process/releases")))
    for tier in ("pro", "vip", "basic"):
        if tier != "basic":
            (tr.ROOT / (tier+".npz")).symlink_to(Path("data/private-heads-50k-v1", tier+".npz").resolve())
        body = dict(project_id=42, user="qa", user_id=123, tier=tier)
        rows = [[2, "Happy with the offline QA renderer 705!", 0],
                [3, "It scares me when QA login 706 freezes.", 2]]
        preview = batch.preview(tr.ROOT, tr.DATA_SHA, tr.SPECS,
                                dict(body, rows=rows, total=2, file_sha="f"*64))
        assert preview["accepted"] == 2 and "renderer" not in json.dumps(preview)
        body["data_source"] = preview["source"]
        dest = tr.ROOT / ("qa_" + tier)
        for change in [dict(user_id=99), dict(project_id=8), dict(tier="other")]:
            deny(dict(body, **change), dest)
        info = batch.claim(tr.ROOT, body, dest)
        deny(body, dest)
        tr.save(dest / "request.json", dict(tier=tier, upload=info, data_source="uploaded_50k"))
        result = tr.fit(dest) if tier == "basic" else tr.fit_head(tier, dest)
        assert result["rows"] == 50002
        gate = tr.gate(tier, dest, dict(version="1", metrics=tr.evaluate(tier)))
        assert gate["val_rows"] == 407 and gate["sha256"] == result["sha256"]
        print(tier, result["rows"], gate["metrics"], gate["passed"], flush=True)
        (dest / "extra.npz").write_bytes(b"changed")
        try:
            batch.extra(tier, dest)
        except ValueError:
            pass
        else:
            raise AssertionError("Tampered features accepted")
