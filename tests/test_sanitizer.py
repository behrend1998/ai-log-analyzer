"""Unit-Tests für den Privacy-/DSGVO-Vorfilter."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# src-Ordner in sys.path aufnehmen
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sanitizer import sanitize_text  # noqa: E402


class TestSanitizer(unittest.TestCase):
    def test_masks_ipv4_email_and_user_path(self) -> None:
        raw = (
            "Fehler von 192.168.10.10 für max.mustermann@contoso.de "
            "in C:\\Users\\m.mustermann\\AppData\\Local\\app.log"
        )
        cleaned, stats = sanitize_text(raw)

        self.assertNotIn("192.168.10.10", cleaned)
        self.assertNotIn("max.mustermann@contoso.de", cleaned)
        self.assertNotIn("m.mustermann", cleaned)
        self.assertIn("[IP_MASKIERT]", cleaned)
        self.assertIn("[EMAIL_MASKIERT]", cleaned)
        self.assertIn("C:\\Users\\[USER_MASKIERT]", cleaned)
        self.assertEqual(stats, {"ipv4": 1, "email": 1, "user_path": 1})

    def test_keeps_loopback_ip(self) -> None:
        raw = "Lokaler DNS-Test auf 127.0.0.1 erfolgreich."
        cleaned, stats = sanitize_text(raw)
        self.assertIn("127.0.0.1", cleaned)
        self.assertEqual(stats["ipv4"], 0)


if __name__ == "__main__":
    unittest.main()
