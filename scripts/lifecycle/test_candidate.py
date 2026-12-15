"""Run locally with the 50k runtime on PYTHONPATH; no live release."""
import hashlib
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import os
import numpy as np

HERE = Path(__file__).resolve().parent


class CandidateTests(unittest.TestCase):
    def test_correct_digest_and_validation_shape(self):
        from sklearn.feature_extraction.text import TfidfTransformer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.feature_extraction.text import HashingVectorizer
        import asyncio
        import sys
        sys.path.insert(0,str(HERE.parent/"single_emotion"))
        with patch.dict(os.environ,MODEL_TIER="basic"):
            import app
        with TemporaryDirectory() as raw:
            root=Path(raw)
            (root/"release.txt").write_text("single-50k-v2")
            x=[f"example number word{i}" for i in range(8)]
            vectorizer=HashingVectorizer(n_features=256,alternate_sign=False,norm=None)
            clf=make_pipeline(TfidfTransformer(sublinear_tf=True),LogisticRegression()).fit(vectorizer.transform(x),range(8))
            np.savez_compressed(root/"weights.npz",idf=clf[0].idf_,coef=clf[1].coef_,bias=clf[1].intercept_)
            class Fixture:
                def __init__(self,*args):
                    self.model=make_pipeline(vectorizer,clf)
                def predict(self,texts):
                    return self.model.predict_proba(texts)
            spec=importlib.util.spec_from_file_location("candidate",HERE/"candidate.py")
            mod=importlib.util.module_from_spec(spec)
            with patch("pathlib.Path",return_value=root):
                spec.loader.exec_module(mod)
            mod.Classifier=Fixture
            async def run():
                async with mod.load_model(app.app):
                    result=app.predict("Great app","default")
                    self.assertEqual(result["model_version"],"single-50k-v2")
                    self.assertEqual(result["weights_sha256"],hashlib.sha256((root/"weights.npz").read_bytes()).hexdigest())
                    self.assertEqual(len(result["emotion_labels"]),1)
            asyncio.run(run())


if __name__=="__main__":
    unittest.main()
