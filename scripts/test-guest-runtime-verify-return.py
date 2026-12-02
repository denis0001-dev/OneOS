#!/usr/bin/env python3
"""verify-return restores pruned KSU live tables via host-grant, not allowlist bind."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = (ROOT / "switcher/assets/guest_runtime.sh").read_text()
VERIFY = RUNTIME.split("verify-return)", 1)[1].split("\nesac", 1)[0]


class VerifyReturnRestoreTest(unittest.TestCase):
    def test_no_allowlist_bind_in_baseline(self):
        base = RUNTIME.split("baseline)", 1)[1].split("\nesac", 1)[0]
        self.assertNotIn("allowlist.saved", base)
        self.assertNotIn("allowlist.protected", base)
        self.assertIn("detach_stale_allowlist_bind", RUNTIME)

    def test_drift_restores_from_switch_baseline(self):
        self.assertIn("restore_host_root_from_baseline", RUNTIME)
        self.assertIn("restore_packages_from_baseline", RUNTIME)
        self.assertIn("capture_grant_packages", RUNTIME)
        self.assertIn("grant-packages.txt", RUNTIME)
        self.assertIn("sync_host_root_from_baseline", RUNTIME)
        self.assertIn("detach_stale_allowlist_bind", RUNTIME)
        self.assertIn("restore-host-grants)", RUNTIME)
        self.assertIn("live grant table drifted", VERIFY)
        self.assertIn("--host-grant-core", RUNTIME)

    def test_verify_syncs_before_detach(self):
        sync = VERIFY.find("sync_host_root_from_baseline")
        detach = VERIFY.find("detach_stale_allowlist_bind")
        self.assertGreater(sync, 0)
        self.assertGreater(detach, sync)


if __name__ == "__main__":
    unittest.main()