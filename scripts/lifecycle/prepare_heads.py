"""Local-only export. No reviews, IDs or tokens leave the training machine."""
from pathlib import Path
import sys, os, hashlib, json
import numpy as np
import pandas as pd
import torch
from build50 import FILES
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"single_emotion"))
from inference import Classifier, LABELS

def examples():
    # 10 templates x 10 distinct app surfaces. Labels fixed, never inferred.
    templates = [
        ("I love the new {}",0),("I am so happy with the {}",0),
        ("I feel sad that they removed the {}",1),("I'm scared to use the {}",2),
        ("I am furious about the broken {}",3),("I hate how the {} keeps crashing",3),
        ("The spam on the {} is disgusting",4),("Wow, I never expected the {} to work offline",5),
        ("The {} is a pathetic joke",6),("The {} is in the settings menu",7)]
    areas = ["video player","search tab","widget","inbox","account page","download button",
             "help page","music library","review screen","new dashboard"]
    return zip(*[(text.format(area),label) for text,label in templates for area in areas])



def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def export(tier, root, texts, y, source, output):
    file = "pro/pro.pt" if tier=="pro" else "vip/model.safetensors"
    for name, expected in FILES.items():
        if name.startswith(tier+"/") and sha(root/name)!=expected:
            raise ValueError("Artifact checksum mismatch: "+name)
    engine=Classifier(tier,root,"cuda" if torch.cuda.is_available() else "cpu")
    head=engine.model.head if tier=="pro" else engine.model.classifier
    captured=[]
    def collect(layer,inputs):
        captured.append(inputs[0].detach().cpu().numpy().copy())
    handle=head.register_forward_pre_hook(collect)
    prob=[]
    try:
        for i in range(0,len(texts),64):
            prob.append(engine.predict(texts[i:i+64]))
            if i%6400==0: print(tier,i,flush=True)
    finally:
        handle.remove()
    x=np.concatenate(captured)
    w=head.weight.detach().cpu().numpy()
    b=head.bias.detach().cpu().numpy()
    logits=x@w.T+b
    z=np.exp(logits-logits.max(1,keepdims=True))
    np.testing.assert_allclose(z/z.sum(1,keepdims=True),np.concatenate(prob),rtol=2e-4,atol=2e-5)
    if x.shape!=(50507,w.shape[1]) or not np.isfinite(x).all():
        raise ValueError("Unexpected dimensions")
    path=output/(tier+".npz")
    with path.open("xb") as f:
        np.savez_compressed(f,x=x,y=y,coef=w,bias=b,base=FILES[file],source=source)
    print(tier,sha(path),path.stat().st_size,flush=True)


if __name__=="__main__":
    os.umask(0o077)
    data=Path("data/process")
    root=data/"models/emotion_single_50k_v1_refit"
    release=data/"releases/emotion_single_50k_v1"
    m=json.loads((release/"manifest.json").read_text())
    tr=release/"train.csv"
    va=data/"releases/app_review_emotion_multilabel_v1/development/validation.csv"
    if sha(tr)!=m["sha256"] or sha(va)!=m["untouched"]["development/validation"]["sha256"]:
        sys.exit("Unverified sources")
    t,v=[pd.read_csv(p,dtype=str,keep_default_na=False) for p in (tr,va)]
    v=v[v.emotion_labels.isin(LABELS)]
    if len(t)!=50000 or len(v)!=407 or set(t.review_id)&set(v.review_id):
        sys.exit("Invalid split")
    a,b=examples()
    texts=list(t.raw_text)+list(a)+list(v.raw_text)
    y=np.array([LABELS.index(s) for s in t.emotion]+list(b)+[LABELS.index(s) for s in v.emotion_labels],np.int8)
    output=Path(sys.argv[1])
    output.mkdir(parents=True,exist_ok=True)
    for tier in sys.argv[2:] or ("pro","vip"):
        export(tier,root,texts,y,m["sha256"],output)
