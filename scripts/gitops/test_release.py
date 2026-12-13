"""Run against a clean checkout of deploy. Temporary copies only, no cluster or registry."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml
import release

SHA = "a" * 40


@unittest.skipUnless(os.environ.get("GITOPS_CHECKOUT"), "Set GITOPS_CHECKOUT to a deploy checkout")
class ReleaseTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.repo = Path(work.name)
        source = Path(os.environ["GITOPS_CHECKOUT"]) / "k8s"
        shutil.copytree(source, self.repo / "k8s")

    def run_ci(self, *options):
        with patch.object(sys, "argv", ["release.py", str(self.repo), "--sha", SHA, *options]):
            release.main()

    def snapshot(self):
        return {p.relative_to(self.repo).as_posix(): p.read_bytes()
                for p in self.repo.rglob("*.yaml")}

    def test_pin_only_vip(self):
        before = self.snapshot()
        args = ("--mode", "model", "--model", "Sentiment_Vip_Model", "--target", "7")
        self.run_ci(*args)
        after = self.snapshot()
        self.assertEqual({k for k in after if before.get(k) != after[k]}, {
            "k8s/overlays/local/kustomization.yaml", "k8s/overlays/local/pins/model-vip.yaml"})
        config = yaml.safe_load(after["k8s/overlays/local/kustomization.yaml"])
        self.assertEqual([i["name"] for i in config["images"] if i["newTag"] == SHA],
                         ["mlops/model-vip"])
        self.run_ci(*args)
        self.assertEqual(after, self.snapshot())

    def test_gcp_is_separate(self):
        before = self.snapshot()
        self.run_ci("--mode", "all", "--environment", "gcp")
        after = self.snapshot()
        key = "k8s/overlays/gcp/kustomization.yaml"
        self.assertEqual([p for p in after if before[p] != after[p]], [key])
        self.assertNotIn(b"not-published", after[key])

    def test_all_then_refresh(self):
        self.run_ci("--mode", "all")
        before = self.snapshot()
        self.run_ci("--mode", "refresh", "--run", "123-4")
        after = self.snapshot()
        self.assertEqual([p for p in after if before[p] != after[p]],
                         ["k8s/overlays/local/pins/model-service.yaml"])
        result = subprocess.check_output(["kubectl", "kustomize", str(self.repo / "k8s")])
        self.assertEqual(result.count(b"gitops.mlops/refresh: 123-4"), 1)

    def test_invalid_version_never_builds(self):
        with patch.object(release, "build") as build, self.assertRaises(ValueError):
            self.run_ci("--mode", "model", "--model", "Sentiment_Basic_Model",
                        "--target", "7; exit", "--publish")
        build.assert_not_called()

    def test_detect_changes(self):
        self.assertEqual(release.changed_images(["docs/x", "backend/app.py"]), {"backend"})
        self.assertEqual(release.changed_images(["model/monitoring/Dockerfile"]), {"spotify-monitoring"})
        self.assertEqual(release.changed_images(["model/requirements.txt"]),
                         {"sentiment-trainer", "model-service"})

    def test_failed_image_push_stops_release(self):
        with patch.object(release.subprocess, "run", side_effect=[
            None, subprocess.CalledProcessError(1, "docker push")]) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                release.build({"frontend", "backend"}, release.REGISTRIES["local"], SHA)
            self.assertEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
