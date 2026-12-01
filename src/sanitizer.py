"""Privacy- & DSGVO-Vorfilter für Log-Daten.

Entfernt bzw. maskiert sensible Informationen (IPv4-Adressen, E-Mail-Adressen,
Windows-Benutzerpfade), bevor Log-Inhalte an ein Sprachmodell (LLM) gesendet werden.
"""

from __future__ import annotations

import re

# Reguläre Ausdrücke für typische sensible Daten in Windows-Logs
IPV4_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
WIN_USER_PATH_PATTERN = re.compile(r"([A-Za-z]:\\Users\\)([^\\/\s\"']+)", re.IGNORECASE)


def sanitize_text(text: str) -> tuple[str, dict[str, int]]:
    """Maskiert sensible Muster im Text und gibt (bereinigter_text, statistik) zurück."""
    stats = {"ipv4": 0, "email": 0, "user_path": 0}

    def _replace_ipv4(match: re.Match[str]) -> str:
        ip = match.group(0)
        # Loopback-Adresse (127.0.0.1) darf zur Diagnose erkennbar bleiben
        if ip == "127.0.0.1":
            return ip
        stats["ipv4"] += 1
        return "[IP_MASKIERT]"

    def _replace_email(_match: re.Match[str]) -> str:
        stats["email"] += 1
        return "[EMAIL_MASKIERT]"

    def _replace_user_path(match: re.Match[str]) -> str:
        stats["user_path"] += 1
        return f"{match.group(1)}[USER_MASKIERT]"

    cleaned = IPV4_PATTERN.sub(_replace_ipv4, text)
    cleaned = EMAIL_PATTERN.sub(_replace_email, cleaned)
    cleaned = WIN_USER_PATH_PATTERN.sub(_replace_user_path, cleaned)

    return cleaned, stats
