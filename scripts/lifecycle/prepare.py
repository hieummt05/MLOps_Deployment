"""Build a private sparse bundle for the 50K demo. No review strings or IDs."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
from scipy import sparse

LABELS = ("joy","sadness","fear","anger","disgust","surprise","contempt","no_emotion")


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser()
    p.add_argument("data",type=Path,help="Local data/process directory")
    p.add_argument("output",type=Path)
    args = p.parse_args()
    src = args.data/"releases/emotion_single_50k_v1"
    manifest = json.loads((src/"manifest.json").read_text())
    model = joblib.load(args.data/"models/emotion_single_50k_v1_refit/basic/basic.joblib")
    if manifest["sha256"] != "f31ae2ced547d0ff84107c789c789605723d8fa15626be70d48af993feaf2cb9":
        sys.exit("Unexpected 50K source")
    values = {}
    def pack(key,path,expected,n,column):
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest()!=expected:
            sys.exit("Source mismatch: "+key)
        df = pd.read_csv(io.BytesIO(content),dtype=str,keep_default_na=False)
        df = df[df[column].isin(LABELS)]
        y = np.array([LABELS.index(x) for x in df[column]],dtype=np.int8)
        x = sparse.csr_matrix(model[0].transform(df.raw_text.tolist()))
        if x.shape!=(n,131072) or len(y)!=n:
            sys.exit("Bad shape")
        for k,v in dict(data=x.data,indices=x.indices,indptr=x.indptr,y=y).items():
            values[key+"_"+k] = v
        print(key,x.shape)
        return set(df.review_id)
    train = pack("train",src/"train.csv",manifest["sha256"],50000,"emotion")
    val = pack("val",args.data/"releases/app_review_emotion_multilabel_v1/development/validation.csv",
               manifest["untouched"]["development/validation"]["sha256"],407,"emotion_labels")
    if train & val:
        sys.exit("Train/validation overlap")
    with args.output.open("xb") as f:
        np.savez_compressed(f,**values)
    print(hashlib.sha256(args.output.read_bytes()).hexdigest(),args.output.stat().st_size)


if __name__=="__main__":
    main()
