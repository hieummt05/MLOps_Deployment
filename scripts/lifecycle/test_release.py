import unittest
import json
from unittest.mock import patch as mock
import release
from release import BASE, BLOCK, TAG, patch

class ReleasePatchTests(unittest.TestCase):
    def test_waits_for_git_revision_even_if_healthy(self):
        stale = dict(status=dict(sync=dict(status="Synced",revision="old"),
                                 health=dict(status="Healthy")))
        def check_once(live):
            self.assertFalse(live())
            raise TimeoutError
        with mock.object(release.sp,"check_output",return_value=json.dumps(stale)) as read, \
                mock.object(release,"wait_for",side_effect=check_once):
            with self.assertRaises(TimeoutError):
                release.verify({"version":"1"},"sha256:"+"a"*64,"new")
            self.assertEqual(read.call_count,1)

    def setUp(self):
        self.original = "    name: (model-service|model-pro|model-vip)\n      value: "+BASE+"\n"
        self.digest = "sha256:"+"a"*64

    def test_only_basic_changes_and_rollback_restores_exact_original(self):
        promoted = patch(self.original,self.digest,"1")
        self.assertTrue(promoted.startswith(self.original+TAG+BLOCK))
        self.assertEqual(promoted,patch(promoted,self.digest,"1"))
        self.assertEqual(self.original,patch(promoted,BASE.split("@")[1],"2"))

    def test_refuse_tampered_overlay_or_bad_digest(self):
        with self.assertRaises(ValueError):
            patch(self.original,"latest","1")
        with self.assertRaises(ValueError):
            patch(self.original+"unknown",self.digest,"1")
        with self.assertRaises(ValueError):
            patch(self.original+TAG+"malicious",self.digest,"1")


if __name__=="__main__":
    unittest.main()
