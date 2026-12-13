import numpy as np

LABELS = ("joy","sadness","fear","anger","disgust","surprise","contempt","no_emotion")
ALGORITHMS = {"basic":"logistic","pro":"fasttext","vip":"distilbert"}
VERSION = "single-15k-v1"


class Classifier:
    def __init__(self,tier,root,device="cpu"):
        self.tier=tier
        self.device=device
        path=root/tier
        if tier=="basic":
            import joblib
            self.model=joblib.load(path/"basic.joblib")
            assert list(self.model.classes_)==list(range(len(LABELS)))
        elif tier=="pro":
            import torch
            from network import FastText
            self.model=FastText()
            self.model.load_state_dict(torch.load(path/"pro.pt",map_location="cpu",weights_only=True))
            self.model.eval().to(device)
        elif tier=="vip":
            import torch
            from transformers import AutoModelForSequenceClassification,AutoTokenizer
            self.tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
            self.model=AutoModelForSequenceClassification.from_pretrained(
                path,local_files_only=True,dtype=torch.float32).eval().to(device)
            assert [self.model.config.id2label[i] for i in range(len(LABELS))]==list(LABELS)
        else:
            raise ValueError(tier)

    def predict(self,texts):
        if self.tier=="basic":
            return self.model.predict_proba(texts)
        import torch
        with torch.inference_mode():
            if self.tier=="pro":
                from network import features
                bags=[features(s) for s in texts]
                ids=torch.tensor([k for row in bags for k in row],device=self.device)
                offsets=torch.tensor(np.cumsum([0]+[len(x) for x in bags[:-1]]),device=self.device)
                logits=self.model(ids,offsets)
            else:
                inputs=self.tok(texts,max_length=96,padding=True,truncation=True,return_tensors="pt")
                logits=self.model(**inputs.to(self.device)).logits
            return logits.softmax(dim=1).cpu().numpy()
