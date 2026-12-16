"""Install a private membership index without exporting reviews or held-out labels."""
import argparse
import csv
import hashlib
import hmac
import io
import json
from pathlib import Path
import secrets
import subprocess
import unicodedata

BASE = "f31ae2ced547d0ff84107c789c789605723d8fa15626be70d48af993feaf2cb9"
SPLITS = {"development/validation", "development/calibration", "holdout/regular_test", "holdout/hard_test"}


def build(root):
    release = root / "emotion_single_50k_v1"
    manifest = json.loads((release / "manifest.json").read_text())
    if manifest["sha256"] != BASE or set(manifest["untouched"]) != SPLITS:
        raise ValueError("Unexpected 50K release")
    key = secrets.token_bytes(32)
    fingerprints = set()
    sources = [(release / "train.csv", BASE, 50000)]
    for split, info in manifest["untouched"].items():
        sources.append((root / "app_review_emotion_multilabel_v1" / (split + ".csv"),
                        info["sha256"], info["original"]))
    for path, expected, size in sources:
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("Source checksum mismatch")
        rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        count = 0
        for row in rows:
            text = " ".join(unicodedata.normalize("NFKC", row["raw_text"]).casefold().split())
            fingerprints.add(hmac.digest(key, text.encode(), "sha256"))
            count += 1
        if count != size:
            raise ValueError("Unexpected split size")
    return bytes.fromhex(BASE) + key + b"".join(sorted(fingerprints))


INSTALL = """
import hashlib, os, pathlib, sys, tempfile
data = sys.stdin.buffer.read()
if hashlib.sha256(data).hexdigest() != sys.argv[1]:
    raise ValueError('Incomplete transfer')
root = pathlib.Path('/private/50k-v1')
with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
    tmp.write(data)
os.replace(tmp.name, root / 'upload.index')
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--install-kubeconfig", type=Path)
    args = parser.parse_args()
    data = build(Path("data/process/releases"))
    print("Unique fingerprints:", len(data) // 32 - 2)
    if args.install_kubeconfig:
        subprocess.run(["kubectl", "--kubeconfig", str(args.install_kubeconfig),
                        "-n", "mlops-sentiment", "exec", "-i", "deploy/basic-training",
                        "--", "python", "-c", INSTALL, hashlib.sha256(data).hexdigest()],
                       input=data, check=True)
        print("Installed private upload index")
