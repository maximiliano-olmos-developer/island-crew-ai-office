<div align="center">

<img src="docs/assets/header-celeste.png" alt="Island Crew IA CALL CENTER SOFTWARE AND HARDWARE" width="100%">

**Dein virtuelles KI-Büro und deine Telefonanlage mit Sprach-Rezeption — auf deinem eigenen Computer.**

[![English](https://img.shields.io/badge/🇬🇧-English-555555?style=for-the-badge)](README.md) [![Español](https://img.shields.io/badge/🇪🇸-Español-555555?style=for-the-badge)](README.es.md) [![Deutsch](https://img.shields.io/badge/🇩🇪-Deutsch-1f6feb?style=for-the-badge)](README.de.md)

<img src="docs/assets/banner-en.jpg" alt="Island Crew Centralita" width="900">

<sub>Konzeptbild: Bildschirme und Zahlen sind nur zur Illustration.</sub>

[Was ist das](#a-what) · [So funktioniert es](#a-how) · [Hardware](#a-hw) · [Screenshots](#a-shots) · [Downloads](#a-dl) · [Telefonanlage](#a-pbx) · [Status](#a-status)

[![Mac](https://img.shields.io/badge/⬇-Mac_Apple_Silicon-000000?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/tag/v1.3.0) [![Windows](https://img.shields.io/badge/⬇-Windows_10%2F11-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/tag/v1.3.0)

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white) ![Asterisk](https://img.shields.io/badge/Asterisk-PBX-F68F1E) ![Ollama](https://img.shields.io/badge/Ollama-local%20AI-000000) ![Voice](https://img.shields.io/badge/voice-ES%20%7C%20EN%20%7C%20DE-success) ![Version](https://img.shields.io/badge/version-1.3.0-blue)

</div>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-what"></a>

## ✨ Was ist das?

**Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** macht aus deinem Computer ein **virtuelles Büro mit künstlicher Intelligenz** und eine **Telefonanlage mit Sprach-Rezeption**. Eine KI-Chefin und ein Orchestrator nehmen deine Anweisungen entgegen und verteilen sie auf **16 Abteilungen und 53 Agenten**; die Agenten arbeiten, bitten sich gegenseitig um Hilfe, ihre Ergebnisse werden geprüft und alles wird protokolliert. Zusätzlich nimmt **Maya** (Durchwahl 100) Anrufe an, versteht das Anliegen und leitet an die passende Fachkraft weiter.

- 🏢 **Komplettes Büro**: CEO, Orchestrator, Aufgaben, Projekte, Gedächtnis und Wissen.
- 📞 **Echte Telefonanlage** (Asterisk) mit Softphone und Sprachagenten mit Weiterleitung.
- 🔒 **Lokal und privat**: Die Daten bleiben auf deinem Gerät; Notfall-Stopp und Prüfprotokoll.
- 🗣️ **Sprache auf Spanisch, Englisch und Deutsch** mit Streaming-Antworten.
- 💶 **Kostenlose Software**: Die Cloud nutzt kostenlose Tarife mit Limits.

<div align="center">

<img src="docs/assets/equipo.jpg" alt="Island Crew agents" width="900">

</div>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-how"></a>

## 🧭 So funktioniert es

| 1️⃣ Jemand ruft an | 2️⃣ Maya hört zu und versteht | 3️⃣ Der passende Agent löst es |
|---|---|---|
| Eine Person ruft an (heute über das interne Softphone). | Maya transkribiert, denkt nach und antwortet mit natürlicher Stimme in der Sprache des Anrufers. | Bei Bedarf leitet sie mit Zusammenfassung an einen Fachagenten weiter; Ungelöstes wird zur Aufgabe. |

```mermaid
sequenceDiagram
  participant C as Anrufer
  participant A as Asterisk
  participant M as Maya
  participant D as Abteilungsagent
  C->>A: Ruft Durchwahl 100 an
  A->>M: Echtzeit-Audio (AudioSocket)
  M->>M: Sprache → Text → KI → Sprache
  M-->>C: Antwortet mit natürlicher Stimme
  M->>D: Leitet mit Zusammenfassung weiter
  D-->>C: Setzt das Gespräch fort
```

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-hw"></a>

## 🔌 Demnächst: die Hardware

![status](https://img.shields.io/badge/DEMNÄCHST-F5B84A?style=for-the-badge)

Wir entwerfen eine **Island Crew AI Call Center Box**: ein dediziertes, immer eingeschaltetes Gerät, das die Telefonanlage und Maya betreibt, ohne von deinem Computer abzuhängen, mit **SIM- und SIP**-Anschluss für Anrufe von externen Telefonen. Sie befindet sich in der **Entwurfsphase**: Das Bild ist ein Konzept, es gibt noch keine Geräte und keinen Preis.

<div align="center">

<img src="docs/assets/hardware.jpg" alt="Island Crew hardware" width="800">

<sub>Hardware-Konzept von Island Crew (noch kein verfügbares Produkt).</sub>

</div>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

## 📊 Funktionen und Status

| Funktion | Status |
|---|---|
| Anrufannahme (intern) | ✅ |
| KI-Agentin Maya (ES / EN) | ✅ |
| Deutsch im echten Anruf | 🟡 nur mit synthetischen Stimmen getestet |
| Berichte und Nachverfolgung (Anrufprotokoll, Tagesberichte) | 🟡 |
| DSGVO-Konformität (Aufzeichnungshinweise, Aufbewahrung) | 🟡 rechtliche Prüfung offen |
| E-Mails mit der Gesprächszusammenfassung | 🟡 bereit; Versand erfordert dein SMTP-Postfach |
| Terminplanung (.ics-Einladungen) | 🟡 wird nach dem Anruf gebucht |
| Anrufe von externen Telefonen (SIM / SIP) | 🔜 |
| Cloud-Synchronisierung | 🔜 |
| Island-Crew-Hardware | 🔜 Konzept |

<sub>✅ verfügbar · 🟡 teilweise · 🔜 in Entwicklung / geplant</sub>

```mermaid
flowchart LR
  n0["<b>✅ Jetzt</b><br/>Büro · 53 Agenten · interne Telefonanlage · Maya ES/EN · Installer für Mac und Windows"]
  n1["<b>🔜 Als Nächstes</b><br/>Termine live im Gespräch · SIP-Nummer für externe Anrufe"]
  n2["<b>🔜 Hardware</b><br/>Island-Crew-Box mit SIM/SIP"]
  n3["<b>🔜 Später</b><br/>DSGVO-Prüfung · Cloud-Sync · Business-Edition"]
  n0 --> n1 --> n2 --> n3
  style n0 fill:#14532d,color:#fff,stroke:#22c55e
  style n1 fill:#1e3a8a,color:#fff
  style n2 fill:#1e3a8a,color:#fff
  style n3 fill:#374151,color:#fff
```

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-shots"></a>

## 📸 Screenshots

<table>
<tr>
<td width="50%"><img src="docs/assets/ui-crew-command.jpg" alt="Crew Command: das Kontrollzentrum"><br><sub><b>Crew Command: das Kontrollzentrum</b></sub></td>
<td width="50%"><img src="docs/assets/ui-conocimiento.jpg" alt="Wissen: Dokumente, die die Agenten zitieren"><br><sub><b>Wissen: Dokumente, die die Agenten zitieren</b></sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/assets/ui-ceo.jpg" alt="CEO: Chat, der Projekte anlegt und verteilt"><br><sub><b>CEO: Chat, der Projekte anlegt und verteilt</b></sub></td>
<td width="50%"><img src="docs/assets/ui-monitor.jpg" alt="Systemmonitor: CPU, RAM, Modelle und Dienste"><br><sub><b>Systemmonitor: CPU, RAM, Modelle und Dienste</b></sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/assets/ui-seguridad.jpg" alt="Sicherheit: Notfall-Stopp und Berechtigungen"><br><sub><b>Sicherheit: Notfall-Stopp und Berechtigungen</b></sub></td>
<td width="50%"><img src="docs/assets/ui-oficina-virtual.jpg" alt="Virtuelles Büro: Abteilungen und Agenten"><br><sub><b>Virtuelles Büro: Abteilungen und Agenten</b></sub></td>
</tr>
</table>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-dl"></a>

## ⬇️ Downloads

![Island Crew Centralita](docs/assets/promo-centralita.jpg)

Version **1.3.0**. Das Repository ist privat: Zum Herunterladen brauchst du Zugriff.

| | |
|---|---|
| 🍎 **Mac (Apple Silicon)** | [Island-Crew-IA-Call-Center-1.3.0.dmg](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg) |
| 🪟 **Windows 10/11** | [Island-Crew-IA-Call-Center-Setup-1.3.0.exe](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe) |
| 🔐 SHA-256 | [SHA256.txt](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/download/v1.3.0/SHA256.txt) |

[➡️ Releases / v1.3.0](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/tag/v1.3.0)

> ⚠️ **Windows wurde auf keinem echten PC getestet** und enthält keine Telefonanlage. Die Installer sind nicht signiert: macOS und Windows können vor einem „nicht verifizierten Entwickler“ warnen.

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

## 🎨 Oberflächendesign

| | |
|---|---|
| ![Telefonanlage: Gespräch mit der Ziege, Bürostatus und Schnellaktionen](docs/assets/diseno-centralita-1.jpg) | ![Ansicht eines laufenden Gesprächs](docs/assets/diseno-centralita-2.jpg) |
| Telefonanlage: Gespräch mit der Ziege, Bürostatus und Schnellaktionen | Ansicht eines laufenden Gesprächs |

<a id="a-pbx"></a>

## 🏗️ So ist die Telefonanlage aufgebaut

Asterisk **läuft unter macOS nicht nativ und zuverlässig**, deshalb lebt es in einer **schlanken Linux-VM (Colima, 2 CPU · 2 GB)** auf demselben Mac. Das Büro (FastAPI) läuft auf dem Mac, und Asterisk spricht per HTTP (Registrierung und Routing) und per **AudioSocket** (Echtzeit-Audio) mit ihm.

```mermaid
flowchart LR
  SP["Softphone (Mac)<br/>ext 1001"] -- "SIP / RTP (UDP)" --> AST
  subgraph VM["Linux-VM"]
    AST["Asterisk 20<br/>PJSIP · queues · voicemail"]
  end
  AST -- "HTTP: Registrierung und Routing" --> API
  AST -- "AudioSocket TCP 9092<br/>8-kHz-Audio" --> AS
  subgraph Mac["Mac"]
    API["Büro (FastAPI)"] --- AS["AudioSocket-Server<br/>VAD → STT → LLM → TTS"]
  end
```

- **Asterisk 20** mit PJSIP, Warteschlangen, Mailbox und optionaler Aufzeichnung.
- **vzNAT-Netz**: Das Softphone des Macs spricht direkt mit der VM, ohne UDP-Portweiterleitung.
- **AudioSocket** statt einer zusätzlichen Sprach-Engine: Gehirn und Weiterleitungen liegen bereits im Büro.
- **Jede Abteilung** hat eine Personen-Warteschlange; nimmt niemand innerhalb von 25 s ab, übernimmt ihr **KI-Sprachagent**.

**Rufnummernplan**

| Durchwahl | Ziel |
|---|---|
| 100 | Empfang (Maya) |
| 101 | Geschäftsleitung |
| 200–950 | Abteilungen |
| 0 | Eine Person (Softphone des Inhabers) |
| 1001–1099 | Softphones |
| *97 | Mailbox |

**Was ein Agent im Gespräch tun kann**

- An einen anderen KI-Agenten mit Zusammenfassung weiterleiten.
- Eine andere Fachkraft konsultieren, ohne weiterzuleiten (max. 3 pro Anruf).
- An eine echte Person übergeben, wenn ihr Softphone online ist und sie Dienst hat.
- Aus den Aussagen des Kunden ein Briefing erstellen; Unbekanntes bleibt „offen“.
- Nicht Erledigtes nach dem Auflegen in eine Folgeaufgabe umwandeln.
- Ist die Abteilung nicht erreichbar: Nachricht aufnehmen und Rückruf erbitten.

`scripts/test_telephony.sh` führt echte Tests (A–I) aus: SIP-Registrierung, interner Anruf, KI-Empfang, Weiterleitung, nicht erreichbare Abteilung, parallele Anrufe, KI-Ausfall, Anrufprotokoll und Neustart. Nichts wird als PASS gewertet, nur weil eine Konfigurationsdatei existiert.

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

## 🧑‍💼  Die 53 Agenten pro Abteilung

```mermaid
pie showData title 53 Agenten pro Abteilung
  "Empfang" : 1
  "Geschäftsleitung" : 2
  "Vertrieb" : 5
  "Kundenservice" : 5
  "Marketing" : 7
  "Soziale Medien" : 1
  "Werbung" : 1
  "Design & Marke" : 1
  "Video" : 1
  "Entwicklung" : 7
  "Web & Digitales" : 1
  "Forschung" : 5
  "Verwaltung" : 4
  "Personal" : 4
  "Finanzen" : 4
  "Betrieb" : 4
```

<details>
<summary><b>📋  Die 53 Agenten pro Abteilung</b></summary>

| Durchwahl | Abteilung | Agenten |
|---|---|---|
| 100 | 📞 Empfang | 1 |
| 101 | 🏛️ Geschäftsleitung | 2 |
| 200 | 📈 Vertrieb | 5 |
| 300 | 🛟 Kundenservice | 5 |
| 400 | 📣 Marketing | 7 |
| 410 | 📱 Soziale Medien | 1 |
| 420 | 🎯 Werbung | 1 |
| 430 | 🎨 Design & Marke | 1 |
| 440 | 🎬 Video | 1 |
| 500 | 💻 Entwicklung | 7 |
| 510 | 🌐 Web & Digitales | 1 |
| 600 | 🔬 Forschung | 5 |
| 700 | 📋 Verwaltung | 4 |
| 800 | 👥 Personal | 4 |
| 900 | 💰 Finanzen | 4 |
| 950 | ⚙️ Betrieb | 4 |

Insgesamt 53 Agenten. Maya (Durchwahl 100) leitet mit Kontext weiter.

</details>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<details>
<summary><b>📞 Maya: die Sprach-Rezeptionistin</b></summary>

```
Telefon → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (Streaming) → TTS → Anrufer
```

<img src="docs/assets/mascota.png" align="right" width="200" alt="Maya">

- **STT**: Whisper (Groq-Cloud, lokaler Fallback MLX / faster-whisper), automatische ES/EN/DE-Erkennung.
- **Gehirn**: Cloud-Modelle mit Rotation und lokalem Ollama-Fallback.
- **Stimme**: Kokoro / Systemstimmen; der erste Satz wird gestreamt.
- **Robustheit**: Brummfilter, Erkennung des Sprechendes, vorgewärmter Modell-Cache.
- Maya kennt die Website (islandcrew.es) und erklärt, wie man den Lebenslauf hochlädt.

</details>

<details>
<summary><b>🚀 Installation aus dem Quellcode</b></summary>

Öffne das **Terminal** und füge ein:

```bash
cd ~/callcenter/ISLAND_CREW_AI_OFFICE && bash scripts/install.sh
```

- Sprache (optional): `bash scripts/install_voice.sh`
- Telefonanlage: `bash scripts/install_telephony.sh` — siehe `docs/TELEFONIA.md`

</details>

<details>
<summary><b>🖥️ Tägliche Nutzung</b></summary>

Doppelklick auf das Symbol **Island Crew IA CALL CENTER SOFTWARE AND HARDWARE**. Beim Schließen des Fensters wird das Büro geordnet beendet.

| Aktion | Befehl |
|---|---|
| Starten (mit Fenster) | `scripts/start.sh` |
| 24/7-Dienst | `scripts/start.sh --sin-ventana` |
| Beenden | `scripts/stop.sh` |
| Status / Gesundheit | `scripts/status.sh` |
| Sicherung | `scripts/backup.sh` |
| Automatische Tests | `scripts/test.sh` |
| Echte Telefonanlagen-Tests | `scripts/test_telephony.sh` |

Lokale Adresse: `http://127.0.0.1:8765` (nur von diesem Gerät erreichbar).

</details>

<details>
<summary><b>📦 Was drin ist</b></summary>

- **Zentrale**: realer Status von Aufgaben, Agenten, Anrufen und Gesundheit.
- **CEO / Orchestrator**: Ziele pro Abteilung mit Abhängigkeiten und Abschlussbericht.
- **Agenten & Abteilungen**: editierbare Belegschaft, Werkzeuge und Berechtigungen.
- **Aufgaben & Projekte**: Board, Meilensteine, Freigaben und Gedächtnis.
- **Interner Chat** mit dem Unternehmen, der CEO, einer Abteilung oder einem Agenten.
- **Wissen**: PDF/DOCX/TXT/MD mit Suche und Quellenangaben.
- **Gedächtnis** pro Unternehmen, Agent, Kunde und Projekt.
- **Automatisierungen** und Tages-/Wochenberichte.
- **Sicherheit**: Notfall-Stopp, Limits, Berechtigungen und Prüfprotokoll.

</details>

<a id="a-status"></a>

<details>
<summary><b>🧭 Ehrliche Einschränkungen</b></summary>

- Anrufe von externen Telefonen erfordern einen kostenpflichtigen SIP-Anbieter und eine Nummer (siehe `docs/TELEFONIA.md`); nicht eingerichtet.
- Deutsch wurde nur mit synthetischen Stimmen getestet.
- Maya sendet noch keine E-Mails und plant keine Termine.
- Der Windows-Installer ist auf keinem echten PC getestet; unter Windows gibt es keine Telefonanlage.
- Vor kommerzieller Verbreitung steht eine rechtliche Prüfung einer Sprachkomponente (espeak-ng, GPL-3.0) aus.

</details>

<details>
<summary><b>💶 Kosten</b></summary>

Software 0 €; nur Strom. Die Cloud (Groq) nutzt ihren kostenlosen Tarif mit Limits. Eine öffentliche Rufnummer verursacht Anbieterkosten.

</details>

<details>
<summary><b>📚 Dokumentation</b></summary>

`docs/ARQUITECTURA.md` · `docs/GUIA.md` · `docs/TELEFONIA.md` · `ESTADO.md`

</details>

<div align="center">

<img src="docs/assets/mascota.png" width="150" alt="Island Crew">

<sub>Deine Insel. Dein Büro. Deine Crew.</sub>

</div>
