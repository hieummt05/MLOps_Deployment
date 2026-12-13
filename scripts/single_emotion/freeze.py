"""Freeze AI-assisted training labels, never write to source reviews or holdouts."""
import hashlib
import json
from pathlib import Path
import unicodedata
import pandas as pd

ROOT = Path("data/process")
OUT = ROOT / "releases/emotion_single_15k_v1"
OLD = ROOT / "releases/app_review_emotion_multilabel_v1"
LABELS = ["joy", "sadness", "fear", "anger", "disgust", "surprise", "contempt", "no_emotion"]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig").set_index("review_id", verify_integrity=True)


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def freeze():
    base = ROOT / "annotation/emotion_train15k_recheck_v0_3"
    files = [ROOT / "releases/app_review_emotion_multilabel_v1_2_train15k/development/train.csv",
             base / "astra-medium/review_15k.csv",
             base / "human_single_6254_astra_high/review_6254_astra_high.csv",
             ROOT / "annotation/emotion_single_35k/topup_15k/review_topup_30.csv"]
    source, medium, high, topup = map(read, files)
    assert len(source) == len(medium) == 15000 and set(source.index) == set(medium.index)
    assert len(high) == 6254 and set(high.index) <= set(medium.index)
    assert len(topup) == 30 and not set(topup.index) & set(source.index)
    assert all((df.human_action == "").all() for df in (medium, high, topup)), "Reconcile manual changes first"
    assert high.raw_text.equals(medium.loc[high.index].raw_text)
    assert all(m == s or m == "'" + s for m, s in zip(medium.loc[source.index].raw_text, source.raw_text))
    excluded = high.high_choice.isin(["exclude_uninterpretable", "exclude_off_topic"])
    assert excluded.sum() == 30
    a = medium.drop(index=high.index)
    assert (a.ai_annotation_status == "usable").all()
    b = high[~excluded]
    parts = []
    for df, label, ambiguous, origin in [(a,"ai_emotion_labels","ai_ambiguous","astra_medium"),
                                         (b,"high_choice","high_ambiguous","astra_high"),
                                         (topup,"ai_choice","ai_ambiguous","astra_topup")]:
        p = df[["app_name","raw_text"]].copy() if origin=="astra_topup" else source.loc[df.index,["app_name","raw_text"]].copy()
        p["emotion"] = df[label]
        p["ambiguous"] = df[ambiguous]
        p["label_source"] = origin
        parts.append(p)
    out = pd.concat(parts, verify_integrity=True)
    out["split"] = "train"
    texts = set(out.raw_text.map(norm))
    assert len(out) == 15000 and set(out.emotion) == set(LABELS)
    assert len(texts) == len(out) and "" not in texts
    stats = {}
    for name in ["development/validation", "development/calibration", "holdout/regular_test", "holdout/hard_test"]:
        path = OLD / (name + ".csv")
        ref = read(path)
        assert not set(ref.index) & set(out.index)
        assert not set(ref.raw_text.map(norm)) & texts
        assert not (set(ref.duplicate_group_id) & set(source.duplicate_group_id) - {""})
        stats[name] = {"original":len(ref), "single_only":int(ref.emotion_labels.isin(LABELS).sum()), "sha256":digest(path)}
    report = dict(rows=len(out), gold=False, classes=out.emotion.value_counts().to_dict(),
                  ambiguous=out.ambiguous.value_counts().to_dict(), origin=out.label_source.value_counts().to_dict(),
                  excluded=high[excluded].high_choice.value_counts().to_dict(),
                  sources={str(p):digest(p) for p in files}, untouched=stats)
    OUT.mkdir(exist_ok=False)
    out.to_csv(OUT/"train.csv",encoding="utf-8-sig")
    report["sha256"] = digest(OUT/"train.csv")
    (OUT/"manifest.json").write_text(json.dumps(report,indent=2))
    print(OUT,report["classes"],report["ambiguous"],report["sha256"])


if __name__=="__main__":
    freeze()
