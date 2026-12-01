"""LLM-Client mit Unterstützung für Ollama (lokal), Gemini (Cloud) und Demo-Modus.

Nutzt ausschließlich die Python-Standardbibliothek (urllib.request), damit keine
externen Pakete installiert werden müssen.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


class LLMClientError(RuntimeError):
    """Wird geworfen, wenn eine Anfrage an das KI-Modell fehlschlägt."""


def query_ollama(
    system_prompt: str,
    user_prompt: str,
    model: str = "qwen2.5:7b",
    base_url: str = "http://localhost:11434",
    temperature: float = 0.2,
    timeout: int = 300,
) -> str:
    """Sendet eine Anfrage an ein lokal laufendes Ollama-Modell (100 % offline)."""
    url = f"{base_url.rstrip('/')}/api/chat"
    payload = {
        "model": model,
        "stream": False,
        "options": {"temperature": temperature},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    req = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["message"]["content"]
    except TimeoutError as exc:
        raise LLMClientError(
            f"Zeitüberschreitung nach {timeout}s bei Modell '{model}'. "
            "Tipp: Auf reiner CPU ggf. ein kompakteres Modell wie '--model qwen2.5:3b' nutzen."
        ) from exc
    except urllib.error.URLError as exc:
        raise LLMClientError(
            f"Ollama unter {base_url} nicht erreichbar. Läuft 'ollama serve' und ist "
            f"das Modell '{model}' geladen? (Details: {exc.reason})"
        ) from exc
    except (KeyError, json.JSONDecodeError) as exc:
        raise LLMClientError(f"Unerwartete Antwort von Ollama: {exc}") from exc


def query_gemini(
    system_prompt: str,
    user_prompt: str,
    model: str = "gemini-2.5-flash",
    temperature: float = 0.2,
    timeout: int = 60,
) -> str:
    """Sendet eine Anfrage an die Google Gemini API (benötigt GEMINI_API_KEY)."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise LLMClientError(
            "Umgebungsvariable 'GEMINI_API_KEY' ist nicht gesetzt. "
            "Für komplett lokalen Betrieb ohne API-Key nutze '--provider ollama' oder '--provider demo'."
        )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": temperature},
    }

    req = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"]
    except urllib.error.HTTPError as exc:
        raise LLMClientError(f"Gemini API HTTP-Fehler {exc.code}: {exc.reason}") from exc
    except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError) as exc:
        raise LLMClientError(f"Fehler bei Gemini-Anfrage: {exc}") from exc


def query_demo(user_prompt: str) -> str:
    """Liefert eine realistische Beispiel-Analyse ohne laufendes LLM (zum Testen & Lernen)."""
    event_count = user_prompt.count("Event-ID")
    return f"""## 1. Kurzfassung & Schweregrad
- **Gesamtrisiko:** Mittel *(Demo-Modus – lokale Beispielanalyse ohne Live-LLM)*
- Im übergebenen Diagnoseauszug wurden relevante Windows-Ereignisse erkannt (inkl. DNS-Zeitüberschreitung und Dienst-Neustart). Ein sofortiger Totalausfall liegt nicht vor, jedoch deutet das Muster auf eine instabile Namensauflösung oder einen hängenden Systemdienst hin.

## 2. Analyse der einzelnen Fehler
- **Event-ID 1014 (DNS Client Events)**
  - **Wahrscheinliche Ursache:** Der Client konnte einen Hostnamen nicht rechtzeitig über den konfigurierten DNS-Server auflösen (z. B. VPN-Wechsel, falscher DNS-Eintrag oder kurzer Netzwerkabbruch).
  - **Konkrete Lösungsschritte:** Primären DNS-Server prüfen (`ipconfig /all`), DNS-Cache leeren (`Clear-DnsClientCache`) und Test-Auflösung gegen internen DNS-Server durchführen.
- **Event-ID 7031 (Service Control Manager)**
  - **Wahrscheinliche Ursache:** Ein Windows-Dienst wurde unerwartet beendet (häufig nach fehlgeschlagenem Update oder defekter Treiber-/App-Komponente).
  - **Konkrete Lösungsschritte:** Betroffenen Dienst im Event-Log prüfen, Wiederherstellungsoptionen kontrollieren und Systemdateien auf Integrität prüfen.

## 3. Empfohlene PowerShell-Prüfbefehle
```powershell
# 1. Aktuelle DNS-Konfiguration & Namensauflösung prüfen
Get-DnsClientServerAddress -AddressFamily IPv4
Resolve-DnsName microsoft.com

# 2. Kürzlich beendete oder fehlerhafte Dienste anzeigen
Get-WinEvent -FilterHashtable @{{ LogName = 'System'; Id = 7031, 1014 }} -MaxEvents 10 |
    Format-Table TimeCreated, Id, ProviderName, Message -Wrap
```

*(Hinweis: Erkannte Einträge im Prompt-Kontext: {event_count}. Starte mit `--provider ollama`, um eine echte lokale KI-Analyse durchzuführen.)*
"""
