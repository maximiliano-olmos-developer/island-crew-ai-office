<div align="center">

<p><a href="README.md"><img src="https://img.shields.io/badge/%F0%9F%87%AC%F0%9F%87%A7%20English-00D9FF?style=for-the-badge&labelColor=07132D" alt="English"></a> <a href="README.es.md"><img src="https://img.shields.io/badge/%F0%9F%87%AA%F0%9F%87%B8%20Espa%C3%B1ol-161B22?style=for-the-badge&labelColor=07132D" alt="Español"></a> <a href="README.de.md"><img src="https://img.shields.io/badge/%F0%9F%87%A9%F0%9F%87%AA%20Deutsch-161B22?style=for-the-badge&labelColor=07132D" alt="Deutsch"></a> <a href="README.pt.md"><img src="https://img.shields.io/badge/%F0%9F%87%B5%F0%9F%87%B9%20Portugu%C3%AAs-161B22?style=for-the-badge&labelColor=07132D" alt="Português"></a> <a href="README.zh.md"><img src="https://img.shields.io/badge/%F0%9F%87%A8%F0%9F%87%B3%20%E4%B8%AD%E6%96%87-161B22?style=for-the-badge&labelColor=07132D" alt="中文"></a> <a href="README.pl.md"><img src="https://img.shields.io/badge/%F0%9F%87%B5%F0%9F%87%B1%20Polski-161B22?style=for-the-badge&labelColor=07132D" alt="Polski"></a> <a href="README.ru.md"><img src="https://img.shields.io/badge/%F0%9F%87%B7%F0%9F%87%BA%20%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-161B22?style=for-the-badge&labelColor=07132D" alt="Русский"></a></p>

<img src="docs/assets/ui/hero-en.svg" alt="ISLAND CREW AI CALL CENTER" width="100%">
<!-- contador:inicio -->
<p align="center"><img src="https://komarev.com/ghpvc/?username=MAXIMILIANOGROSS-island-crew-ai-office&label=%F0%9F%91%81%20VIEWS&color=00d4ff&style=for-the-badge" alt="VIEWS"></p>
<!-- contador:fin -->

<a href="#a-what"><img src="docs/assets/ui/nav-en-what.svg" alt="WHAT IT IS" height="44"></a> <a href="#a-feat"><img src="docs/assets/ui/nav-en-features.svg" alt="FEATURES" height="44"></a> <a href="#a-shots"><img src="docs/assets/ui/nav-en-shots.svg" alt="SCREENS" height="44"></a> <a href="#a-dl"><img src="docs/assets/ui/nav-en-download.svg" alt="DOWNLOAD" height="44"></a> <a href="#a-pbx"><img src="docs/assets/ui/nav-en-arch.svg" alt="ARCHITECTURE" height="44"></a> <a href="#a-hw"><img src="docs/assets/ui/nav-en-hardware.svg" alt="HARDWARE" height="44"></a>

<h3>Your AI virtual office and phone switchboard with a voice receptionist — on your own computer.</h3>

<img src="docs/assets/banner-en.jpg" alt="Island Crew" width="100%">

<sub>Conceptual promotional image: screens and figures are illustrative.</sub>

<a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg"><img src="https://img.shields.io/badge/Download%20for%20Mac-Apple%20silicon-00D9FF?style=for-the-badge&labelColor=07132D&logo=apple&logoColor=white" alt="Download for Mac"></a>&nbsp;<a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe"><img src="https://img.shields.io/badge/Download%20for%20Windows-10%20%2F%2011-873DFF?style=for-the-badge&labelColor=07132D" alt="Download for Windows"></a>

<img src="docs/assets/ui/ticker-en.svg" alt="status" width="100%">
<img src="docs/assets/ui/pulse.svg" alt="" width="100%">

</div>

<a id="a-what"></a>

<img src="docs/assets/ui/section-en-1.svg" alt="WHAT IT IS" width="100%">

## ✨ What it is

**Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** turns your computer into an **AI-powered virtual office** and a **phone switchboard with a voice receptionist**. An AI CEO and an orchestrator take your instructions and split them across **16 departments and 53 agents**; the agents work, ask each other for help, their deliverables are verified and everything is logged. On top of that, **Maya** (extension 100) answers calls, understands what the caller needs and passes them to the right specialist.

- 🏢 **Full office**: CEO, orchestrator, tasks, projects, memory and knowledge.
- 📞 **Real PBX** (Asterisk) with softphone and voice agents with transfers.
- 🔒 **Local and private**: data lives on your machine; emergency stop and audit log.
- 🗣️ **Voice in Spanish, English and German** with streaming replies.
- 💶 **Free software**: the cloud uses free tiers with limits.

<img src="docs/assets/ui/stats-en.svg" alt="stats" width="100%">

<div align="center"><img src="docs/assets/equipo.jpg" alt="Island Crew" width="100%"></div>

<a id="a-how"></a>

<img src="docs/assets/ui/section-en-2.svg" alt="HOW A CALL FLOWS" width="100%">

## 🧭 How a call flows

<img src="docs/assets/ui/pipeline-en.svg" alt="pipeline" width="100%">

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

<a id="a-feat"></a>

<img src="docs/assets/ui/section-en-3.svg" alt="FEATURES & STATUS" width="100%">

## ⚡ Features and status

<table>
<tr><td width="50%"><img src="docs/assets/ui/feature-en-1.svg" width="100%"></td><td width="50%"><img src="docs/assets/ui/feature-en-2.svg" width="100%"></td></tr>
<tr><td width="50%"><img src="docs/assets/ui/feature-en-3.svg" width="100%"></td><td width="50%"><img src="docs/assets/ui/feature-en-4.svg" width="100%"></td></tr>
<tr><td width="50%"><img src="docs/assets/ui/feature-en-5.svg" width="100%"></td><td width="50%"><img src="docs/assets/ui/feature-en-6.svg" width="100%"></td></tr>
</table>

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
  style n0 fill:#0B1B3F,color:#fff,stroke:#2BFF88
  style n1 fill:#0B1B3F,color:#fff,stroke:#00D9FF
  style n2 fill:#0B1B3F,color:#fff,stroke:#873DFF
  style n3 fill:#0B1B3F,color:#fff,stroke:#FFB52E
```

<a id="a-shots"></a>

<img src="docs/assets/ui/section-en-4.svg" alt="SCREENSHOTS" width="100%">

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

<table>
<tr><td width="50%"><img src="docs/assets/diseno-centralita-1.jpg" alt="Switchboard: conversation with the goat, office status and quick actions"><br><sub><b>Switchboard: conversation with the goat, office status and quick actions</b></sub></td><td width="50%"><img src="docs/assets/diseno-centralita-2.jpg" alt="Live conversation view"><br><sub><b>Live conversation view</b></sub></td></tr>
</table>

<div align="center"><img src="docs/assets/video.webp" alt="ISLAND CREW AI CALL CENTER" width="100%"></div>

<!-- crew:inicio -->

## 🐐 The Crew

<p align="center"><i>The Island Crew goats, behind the bar</i></p>

<table>
<tr><td width="33%" align="center"><img src="docs/assets/crew/cabra-curriculums.jpg" alt="Reviewing CVs" width="100%"><br><sub><b>Reviewing CVs</b></sub></td><td width="33%" align="center"><img src="docs/assets/crew/cabra-presenta.jpg" alt="Island Crew introduces itself" width="100%"><br><sub><b>Island Crew introduces itself</b></sub></td><td width="33%" align="center"><img src="docs/assets/crew/cabra-encargada.jpg" alt="The venue manager" width="100%"><br><sub><b>The venue manager</b></sub></td></tr>
</table>

<!-- crew:fin -->


<a id="a-dl"></a>

<img src="docs/assets/ui/section-en-5.svg" alt="DOWNLOAD" width="100%">

## ⬇️ Downloads

<p align="center"><a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg"><img src="https://img.shields.io/badge/Download%20for%20Mac-Apple%20silicon-00D9FF?style=for-the-badge&labelColor=07132D&logo=apple&logoColor=white"></a>&nbsp;<a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe"><img src="https://img.shields.io/badge/Download%20for%20Windows-10%20%2F%2011-873DFF?style=for-the-badge&labelColor=07132D"></a></p>

<img src="docs/assets/promo-centralita.jpg" alt="Island Crew Centralita" width="100%">

Version **1.3.0**. The repository is private: you need access to download.

| | |
|---|---|
| 🍎 **Mac (Apple silicon)** | [Island-Crew-IA-Call-Center-1.3.0.dmg](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg) |
| 🪟 **Windows 10/11** | [Island-Crew-IA-Call-Center-Setup-1.3.0.exe](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe) |
| 🔐 SHA-256 | [SHA256.txt](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/SHA256.txt) |

[➡️ Releases / v1.3.0](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/tag/v1.3.0)

> ⚠️ **Windows is untested on a real PC** and does not include the PBX. Installers are unsigned: macOS and Windows may warn about an "unverified developer".

<a id="a-pbx"></a>

<img src="docs/assets/ui/section-en-6.svg" alt="ARCHITECTURE" width="100%">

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

<details>
<summary><b>☎️ Numbering plan</b></summary>

| Ext. | Destination |
|---|---|
| 100 | Reception (Maya) |
| 101 | Management |
| 200–950 | Departments |
| 0 | A person (owner softphone) |
| 1001–1099 | Softphones |
| *97 | Voicemail |

</details>

<details>
<summary><b>🔀 What an agent can do during a call</b></summary>

- Transfer to another AI agent with a summary.
- Consult another specialist without transferring (max. 3 per call).
- Hand over to a real person if their softphone is online and in hours.
- Create a brief from what the client said; unknowns stay "pending".
- Turn unattended needs into a follow-up task at hang-up.
- If the department is unavailable: take a message and ask for a callback.

`scripts/test_telephony.sh` runs real tests (A–I): SIP registration, internal call, AI reception, transfer, unavailable department, simultaneous calls, AI down, call log and restart. Nothing is marked PASS just because a config file exists.

</details>

<details>
<summary><b>📞 Maya: the voice receptionist</b></summary>

```
Phone → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (streaming) → TTS → caller
```

<img src="docs/assets/mascota.png" align="right" width="180" alt="Maya">

- **STT**: Whisper (Groq cloud, local MLX / faster-whisper fallback), automatic ES/EN/DE detection.
- **Brain**: cloud models with rotation and a local Ollama fallback.
- **Voice**: Kokoro / system voices; the first sentence is streamed.
- **Robustness**: hum filtering, end-of-turn detection, warm model cache.
- Maya knows the website (islandcrew.es) and explains how to upload a CV.

</details>

<img src="docs/assets/ui/agents-en.svg" alt="53 agents by department" width="100%">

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


<img src="docs/assets/ui/section-en-7.svg" alt="TECH STACK" width="100%">

## 🛠️ Tech stack

<p align="center">
<img src="https://img.shields.io/badge/Python-FastAPI-3776AB?style=for-the-badge&labelColor=07132D&logo=python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/SQLite-storage-003B57?style=for-the-badge&labelColor=07132D&logo=sqlite&logoColor=white" alt="SQLite">
<img src="https://img.shields.io/badge/Asterisk-20%20%C2%B7%20PJSIP-F68F1E?style=for-the-badge&labelColor=07132D" alt="Asterisk">
<img src="https://img.shields.io/badge/Colima-Linux%20VM-00D9FF?style=for-the-badge&labelColor=07132D" alt="Colima">
<img src="https://img.shields.io/badge/Ollama-local%20AI-873DFF?style=for-the-badge&labelColor=07132D&logo=ollama&logoColor=white" alt="Ollama">
<img src="https://img.shields.io/badge/Whisper-STT-FFB52E?style=for-the-badge&labelColor=07132D" alt="Whisper">
<img src="https://img.shields.io/badge/Kokoro-TTS-FF6B47?style=for-the-badge&labelColor=07132D" alt="Kokoro">
<img src="https://img.shields.io/badge/pywebview-desktop-00D9FF?style=for-the-badge&labelColor=07132D" alt="pywebview">
<img src="https://img.shields.io/badge/WebSocket-real%20time-873DFF?style=for-the-badge&labelColor=07132D" alt="WebSocket">
<img src="https://img.shields.io/badge/macOS-Apple%20silicon-FFB52E?style=for-the-badge&labelColor=07132D&logo=apple&logoColor=white" alt="macOS">
<img src="https://img.shields.io/badge/Windows-10%20%2F%2011-00D9FF?style=for-the-badge&labelColor=07132D" alt="Windows">
</p>

<a id="a-hw"></a>

<img src="docs/assets/ui/section-en-8.svg" alt="HARDWARE" width="100%">

## 🔌 Coming soon: the hardware

<p align="center"><img src="https://img.shields.io/badge/COMING%20SOON-v2-FFB52E?style=for-the-badge&labelColor=07132D" alt="COMING SOON"></p>

We are designing an **Island Crew AI Call Center box**: a dedicated, always-on device that runs the switchboard and Maya without depending on your computer, with **SIM and SIP** support to receive calls from external phones. It is in the **design phase**: the picture is a concept, there are no units or price yet.

<div align="center">

<img src="docs/assets/hardware.jpg" alt="Island Crew hardware" width="100%">

<sub>Island Crew hardware concept (not an available product).</sub>

</div>

<a id="a-status"></a>

<img src="docs/assets/ui/section-en-9.svg" alt="RUN & DOCS" width="100%">

## 🧰 Run & docs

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


<img src="docs/assets/ui/pulse.svg" alt="" width="100%">

<div align="center">

<img src="docs/assets/mascota.png" width="150" alt="Island Crew">

<sub><i>Your island. Your workflow. Your crew.</i></sub>

Created by **[Maximiliano Olmos Sánchez](https://www.linkedin.com/in/maximiliano-olmos-sanchez/)** for Island Crew Marketing<br>
© 2026 [Maximiliano Olmos Sánchez](https://www.linkedin.com/in/maximiliano-olmos-sanchez/) para Island Crew Marketing · All rights reserved.<br>
**hola@islandcrew.es** · <b>Made in the Canary Islands 🌴</b>

</div>
