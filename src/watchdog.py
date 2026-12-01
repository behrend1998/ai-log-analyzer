"""Autonomer Exception-Based IT-Watchdog für ai-log-analyzer.

Prüft konfigurierte Report-Ordner (z. B. aus ps-client-diagnostics oder
ps-nis2-endpoint-audit) auf neue JSON-Berichte. Nur bei erkannten Auffälligkeiten
(WARN / CRIT / FAIL) wird automatisch der Privacy-Filter + das lokale LLM (Ollama)
gestartet und ein Markdown-Alert erzeugt (Human-in-the-Loop).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from llm_client import LLMClientError, query_demo, query_gemini, query_ollama
from main import load_log_content
from prompts import SYSTEM_PROMPT, build_user_prompt
from sanitizer import sanitize_text


def needs_attention(json_data: dict) -> tuple[bool, str]:
    """Prüft, ob ein Diagnose- oder NIS-2-JSON-Bericht eine KI-Auswertung auslösen soll."""
    # 1. Schema aus ps-client-diagnostics
    overall = str(json_data.get("OverallStatus", "")).upper()
    if overall in {"WARN", "CRIT"}:
        return True, f"Client-Diagnose meldet Status '{overall}'"

    # 2. Schema aus ps-nis2-endpoint-audit
    summary = json_data.get("Summary")
    if isinstance(summary, dict):
        fail_count = int(summary.get("Fail", 0) or 0)
        warn_count = int(summary.get("Warn", 0) or 0)
        if fail_count > 0 or warn_count > 0:
            return True, f"NIS-2 Audit meldet {fail_count} FAIL und {warn_count} WARN"

    return False, "Alle Prüfungen im grünen Bereich"


def load_state(state_file: Path) -> set[str]:
    """Lädt bereits verarbeitete Dateinamen, um doppelte Analysen zu vermeiden."""
    if not state_file.exists():
        return set()
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
        return set(data.get("processed_files", []))
    except (json.JSONDecodeError, OSError):
        return set()


def save_state(state_file: Path, processed: set[str]) -> None:
    state_file.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "processed_files": sorted(processed),
    }
    state_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def run_watchdog_once(
    watch_dirs: list[Path],
    provider: str = "ollama",
    model: str = "",
    alerts_dir: Path | None = None,
    state_file: Path | None = None,
) -> int:
    """Durchsucht alle überwachten Ordner einmalig nach neuen auffälligen JSON-Reports."""
    repo_root = Path(__file__).resolve().parent.parent
    alerts_path = alerts_dir or (repo_root / "reports" / "alerts")
    state_path = state_file or (repo_root / "reports" / ".watchdog_state.json")

    processed = load_state(state_path)
    checked = 0
    alerts_created = 0

    print("=" * 60)
    print("  ai-log-analyzer – Autonomer IT-Watchdog (Exception-Based)")
    print("=" * 60)

    for folder in watch_dirs:
        if not folder.exists():
            print(f"[INFO] Überwachungsordner existiert noch nicht: {folder}")
            continue

        json_files = sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime)
        for jf in json_files:
            file_key = str(jf.resolve())
            if file_key in processed:
                continue

            checked += 1
            try:
                data = json.loads(jf.read_text(encoding="utf-8-sig"))
            except (json.JSONDecodeError, OSError) as exc:
                print(f"[WARN] Konnte JSON nicht lesen ({jf.name}): {exc}")
                continue

            alert_needed, reason = needs_attention(data)
            if not alert_needed:
                print(f"[OK]    {jf.name} -> {reason} (kein KI-Aufruf nötig)")
                processed.add(file_key)
                continue

            print(f"[ALERT] {jf.name} -> {reason}")
            raw_content = load_log_content(jf)
            sanitized, stats = sanitize_text(raw_content)
            print(
                f"        Privacy-Filter: {stats['ipv4']} IP(s), "
                f"{stats['email']} E-Mail(s), {stats['user_path']} Pfad(e) maskiert."
            )

            user_prompt = build_user_prompt(sanitized)
            try:
                if provider == "ollama":
                    used_model = model or "qwen2.5:7b"
                    analysis = query_ollama(SYSTEM_PROMPT, user_prompt, model=used_model)
                elif provider == "gemini":
                    used_model = model or "gemini-2.5-flash"
                    analysis = query_gemini(SYSTEM_PROMPT, user_prompt, model=used_model)
                else:
                    used_model = "demo-offline"
                    analysis = query_demo(user_prompt)
            except LLMClientError as exc:
                print(f"[FEHLER] KI-Analyse für {jf.name} fehlgeschlagen: {exc}", file=sys.stderr)
                continue

            alerts_path.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out_file = alerts_path / f"ALERT_{jf.stem}_{stamp}.md"
            header = (
                f"# Autonomer IT-Watchdog Alert\n\n"
                f"- **Auslöser:** {reason}\n"
                f"- **Quelldatei:** `{jf.name}`\n"
                f"- **Provider / Modell:** `{provider}` (`{used_model}`)\n"
                f"- **Zeitpunkt:** {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n"
                f"- **Freigabe-Hinweis:** Änderungen am System erst nach Admin-Prüfung (Human-in-the-Loop).\n\n---\n\n"
            )
            out_file.write_text(header + analysis, encoding="utf-8")
            print(f"        -> Alert-Bericht erstellt: {out_file}")
            processed.add(file_key)
            alerts_created += 1

    save_state(state_path, processed)
    print("-" * 60)
    print(f"Zusammenfassung: {checked} neue Datei(en) geprüft | {alerts_created} Alert(s) erstellt.")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="ai-log-watchdog",
        description="Autonomer Watchdog für Diagnose- & NIS-2-JSON-Berichte.",
    )
    parser.add_argument(
        "--watch-dir",
        type=Path,
        action="append",
        required=True,
        help="Zu überwachender Ordner mit JSON-Berichten (mehrfach angebbar).",
    )
    parser.add_argument(
        "--provider",
        choices=["ollama", "gemini", "demo"],
        default="ollama",
        help="KI-Provider (Standard: ollama).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="",
        help="Optionaler Modellname (Standard: qwen2.5:7b).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    return run_watchdog_once(
        watch_dirs=args.watch_dir,
        provider=args.provider,
        model=args.model,
    )


if __name__ == "__main__":
    raise SystemExit(main())
