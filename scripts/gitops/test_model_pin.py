"""Offline check: explicitly pinned model versions must not silently fall back."""
from pathlib import Path
import os
import runpy
import sys
import unittest
from unittest.mock import MagicMock, patch


class PinTests(unittest.TestCase):
    def test_unavailable_version_does_not_load_production(self):
        mlflow = MagicMock()
        mlflow.sklearn.load_model.side_effect = RuntimeError("missing model")
        modules = {"mlflow": mlflow, "mlflow.sklearn": mlflow.sklearn,
                   "mlflow.tracking": mlflow.tracking, "pika": MagicMock(),
                   "fastapi": MagicMock()}
        app = Path(__file__).resolve().parents[2] / "model/app.py"
        env = {"MODEL_NAME": "Sentiment_Basic_Model", "MODEL_TARGET": "7",
               "MLFLOW_TRACKING_URI": "http://mlflow.test"}
        with patch.dict(sys.modules, modules), patch.dict(os.environ, env):
            load = runpy.run_path(str(app))["load_model_for_project"]
            self.assertEqual(load("default"), (None, None))
        mlflow.sklearn.load_model.assert_called_once_with("models:/Sentiment_Basic_Model/7")


if __name__ == "__main__":
    unittest.main()
