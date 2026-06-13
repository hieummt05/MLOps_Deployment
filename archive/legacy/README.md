# Legacy Project Artifacts

This folder documents the previous project direction and cleanup policy.

The active direction is now:

`English Emotion NLP MLOps with RoBERTa, dataset-level reporting, CI/CD, and GitOps`

Previous artifacts related to Spotify, MoMo, Google Play Vietnamese reviews,
older week reports, annotation exports, and baseline model collections are
intentionally not deleted. They are kept as project history and may still be
useful for comparison, reports, or rollback.

Current active entrypoints:

- `docs/ENGLISH_EMOTION_MLOPS_IMPLEMENTATION_PLAN.md`
- `scripts/build_english_emotion_dataset.py`
- `model/train.py`
- `model/server.py`
- `web-predict-emotion/backend/main.py`
- `web-predict-emotion/frontend/index.html`
- `.github/workflows/train-and-promote.yaml`
- `argocd/application.yaml`

Cleanup rule:

- do not delete legacy data without a separate review;
- do not copy large model binaries into Git;
- keep active deployment metadata in `deployment/current/`;
- keep promoted release history in `deployment/releases/`.
- legacy annotations live in `archive/legacy/annotations/`;
- legacy baseline model bundles live in `archive/legacy/models/`.
- legacy MoMo/Spotify/Google Play/Vietnamese scripts live in `archive/legacy/scripts/`.
