# Single-label emotion, demo v1

From the private data root, with this checkout in REPO and a Python environment
with pandas, numpy, scipy, sklearn, torch (CUDA), transformers and FastAPI:

```bash
export PYTHONPATH="$REPO/backend"
python "$REPO/scripts/single_emotion/freeze.py"  # once, on the reviewed source files
for tier in basic pro vip; do
  python "$REPO/scripts/single_emotion/train.py" "$tier" || break
done
python "$REPO/scripts/single_emotion/evaluate.py"
```

Keep data/process private. The frozen CSV is AI-assisted, not an independent
human gold set. Check manifest.json before training. Use a new release directory
and version for any changed dataset. The holdouts come from the previous
multi-label dataset; only rows with exactly one original label are scored.
Macro F1 uses all eight labels with zero for absent classes. A score of 0.90
is not a calibrated probability of correctness.

The 3-fold out-of-fold predictions train a cost-ordered router. It learns the
first correct tier (basic, pro, vip); all-wrong rows are excluded from router
training. Its score in results.json measures the selected classifier, not the
accuracy of predicting tier IDs. It is for CSV only. Instant Auto uses Basic
then VIP with Basic fallback, not a calibrated early exit.

Runtime: app.py, inference.py, network.py in /app, artifacts/{basic,pro,vip}
from data/process/models/emotion_single_15k_v1. Start uvicorn app:app on
port 8000 with MODEL_TIER set. The separate backend.services.bulk_router
reads the versioned router.json as weights.json. Pin the image and matching
router weights in the GCP overlay. Never commit training rows or weights.
