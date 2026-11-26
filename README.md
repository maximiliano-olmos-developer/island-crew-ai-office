<div align="center">

<img src="docs/assets/header-celeste.png" alt="Island Crew IA CALL CENTER SOFTWARE AND HARDWARE" width="100%">

**Your AI virtual office and phone switchboard with a voice receptionist — on your own computer.**

[![English](https://img.shields.io/badge/🇬🇧-English-1f6feb?style=for-the-badge)](README.md) [![Español](https://img.shields.io/badge/🇪🇸-Español-555555?style=for-the-badge)](README.es.md) [![Deutsch](https://img.shields.io/badge/🇩🇪-Deutsch-555555?style=for-the-badge)](README.de.md)

<img src="docs/assets/banner-en.jpg" alt="Island Crew Centralita" width="900">

<sub>Conceptual promotional image: screens and figures are illustrative.</sub>

[What is it](#a-what) · [How it works](#a-how) · [Hardware](#a-hw) · [Screenshots](#a-shots) · [Downloads](#a-dl) · [Switchboard](#a-pbx) · [Status](#a-status)

[![Mac](https://img.shields.io/badge/⬇-Mac_Apple_silicon-000000?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/tag/v1.3.0) [![Windows](https://img.shields.io/badge/⬇-Windows_10%2F11-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/tag/v1.3.0)

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white) ![Asterisk](https://img.shields.io/badge/Asterisk-PBX-F68F1E) ![Ollama](https://img.shields.io/badge/Ollama-local%20AI-000000) ![Voice](https://img.shields.io/badge/voice-ES%20%7C%20EN%20%7C%20DE-success) ![Version](https://img.shields.io/badge/version-1.3.0-blue)

</div>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-what"></a>

## ✨ What is it?

**Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** turns your computer into an **AI-powered virtual office** and a **phone switchboard with a voice receptionist**. An AI CEO and an orchestrator take your instructions and split them across **16 departments and 53 agents**; the agents work, ask each other for help, their deliverables are verified and everything is logged. On top of that, **Maya** (extension 100) answers calls, understands what the caller needs and passes them to the right specialist.

- 🏢 **Full office**: CEO, orchestrator, tasks, projects, memory and knowledge.
- 📞 **Real PBX** (Asterisk) with softphone and voice agents with transfers.
- 🔒 **Local and private**: data lives on your machine; emergency stop and audit log.
- 🗣️ **Voice in Spanish, English and German** with streaming replies.
- 💶 **Free software**: the cloud uses free tiers with limits.

<div align="center">

<img src="docs/assets/equipo.jpg" alt="Island Crew agents" width="900">

</div>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-how"></a>

## 🧭 How it works

| 1️⃣ Someone calls | 2️⃣ Maya listens and understands | 3️⃣ The right agent solves it |
|---|---|---|
| A person calls (today, via the internal softphone). | Maya transcribes, reasons and answers in a natural voice, in the caller's language. | If needed she transfers to a specialist agent with a summary; anything unresolved becomes a task. |

```mermaid
sequenceDiagram
  participant C as Caller
  participant A as Asterisk
  participant M as Maya
  participant D as Department agent
  C->>A: Calls ext. 100
  A->>M: Real-time audio (AudioSocket)
  M->>M: Voice → text → AI → voice
  M-->>C: Replies in a natural voice
  M->>D: Transfers with a summary
  D-->>C: Continues the call
```

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-hw"></a>

## 🔌 Coming soon: the hardware

![status](https://img.shields.io/badge/COMING_SOON-F5B84A?style=for-the-badge)

We are designing an **Island Crew AI Call Center box**: a dedicated, always-on device that runs the switchboard and Maya without depending on your computer, with **SIM and SIP** support to receive calls from external phones. It is in the **design phase**: the picture is a concept, there are no units or price yet.

<div align="center">

<img src="docs/assets/hardware.jpg" alt="Island Crew hardware" width="800">

<sub>Island Crew hardware concept (not an available product).</sub>

</div>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

## 📊 Features and status

| Feature | Status |
|---|---|
| Call reception (internal) | ✅ |
| AI agent Maya (ES / EN) | ✅ |
| German in a real call | 🟡 tested only with synthetic voices |
| Reports and traceability (call log, daily reports) | 🟡 |
| GDPR compliance (recording notices, retention) | 🟡 legal review pending |
| Emails with the call summary | 🟡 ready; sending needs your SMTP mailbox configured |
| Schedule and appointments (.ics invitations) | 🟡 booked after the call ends |
| Calls from external phones (SIM / SIP) | 🔜 |
| Cloud sync | 🔜 |
| Island Crew hardware | 🔜 concept |

<sub>✅ available · 🟡 partial · 🔜 in development / planned</sub>

```mermaid
flowchart LR
  n0["<b>✅ Now</b><br/>Office · 53 agents · internal PBX · Maya ES/EN · Mac and Windows installers"]
  n1["<b>🔜 Next</b><br/>Live appointments during the call · SIP number for external calls"]
  n2["<b>🔜 Hardware</b><br/>Island Crew box with SIM/SIP"]
  n3["<b>🔜 Later</b><br/>GDPR review · cloud sync · business edition"]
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
<td width="50%"><img src="docs/assets/ui-crew-command.jpg" alt="Crew Command: the control panel"><br><sub><b>Crew Command: the control panel</b></sub></td>
<td width="50%"><img src="docs/assets/ui-conocimiento.jpg" alt="Knowledge: documents agents cite"><br><sub><b>Knowledge: documents agents cite</b></sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/assets/ui-ceo.jpg" alt="CEO: chat that creates and assigns projects"><br><sub><b>CEO: chat that creates and assigns projects</b></sub></td>
<td width="50%"><img src="docs/assets/ui-monitor.jpg" alt="System monitor: CPU, RAM, models and services"><br><sub><b>System monitor: CPU, RAM, models and services</b></sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/assets/ui-seguridad.jpg" alt="Security: emergency stop and permissions"><br><sub><b>Security: emergency stop and permissions</b></sub></td>
<td width="50%"><img src="docs/assets/ui-oficina-virtual.jpg" alt="Virtual office: departments and agents"><br><sub><b>Virtual office: departments and agents</b></sub></td>
</tr>
</table>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-dl"></a>

## ⬇️ Downloads

![Island Crew Centralita](docs/assets/promo-centralita.jpg)

Version **1.3.0**. The repository is private: you need access to download.

| | |
|---|---|
| 🍎 **Mac (Apple silicon)** | [Island-Crew-IA-Call-Center-1.3.0.dmg](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg) |
| 🪟 **Windows 10/11** | [Island-Crew-IA-Call-Center-Setup-1.3.0.exe](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe) |
| 🔐 SHA-256 | [SHA256.txt](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/download/v1.3.0/SHA256.txt) |

[➡️ Releases / v1.3.0](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/tag/v1.3.0)

> ⚠️ **Windows is untested on a real PC** and does not include the PBX. Installers are unsigned: macOS and Windows may warn about an "unverified developer".

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

## 🎨 Interface design

| | |
|---|---|
| ![Switchboard: conversation with the goat, office status and quick actions](docs/assets/diseno-centralita-1.jpg) | ![Live conversation view](docs/assets/diseno-centralita-2.jpg) |
| Switchboard: conversation with the goat, office status and quick actions | Live conversation view |

<a id="a-pbx"></a>

## 🏗️ How the PBX is built

Asterisk **does not run natively or reliably on macOS**, so it lives in a **lightweight Linux VM (Colima, 2 CPU · 2 GB)** on the same Mac. The office (FastAPI) runs on the Mac and Asterisk talks to it over HTTP (registration and routing) and **AudioSocket** (real-time audio).

```mermaid
flowchart LR
  SP["Softphone (Mac)<br/>ext 1001"] -- "SIP / RTP (UDP)" --> AST
  subgraph VM["Linux VM"]
    AST["Asterisk 20<br/>PJSIP · queues · voicemail"]
  end
  AST -- "HTTP: registration and routing" --> API
  AST -- "AudioSocket TCP 9092<br/>8 kHz audio" --> AS
  subgraph Mac["Mac"]
    API["Office (FastAPI)"] --- AS["AudioSocket server<br/>VAD → STT → LLM → TTS"]
  end
```

- **Asterisk 20** with PJSIP, queues, voicemail and optional recording.
- **vzNAT network**: the Mac softphone talks straight to the VM, no UDP port forwarding.
- **AudioSocket** instead of an extra voice engine: the brain and transfers already live in the office.
- **Each department** has a human queue; if nobody answers in 25 s, its **AI voice agent** takes over.

**Numbering plan**

| Ext. | Destination |
|---|---|
| 100 | Reception (Maya) |
| 101 | Management |
| 200–950 | Departments |
| 0 | A person (owner softphone) |
| 1001–1099 | Softphones |
| *97 | Voicemail |

**What an agent can do during a call**

- Transfer to another AI agent with a summary.
- Consult another specialist without transferring (max. 3 per call).
- Hand over to a real person if their softphone is online and in hours.
- Create a brief from what the client said; unknowns stay "pending".
- Turn unattended needs into a follow-up task at hang-up.
- If the department is unavailable: take a message and ask for a callback.

`scripts/test_telephony.sh` runs real tests (A–I): SIP registration, internal call, AI reception, transfer, unavailable department, simultaneous calls, AI down, call log and restart. Nothing is marked PASS just because a config file exists.

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

## 🧑‍💼  The 53 agents by department

```mermaid
pie showData title 53 agents by department
  "Reception" : 1
  "Management" : 2
  "Sales" : 5
  "Support" : 5
  "Marketing" : 7
  "Social media" : 1
  "Ads" : 1
  "Design & brand" : 1
  "Video" : 1
  "Development" : 7
  "Web" : 1
  "Research" : 5
  "Admin" : 4
  "HR" : 4
  "Finance" : 4
  "Operations" : 4
```

<details>
<summary><b>📋  The 53 agents by department</b></summary>

| Ext. | Department | Agents |
|---|---|---|
| 100 | 📞 Reception | 1 |
| 101 | 🏛️ Management | 2 |
| 200 | 📈 Sales | 5 |
| 300 | 🛟 Support | 5 |
| 400 | 📣 Marketing | 7 |
| 410 | 📱 Social media | 1 |
| 420 | 🎯 Ads | 1 |
| 430 | 🎨 Design & brand | 1 |
| 440 | 🎬 Video | 1 |
| 500 | 💻 Development | 7 |
| 510 | 🌐 Web | 1 |
| 600 | 🔬 Research | 5 |
| 700 | 📋 Admin | 4 |
| 800 | 👥 HR | 4 |
| 900 | 💰 Finance | 4 |
| 950 | ⚙️ Operations | 4 |

Total: 53 agents. Maya (ext. 100) transfers calls with context.

</details>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<details>
<summary><b>📞 Maya: the voice receptionist</b></summary>

```
Phone → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (streaming) → TTS → caller
```

<img src="docs/assets/mascota.png" align="right" width="200" alt="Maya">

- **STT**: Whisper (Groq cloud, local MLX / faster-whisper fallback), automatic ES/EN/DE detection.
- **Brain**: cloud models with rotation and a local Ollama fallback.
- **Voice**: Kokoro / system voices; the first sentence is streamed.
- **Robustness**: hum filtering, end-of-turn detection, warm model cache.
- Maya knows the website (islandcrew.es) and explains how to upload a CV.

</details>

<details>
<summary><b>🚀 Install from source</b></summary>

Open **Terminal** and paste:

```bash
cd ~/callcenter/ISLAND_CREW_AI_OFFICE && bash scripts/install.sh
```

- Voice (optional): `bash scripts/install_voice.sh`
- PBX: `bash scripts/install_telephony.sh` — see `docs/TELEFONIA.md`

</details>

<details>
<summary><b>🖥️ Daily use</b></summary>

Double-click the **Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** icon. Closing the window shuts the office down cleanly.

| Action | Command |
|---|---|
| Start (with window) | `scripts/start.sh` |
| Run as 24/7 service | `scripts/start.sh --sin-ventana` |
| Stop | `scripts/stop.sh` |
| Status / health | `scripts/status.sh` |
| Backup | `scripts/backup.sh` |
| Automated tests | `scripts/test.sh` |
| Real PBX tests | `scripts/test_telephony.sh` |

Local address: `http://127.0.0.1:8765` (reachable only from this machine).

</details>

<details>
<summary><b>📦 What's inside</b></summary>

- **HQ**: real status of tasks, agents, calls and health.
- **CEO / Orchestrator**: goals per department with dependencies and a final report.
- **Agents & Departments**: editable roster, tools and permissions.
- **Tasks & Projects**: board, milestones, approvals and memory.
- **Internal chat** with the company, the CEO, a department or an agent.
- **Knowledge**: PDF/DOCX/TXT/MD with search and citations.
- **Memory** per company, agent, client and project.
- **Automations** and daily/weekly reports.
- **Security**: emergency stop, limits, permissions and audit log.

</details>

<a id="a-status"></a>

<details>
<summary><b>🧭 Honest limitations</b></summary>

- Calls from external phones require a paid SIP provider and a number (see `docs/TELEFONIA.md`); not configured.
- German was only tested with synthetic voices.
- Maya does not yet send emails or schedule appointments.
- The Windows installer is untested on a real PC; Windows has no PBX.
- Legal review pending for a voice component (espeak-ng, GPL-3.0) before commercial distribution.

</details>

<details>
<summary><b>💶 Costs</b></summary>

Software €0; electricity only. The cloud (Groq) uses its free tier with limits. A public phone number would carry carrier costs.

</details>

<details>
<summary><b>📚 Documentation</b></summary>

`docs/ARQUITECTURA.md` · `docs/GUIA.md` · `docs/TELEFONIA.md` · `ESTADO.md`

</details>

<div align="center">

<img src="docs/assets/mascota.png" width="150" alt="Island Crew">

<sub>Your island. Your workflow. Your crew.</sub>

</div>
