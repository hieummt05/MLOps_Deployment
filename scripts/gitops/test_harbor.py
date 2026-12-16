import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import harbor as h


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.trees = {s: s for s in h.SERVICES}
        self.old = "sha256:" + "a" * 64
        self.new = "sha256:" + "b" * 64
        self.block = f"  newName: {h.REGISTRY}backend\n  digest: {self.old}\n"

    def test_first_push_and_manual_rebuild(self):
        self.assertEqual(h.plan({}, self.trees, False), list(h.SERVICES))
        self.assertEqual(h.plan(self.trees, self.trees, True), list(h.SERVICES))

    def test_recover_failed_push_and_skip_unchanged(self):
        self.assertEqual(h.plan(self.trees, self.trees, False), [])
        new = dict(self.trees, frontend="updated", crawler="missed")
        self.assertEqual(h.plan(self.trees, new, False), ["crawler", "frontend"])

    def test_only_requested_digest_changes(self):
        model = self.block.replace("backend", "model-service")
        self.assertEqual(h.replace_digest(self.block + model, "backend", self.new),
                         self.block.replace(self.old, self.new) + model)

    def test_invalid_releases(self):
        for content, service, digest in [
                (self.block, "model-service", self.new),
                (self.block, "backend", "latest"),
                (self.block, "frontend", self.new),
                (self.block * 2, "backend", self.new)]:
            with self.assertRaises(ValueError):
                h.replace_digest(content, service, digest)

    def test_shared_backend_excludes_pinned_services(self):
        current = {n: h.REGISTRY + "backend@" + self.old for n in
                   ("backend", "model-router", "prediction-gateway", "evidently-ui")}
        result = h.expected_images(current, "backend", self.new)
        for name in ("backend", "model-router", "prediction-gateway"):
            self.assertEqual(result[name], h.REGISTRY + "backend@" + self.new)
        self.assertEqual(result["evidently-ui"], current["evidently-ui"])
        current["prediction-gateway"] = "unrelated:latest"
        with self.assertRaises(ValueError):
            h.expected_images(current, "backend", self.new)

    @unittest.skipUnless(h.MANIFEST.exists(), "requires checkout of deploy")
    def test_rendered_app_release_matches_expected_images(self):
        # Catch shared-image drift before building or publishing to Harbor.
        with TemporaryDirectory() as directory:
            tree = Path(directory) / "k8s"
            shutil.copytree(h.OVERLAY.parents[1], tree)
            overlay = tree / "overlays/gcp-harbor"
            manifest = overlay / "kustomization.yaml"
            expected = h.render(overlay)
            for service in ("backend", "frontend"):
                expected = h.expected_images(expected, service, self.new)
                manifest.write_text(h.replace_digest(manifest.read_text(), service, self.new))
                self.assertEqual(h.render(overlay), expected)

    @unittest.skipUnless(h.MANIFEST.exists(), "requires checkout of deploy")
    def test_real_overlay(self):
        rendered = h.render()
        for name in h.SERVICES:
            self.assertTrue(rendered[name].startswith(h.REGISTRY + name + "@sha256:"))
            h.replace_digest(h.MANIFEST.read_text(), name, self.new)


if __name__ == "__main__":
    unittest.main()
