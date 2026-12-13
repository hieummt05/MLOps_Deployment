"""Train single-target models and record cross-fitted predictions for routing."""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold
from freeze import read, digest, OUT, OLD, LABELS

DIR = OUT.parent.parent/"models/emotion_single_15k_v1"
BASE = "distilbert-base-uncased"
SEED = 42


def load():
    assert digest(OUT/"train.csv")==json.loads((OUT/"manifest.json").read_text())["sha256"]
    train=read(OUT/"train.csv")
    assert len(train)==15000 and train.emotion.isin(LABELS).all()
    return train.raw_text.tolist(),np.array([LABELS.index(t) for t in train.emotion])


def distil_cache(texts):
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    model=AutoModelForSequenceClassification.from_pretrained(BASE,local_files_only=True,num_labels=8,
        problem_type="single_label_classification",id2label=dict(enumerate(LABELS)),
        label2id={v:k for k,v in enumerate(LABELS)})
    model.distilbert.requires_grad_(False)
    last=model.distilbert.transformer.layer[-1]
    last.requires_grad_(True)
    model.eval().cuda()
    data=tok(texts,max_length=96,truncation=True,padding="max_length",return_tensors="pt")
    cache=[]
    with torch.no_grad(), torch.autocast("cuda",dtype=torch.float16):
        for i in range(0,len(texts),32):
            inputs={k:v[i:i+32].cuda() for k,v in data.items()}
            hidden=model.distilbert(**inputs,output_hidden_states=True).hidden_states[-2]
            cache.append(hidden.half().cpu())
            if i%3200==0: print("cached",i)
    cached=torch.cat(cache)
    mask=data["attention_mask"]
    def forward(ids):
        x=cached[ids].cuda()
        bias=(1-mask[ids].cuda()[:,None,None,:]).half()*-1e4
        state=last(x.float(),attention_mask=bias)
        return model.classifier(model.dropout(model.pre_classifier(state[:,0]).relu()))
    def save(path):
        model.half().save_pretrained(path)
        tok.save_pretrained(path)
    return model,forward,save


def neural(kind,texts,y,folds):
    import torch
    torch.manual_seed(SEED)
    if kind=="vip":
        model,forward,save=distil_cache(texts)
        epochs,lr,bs=3,5e-5,32
    else:
        from network import FastText,features
        model=FastText().cuda()
        features_all=[torch.tensor(features(s),dtype=torch.long) for s in texts]
        def forward(ids):
            bags=[features_all[i] for i in ids]
            offsets=np.cumsum([0]+[len(x) for x in bags[:-1]])
            return model(torch.cat(bags).cuda(),torch.tensor(offsets,device="cuda"))
        def save(path):
            torch.save(model.cpu().state_dict(),path/"pro.pt")
        epochs,lr,bs=9,0.009,96
    params=[p for p in model.parameters() if p.requires_grad]
    initial=[p.detach().clone() for p in params]
    targets=torch.tensor(y,device="cuda")
    oof=np.zeros((len(texts),8))
    for fold,(train,val) in enumerate(folds):
        with torch.no_grad():
            for p,base in zip(params,initial): p.copy_(base)
        opt=torch.optim.AdamW(params,lr=lr)
        weight=(np.bincount(y[train]).max()/np.bincount(y[train]))**0.35
        lossfn=torch.nn.CrossEntropyLoss(weight=torch.tensor(weight,dtype=torch.float32,device="cuda"))
        scaler=torch.amp.GradScaler("cuda",enabled=kind=="vip")
        for epoch in range(epochs):
            model.train()
            order=np.random.default_rng(SEED+epoch).permutation(train)
            for j in range(0,len(order),bs):
                ids=order[j:j+bs]
                opt.zero_grad(set_to_none=True)
                with torch.autocast("cuda",enabled=kind=="vip",dtype=torch.float16):
                    loss=lossfn(forward(ids),targets[ids])
                scaler.scale(loss).backward()
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(params,1.)
                scaler.step(opt)
                scaler.update()
            print(kind,fold,epoch+1,round(loss.item(),3))
        model.eval()
        if val is None:
            save(DIR/kind)
        else:
            with torch.no_grad(),torch.autocast("cuda",enabled=kind=="vip"):
                for j in range(0,len(val),bs):
                    ids=val[j:j+bs]
                    oof[ids]=forward(ids).float().softmax(dim=1).cpu().numpy()
            print("fold accuracy",np.mean(oof[val].argmax(1)==y[val]))
    return oof


def basic(texts,y,folds):
    import joblib
    from sklearn.pipeline import make_pipeline,make_union
    from sklearn.feature_extraction.text import HashingVectorizer,TfidfTransformer
    from sklearn.linear_model import LogisticRegression
    features=make_union(
        HashingVectorizer(ngram_range=(1,2),n_features=65536,alternate_sign=False,norm=None),
        HashingVectorizer(analyzer="char_wb",ngram_range=(3,5),n_features=65536,alternate_sign=False,norm=None))
    raw=features.transform(texts)
    oof=np.zeros((len(texts),8))
    for train,val in folds:
        weights=(np.bincount(y[train]).max()/np.bincount(y[train]))**0.35
        clf=make_pipeline(TfidfTransformer(sublinear_tf=True),
                          LogisticRegression(C=5,solver="lbfgs",max_iter=320,tol=0.00003))
        clf.fit(raw[train],y[train],logisticregression__sample_weight=weights[y[train]])
        print("Iterations:",clf[-1].n_iter_)
        if val is None:
            joblib.dump(make_pipeline(features,clf),DIR/"basic/basic.joblib",compress=3)
        else:
            oof[val]=clf.predict_proba(raw[val])
            print("fold accuracy",np.mean(oof[val].argmax(1)==y[val]))
    return oof


def train(kind):
    texts,y=load()
    (DIR/kind).mkdir(exist_ok=True,parents=True)
    folds=list(StratifiedKFold(3,shuffle=True,random_state=SEED).split(texts,y))+[(np.arange(len(y)),None)]
    if kind=="basic":
        oof=basic(texts,y,folds)
    else:
        oof=neural(kind,texts,y,folds)
    assert np.allclose(oof.sum(axis=1),1.,atol=1e-5)
    np.save(DIR/(kind+"_oof.npy"),oof)
    print(kind,"OOF accuracy",np.mean(oof.argmax(1)==y))


if __name__=="__main__":
    train(sys.argv[1])
