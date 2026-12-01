"""Unit-Tests für die Exception-Based Watchdog-Logik."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from watchdog import needs_attention  # noqa: E402


class TestWatchdog(unittest.TestCase):
    def test_client_diagnostics_ok_no_alert(self) -> None:
        flag, _ = needs_attention({"OverallStatus": "OK"})
        self.assertFalse(flag)

    def test_client_diagnostics_warn_triggers_alert(self) -> None:
        flag, reason = needs_attention({"OverallStatus": "WARN"})
        self.assertTrue(flag)
        self.assertIn("WARN", reason)

    def test_nis2_audit_fail_triggers_alert(self) -> None:
        flag, reason = needs_attention({"Summary": {"Pass": 10, "Warn": 1, "Fail": 1}})
        self.assertTrue(flag)
        self.assertIn("1 FAIL", reason)

    def test_nis2_audit_all_pass_no_alert(self) -> None:
        flag, _ = needs_attention({"Summary": {"Pass": 12, "Warn": 0, "Fail": 0}})
        self.assertFalse(flag)


if __name__ == "__main__":
    unittest.main()
