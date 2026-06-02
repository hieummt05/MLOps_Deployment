# English Emotion Release Storage

This folder keeps archived English emotion training runs.

Tracked files:

- `release.json`
- `metrics.json`
- `dataset_manifest.json`
- `DEPLOYMENT_ARTIFACTS.md`

Large local comparison artifacts live under `artifacts/` and are ignored by Git:

- dataset snapshot
- model artifact downloaded from MLflow or a local URI
- copied report, if present

Use `scripts/archive_english_emotion_release.py` after training to snapshot a run
for later comparison, even if it is not promoted to `deployment/current/`.
