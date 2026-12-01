# ai-log-analyzer

![CI](https://github.com/behrend1998/ai-log-analyzer/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Ollama](https://img.shields.io/badge/Local%20LLM-Ollama%20%7C%20Gemini-10b981)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-Python%20StdLib-0ea5e9)
![License](https://img.shields.io/badge/License-MIT-22c55e)

Ein datenschutzkonformes **Python-CLI-Tool für die KI-gestützte Analyse von Windows-Event-Logs** – direkt kompatibel mit den JSON-Diagnoseberichten aus [ps-client-diagnostics](https://github.com/behrend1998/ps-client-diagnostics).

---

## Warum dieses Projekt?

Im IT-Support kosten kryptische Windows-Event-IDs und Fehlermeldungen wertvolle Zeit. Gleichzeitig dürfen interne System-Logs aus Datenschutzgründen (DSGVO) nicht ungefiltert in öffentliche Cloud-KIs kopiert werden.

**`ai-log-analyzer`** löst genau das:
1. **Automatischer Privacy-Filter (`src/sanitizer.py`):** Maskiert IPv4-Adressen, E-Mail-Adressen und Windows-Benutzerpfade (`C:\Users\...`), bevor Daten verarbeitet werden.
2. **Lokale KI per Ollama (Standard):** Läuft **100 % offline** auf dem eigenen Rechner – keine Daten verlassen das lokale Netz.
3. **Strukturierter Support-Output:** Liefert Risikobewertung, Ursache, konkrete Lösungsschritte und sichere PowerShell-Prüfbefehle als Markdown-Bericht.
4. **Zero-Dependency-Design:** Nutzt ausschließlich die Python-Standardbibliothek (`urllib`, `json`, `argparse`, `re`, `unittest`).

---

## Architektur & Datenfluss

```mermaid
flowchart LR
    A["Log-Datei / JSON<br/>(z. B. ps-client-diagnostics)"] --> B["sanitizer.py<br/>(IPs, E-Mails, Userpfade maskieren)"]
    B --> C["prompts.py<br/>(System- & User-Prompt)"]
    C --> D{"LLM-Provider"}
    D -->|Standard| E["Ollama (Lokal / Offline)"]
    D -->|Optional| F["Google Gemini API"]
    D -->|Test| G["Demo-Modus"]
    E & F & G --> H["Markdown-Diagnosebericht<br/>(./reports/)"]
```

---

## Projektstruktur

```text
ai-log-analyzer/
├── docs/
│   └── LERNLEITFADEN.md          # Verständliche Erklärung (Prompts, REST-API, Ollama, Temperature)
├── examples/
│   └── sample_diagnostics.json   # Beispiel-Input im Format von ps-client-diagnostics
├── src/
│   ├── main.py                   # CLI Entry-Point
│   ├── sanitizer.py              # DSGVO-/Privacy-Filter mit Regex
│   ├── prompts.py                # Strukturierte IT-Support-Prompts
│   └── llm_client.py             # REST-Client für Ollama, Gemini & Demo-Modus
├── tests/
│   └── test_sanitizer.py         # Unit-Tests (unittest)
├── .gitignore
├── LICENSE
└── README.md
```

---

## Schnellstart

```powershell
# 1. Sofort ohne API-Key oder Ollama testen (Demo-Modus)
python .\src\main.py --input .\examples\sample_diagnostics.json --provider demo

# 2. Unit-Tests für den Privacy-Filter ausführen
python -m unittest discover -s tests -v

# 3. Mit lokalem Ollama-Modell (100 % offline & DSGVO-konform)
# Voraussetzung: winget install Ollama.Ollama && ollama pull qwen2.5:7b
python .\src\main.py --input .\examples\sample_diagnostics.json --provider ollama

# 4. Optional mit Google Gemini API (API-Key über Umgebungsvariable)
$env:GEMINI_API_KEY = "DEIN_API_KEY"
python .\src\main.py --input .\examples\sample_diagnostics.json --provider gemini
```

---

## Zusammenspiel mit `ps-client-diagnostics` & Autonomer Watchdog

```powershell
# Schritt 1: Client-Diagnose mit JSON-Export erstellen
..\ps-client-diagnostics\src\Invoke-ClientDiagnostics.ps1 -Anonymize -ExportJson

# Schritt 2: Generierten JSON-Report mit lokaler KI auswerten lassen
python .\src\main.py --input ..\ps-client-diagnostics\reports\Diagnostics_*.json --provider ollama

# Autonomer Watchdog (Exception-Based: analysiert neue Reports nur bei WARN/CRIT/FAIL)
python .\src\watchdog.py --watch-dir ..\ps-client-diagnostics\reports --watch-dir ..\ps-nis2-endpoint-audit\reports --provider ollama

# Optional: Watchdog als tägliche Windows-Aufgabe registrieren (mit -WhatIf prüfbar)
.\scripts\Register-WatchdogTask.ps1 -DailyTime "08:00" -WhatIf
```

---

## Autor

**Jan Behrend** – Angehender Fachinformatiker für Systemintegration (FISI)  
Fokus: Windows-Administration, Microsoft Intune / Entra ID, PowerShell & praxisnahe lokale KI-Automatisierung.
