# Lernleitfaden: Wie funktioniert dieses KI-Projekt unter der Haube?

Dieser kurze Leitfaden erklärt die wichtigsten KI- und Python-Konzepte aus `ai-log-analyzer` in einfachen Worten.

---

## 1. Warum ein Privacy-Filter (`src/sanitizer.py`)?
In der Praxis enthalten Windows-Logs oft sensible Informationen: interne IP-Adressen, E-Mail-Adressen oder Windows-Benutzernamen (`C:\Users\...`).  
Bevor Daten an ein KI-Modell übergeben werden, ersetzt `sanitize_text()` diese Muster per **Regulären Ausdrücken (Regex)** durch Platzhalter (`[IP_MASKIERT]`, `[EMAIL_MASKIERT]`, `[USER_MASKIERT]`).  
→ **Wichtiges Sicherheitsprinzip:** *Privacy by Design*.

## 2. Was ist ein System-Prompt (`src/prompts.py`)?
Ein modernes Sprachmodell (LLM) bekommt meist zwei Rollen:
- **`system` (System-Prompt):** Legt die Rolle, den Ton und das Ausgabeformat fest (*„Du bist ein Senior Windows Admin, antworte immer in diesen 3 Abschnitten...“*).
- **`user` (User-Prompt):** Enthält die eigentliche Aufgabe bzw. die konkreten Log-Daten.

Durch einen klaren System-Prompt liefert das Modell zuverlässig immer dieselbe saubere Struktur statt unübersichtlichem Fließtext.

## 3. Was bedeutet `temperature = 0.2`?
Die **Temperature** steuert, wie kreativ oder deterministisch ein Sprachmodell antwortet:
- `0.0 – 0.3`: Sehr sachlich, präzise, wiederholbar → **ideal für IT-Analyse & Code**.
- `0.7 – 1.0`: Kreativer, abwechslungsreicher → eher für Texte oder Brainstorming.

## 4. Lokale KI mit Ollama (`src/llm_client.py`)
Technisch sendet dein Python-Skript einen **HTTP-POST-Request mit JSON** an die lokale REST-API von Ollama (`http://localhost:11434/api/chat`) und liest die JSON-Antwort aus.
- **100 % offline:** Das Modell läuft direkt auf deiner eigenen Hardware. Keine Daten verlassen deinen PC – perfekt für DSGVO- und NIS-2-sensible Firmenumgebungen.
- **Kein API-Key nötig:** Anders als bei externen Cloud-APIs fallen weder laufende Token-Kosten noch Drittland-Datentransfers an.

---

## 5. Ollama in 2 Minuten auf Windows installieren & testen
```powershell
# 1. Ollama installieren
winget install Ollama.Ollama

# 2. Ein starkes Modell für Deutsch & PowerShell laden (ca. 4,7 GB)
ollama pull qwen2.5:7b

# 3. Dein KI-Tool gegen das lokale Modell starten
python .\src\main.py --input .\examples\sample_diagnostics.json --provider ollama
```
