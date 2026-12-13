import hashlib
import re

from torch import nn


def features(text):
    words=re.findall(r"(?u)\w+(?:['’]\w+)?|[^\w\s]",text.casefold())[:90]
    grams=["w:"+w for w in words]+["g:"+a+" "+b for a,b in zip(words,words[1:])]
    for word in words:
        token="<"+word+">"
        grams.extend(token[i:i+n] for n in (3,4,5) for i in range(len(token)-n+1))
    return [int.from_bytes(hashlib.blake2s(g.encode(),digest_size=4).digest(),"little")%65536
            for g in grams or ["empty"]]


class FastText(nn.Module):
    """Supervised fastText-style averaged subwords and word bigrams."""
    def __init__(self):
        super().__init__()
        self.emb=nn.EmbeddingBag(65536,64,mode="mean")
        self.head=nn.Linear(64,8)

    def forward(self,ids,offsets):
        return self.head(self.emb(ids,offsets))
