"""Router training uses OOF labels only. Evaluate on unmodified single-target rows."""
from collections import Counter
import json
import numpy as np
import torch
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from services.bulk_router import TIERS, DIM, counts, choose
from train import DIR, load
from freeze import OLD, read, OUT, digest
from inference import LABELS, Classifier, VERSION


def fit_router(texts,y,probs):
    target=np.full(len(y),"",dtype="<U5")
    for t in TIERS:
        target[(target=="") & (probs[t].argmax(1)==y)]=t
    idx=np.flatnonzero(target!="")
    cols,values,ptr=[],[],[0]
    for i in idx:
        row=counts(texts[i])
        cols.extend(row)
        values.extend(row.values())
        ptr.append(len(cols))
    x=csr_matrix((values,cols,ptr),shape=(len(idx),DIM),dtype=float)
    pipe=make_pipeline(TfidfTransformer(sublinear_tf=True),
                       LogisticRegression(C=2,class_weight="balanced",solver="lbfgs",max_iter=400))
    pipe.fit(x,target[idx])
    tf,clf=pipe.steps[0][1],pipe.steps[1][1]
    obj={"version":"bulk-"+VERSION,"idf":tf.idf_.tolist(),
         "classes":{str(t):dict(weights=w.tolist(),bias=float(b))
                    for t,w,b in zip(clf.classes_,clf.coef_,clf.intercept_)}}
    assert set(obj["classes"])==set(TIERS)
    assert [choose(obj,texts[i]) for i in idx]==pipe.predict(x).tolist()
    (DIR/"router.json").write_text(json.dumps(obj,separators=(",",":"),allow_nan=False))
    return obj,dict(Counter(target))


def metrics(y,p):
    correct=p.argmax(1)==y
    return {"rows":len(y),"correct":int(correct.sum()),"accuracy":float(correct.mean()),
            "macro_f1_8":float(f1_score(y,p.argmax(1),labels=range(8),average="macro",zero_division=0)),
            "wrong_ge_0.9":int(((~correct)&(p.max(1)>=0.9)).sum())}


if __name__=="__main__":
    texts,y=load()
    pred={t:np.load(DIR/(t+"_oof.npy")) for t in TIERS}
    router,targets=fit_router(texts,y,pred)
    report={"train_sha256":digest(OUT/"train.csv"),"router_targets":targets,
            "oof":{t:metrics(y,p) for t,p in pred.items()}}
    print(targets,report["oof"])
    engines={t:Classifier(t,DIR,"cuda" if torch.cuda.is_available() else "cpu") for t in TIERS}
    for name in ["development/validation","holdout/regular_test","holdout/hard_test"]:
        df=read(OLD/(name+".csv"))
        df=df[df.emotion_labels.isin(LABELS)]
        lines=df.raw_text.tolist()
        y=np.array([LABELS.index(v) for v in df.emotion_labels])
        pred={t:np.vstack([model.predict(lines[i:i+32]) for i in range(0,len(lines),32)])
              for t,model in engines.items()}
        routes=[choose(router,line) for line in lines]
        pred["router"]=np.stack([pred[t][i] for i,t in enumerate(routes)])
        assert all(np.isfinite(p).all() and np.allclose(p.sum(1),1) for p in pred.values())
        report[name]={"support":dict(Counter(df.emotion_labels)),"routes":dict(Counter(routes)),
                      **{t:metrics(y,p) for t,p in pred.items()}}
        print(name,report[name])
    (DIR/"results.json").write_text(json.dumps(report,indent=2))
