"""CLI Entry-Point für ai-log-analyzer.

Liest entweder JSON-Diagnoseberichte aus 'ps-client-diagnostics' oder beliebige
Text-Logs ein, anonymisiert sensible Daten über den Privacy-Filter und startet
die KI-gestützte Fehleranalyse.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from llm_client import LLMClientError, query_demo, query_gemini, query_ollama
from prompts import SYSTEM_PROMPT, build_user_prompt
from sanitizer import sanitize_text


def load_log_content(input_path: Path) -> str:
    """Liest JSON-Reports (kompatibel mit ps-client-diagnostics) oder Text-Logs ein."""
    raw_text = input_path.read_text(encoding="utf-8-sig")

    if input_path.suffix.lower() != ".json":
        return raw_text

    data = json.loads(raw_text)
    lines: list[str] = []

    # Kompatibel mit dem JSON-Schema aus ps-client-diagnostics
    if isinstance(data, dict) and "Events" in data:
        sys_info = data.get("System", {})
        lines.append(
            f"System: {sys_info.get('OsCaption', 'Windows')} | "
            f"RAM belegt: {sys_info.get('UsedRamPercent', '?')}% | "
            f"Gesamtstatus: {data.get('OverallStatus', 'UNBEKANNT')}"
        )
        events = data.get("Events", {}).get("Events", [])
        if not events:
            lines.append("Keine kritischen Event-Log-Einträge vorhanden.")
        for ev in events:
            lines.append(
                f"[{ev.get('TimeCreated', '-')}] [{ev.get('LogName', '-')}] "
                f"[{ev.get('Level', '-')}] Event-ID {ev.get('EventId', '-')} "
                f"({ev.get('Provider', '-')}): {ev.get('Message', '-')}"
            )
        return "\n".join(lines)

    # Generisches JSON lesbar formatieren
    return json.dumps(data, indent=2, ensure_ascii=False)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="ai-log-analyzer",
        description="Datenschutzkonforme KI-Analyse für Windows-Event-Logs & ps-client-diagnostics.",
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Pfad zur Log-Datei (.json aus ps-client-diagnostics oder .txt/.log).",
    )
    parser.add_argument(
        "--provider",
        choices=["ollama", "gemini", "demo"],
        default="ollama",
        help="KI-Provider: 'ollama' (lokal & offline), 'gemini' (Cloud) oder 'demo'.",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="",
        help="Optionaler Modellname (Standard: 'qwen2.5:7b' für Ollama, 'gemini-2.5-flash' für Gemini).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optionaler Pfad für den Markdown-Analysebericht (Standard: ./reports/).",
    )
    parser.add_argument(
        "--no-sanitize",
        action="store_true",
        help="Deaktiviert den automatischen Privacy-Filter (nicht empfohlen für Cloud-Provider).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not args.input.exists():
        print(f"[FEHLER] Eingabedatei nicht gefunden: {args.input}", file=sys.stderr)
        return 1

    print("=" * 60)
    print("  ai-log-analyzer – Datenschutzkonforme KI-Log-Analyse")
    print("=" * 60)

    raw_content = load_log_content(args.input)

    if args.no_sanitize:
        prepared_content = raw_content
        print("[WARNUNG] Privacy-Filter deaktiviert (--no-sanitize).")
    else:
        prepared_content, stats = sanitize_text(raw_content)
        print(
            f"[1/3] Privacy-Filter aktiv: {stats['ipv4']} IP(s), "
            f"{stats['email']} E-Mail(s), {stats['user_path']} Benutzerpfad(e) maskiert."
        )

    user_prompt = build_user_prompt(prepared_content)

    print(f"[2/3] Starte Analyse über Provider '{args.provider}'...")
    try:
        if args.provider == "ollama":
            model = args.model or "qwen2.5:7b"
            analysis = query_ollama(SYSTEM_PROMPT, user_prompt, model=model)
        elif args.provider == "gemini":
            model = args.model or "gemini-2.5-flash"
            analysis = query_gemini(SYSTEM_PROMPT, user_prompt, model=model)
        else:
            model = "demo-offline"
            analysis = query_demo(user_prompt)
    except LLMClientError as exc:
        print(f"[FEHLER] {exc}", file=sys.stderr)
        return 1

    # Bericht speichern
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if args.output:
        report_path = args.output
    else:
        reports_dir = Path(__file__).resolve().parent.parent / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        report_path = reports_dir / f"AI_Analysis_{stamp}.md"

    report_path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        f"# KI-Diagnosebericht\n\n"
        f"- **Quelle:** `{args.input.name}`\n"
        f"- **Provider / Modell:** `{args.provider}` (`{model}`)\n"
        f"- **Zeitpunkt:** {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n\n---\n\n"
    )
    report_path.write_text(header + analysis, encoding="utf-8")

    print(f"[3/3] Bericht gespeichert unter: {report_path}\n")
    print(analysis)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
