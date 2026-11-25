<div align="center">

<img src="docs/assets/logo.png" alt="Island Crew AI Office" width="220">

# 🏝️ ISLAND CREW AI OFFICE

**Your AI virtual office and phone switchboard with a voice receptionist — on your own Mac.**

[![English](https://img.shields.io/badge/🇬🇧_English-ACTIVE-1f6feb?style=for-the-badge)](README.md) [![Español](https://img.shields.io/badge/🇪🇸_Español-SWITCH-555?style=for-the-badge)](README.es.md)

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-local-003B57?logo=sqlite&logoColor=white)
![Asterisk](https://img.shields.io/badge/Asterisk-PBX-F68F1E)
![Ollama](https://img.shields.io/badge/Ollama-local%20AI-000000)
![Platform](https://img.shields.io/badge/macOS-Apple%20Silicon-lightgrey?logo=apple)
![Languages](https://img.shields.io/badge/voice-ES%20%7C%20EN%20%7C%20DE-success)

</div>

---

## ✨ What is it?

An AI CEO and an orchestrator take your instructions, split them across **16 departments and 53 agents**, the agents work with AI, ask each other for help, their deliverables are verified and everything is logged. It also includes a **real Asterisk PBX** with **Maya**, a voice receptionist that picks up first. **All 53 agents have their own extension, personality and voice**; Maya is just the front door.

- 🏢 **Full office**: CEO, orchestrator, tasks, projects, memory and knowledge.
- 📞 **Real PBX**: Asterisk + SIP softphone + AI voice agents with call transfers.
- 🔒 **Local and private**: data lives on your Mac; emergency stop and audit log.
- 🗣️ **Voice in ES / EN / DE** with streaming replies.
- 💶 **€0 software cost** (the cloud uses free tiers with limits).

<div align="center">

<img src="docs/assets/centralita.jpg" alt="Island Crew AI Office interface" width="900">

<sub>Concept image of the switchboard interface. Figures shown are illustrative.</sub>

<img src="docs/assets/equipo.jpg" alt="Island Crew agent team" width="900">

</div>

---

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

---

## 🏗️ How the PBX is built

Asterisk **does not run natively or reliably on macOS**, so it lives in a **lightweight Linux VM (Colima, 2 CPU · 2 GB)** on the same Mac. The office (FastAPI) runs on the Mac and Asterisk talks to it over two channels: HTTP for registration and routing, and **AudioSocket** (TCP) for real-time audio.

```mermaid
flowchart LR
  SP["Softphone (Mac)<br/>ext 1001"] -- "SIP / RTP (UDP)" --> AST
  subgraph VM["Linux VM (Colima)"]
    AST["Asterisk 20<br/>PJSIP · queues · voicemail"]
  end
  AST -- "HTTP: registration · routing" --> API
  AST -- "AudioSocket TCP :9092<br/>8 kHz audio" --> AS
  subgraph Mac["Mac (local)"]
    API["Office (FastAPI)"] --- AS["AudioSocket server<br/>VAD → STT → LLM → TTS"]
  end
```

- **Asterisk 20 (Alpine)** with PJSIP, queues, voicemail and optional recording.
- **vzNAT network**: the Mac softphone talks straight to the VM, with no UDP port forwarding.
- **AudioSocket** (standard module) instead of an extra voice engine: the brain and transfers already live in the office.
- From the VM, the Mac is reached at `192.168.5.2`; the office only listens locally.
- **Each department** has a human queue; if nobody answers in 25 s, its **AI voice agent** takes over.

**Numbering plan**

| Ext. | Destination |
|---|---|
| 100 | Reception (Maya) |
| 101 | Management |
| 200–950 | Departments (see agent table) |
| 0 | A person (owner softphone) |
| 1001–1099 | Softphones |
| *97 | Voicemail |

**What an agent can do during a call**

- Transfer to another AI agent with a summary (no repeated questions).
- Consult another specialist without transferring (max. 3 per call).
- Hand over to a real person if their softphone is online and in hours.
- Create a brief from what the client said; unknowns stay "pending".
- Turn unattended needs into a follow-up task at hang-up.
- If the department is unavailable: take a message and ask for a callback.

**Real tests (A–I)**

`scripts/test_telephony.sh` runs SIP registration, internal call, AI reception, transfer, unavailable department, simultaneous calls, AI down, call log and restart. Each test reports PASS / FAIL / NOT TESTED / BLOCKED; nothing is marked PASS just because a config file exists.

---

<details>
<summary><b>📞 Maya: the voice receptionist</b></summary>

Call flow:

```
Phone → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (streaming) → TTS → caller
```

<img src="docs/assets/mascota.png" align="right" width="200" alt="Maya">

- **STT**: Whisper (Groq cloud, with local MLX / faster-whisper fallback), automatic ES/EN/DE detection.
- **Brain**: cloud models with rotation and a local Ollama fallback.
- **Voice**: Kokoro / macOS voices; the first sentence is streamed to cut waiting time.
- **Robustness**: hum filtering, end-of-turn detection, warm model cache.
- Maya knows the website (islandcrew.es) and explains how to upload a CV.

</details>

<details>
<summary><b>🧑‍💼 The 53 agents by department</b></summary>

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

Total: 53 agents. Maya (ext. 100) is the receptionist and transfers calls with context.

</details>

<details>
<summary><b>🚀 Installation</b></summary>

Open **Terminal** and paste:

```bash
cd ~/callcenter/ISLAND_CREW_AI_OFFICE && bash scripts/install.sh
```

The installer checks your Mac, creates an isolated Python environment, installs Ollama if missing, downloads the local model and creates the **Island Crew AI Office** app.

- Voice (optional): `bash scripts/install_voice.sh`
- PBX (Asterisk): `bash scripts/install_telephony.sh` — see `docs/TELEFONIA.md`

</details>

<details>
<summary><b>🖥️ Daily use</b></summary>

Double-click the **Island Crew AI Office** icon. Closing the window shuts the office down cleanly.

| Action | Command |
|---|---|
| Start (with window) | `scripts/start.sh` |
| Run as 24/7 service | `scripts/start.sh --sin-ventana` |
| Stop | `scripts/stop.sh` (`--ia` also stops Ollama) |
| Status / health | `scripts/status.sh` |
| Backup | `scripts/backup.sh` |
| Automated tests | `scripts/test.sh` |
| Real PBX tests | `scripts/test_telephony.sh` |

Local address: `http://127.0.0.1:8765` (reachable only from this Mac).

</details>

<details>
<summary><b>📦 What's inside</b></summary>

- **HQ**: real status of tasks, agents, calls, approvals and health.
- **CEO / Orchestrator**: goals planned per department with dependencies and a final report.
- **Agents & Departments**: editable roster, tools and permissions per agent.
- **Tasks & Projects**: status board, milestones, approvals and memory.
- **Internal chat**: with the company, the CEO, a department or a single agent.
- **Knowledge**: PDF/DOCX/TXT/MD with search and source citations.
- **Memory**: per company, agent, client and project, with contradiction detection.
- **Automations** and daily/weekly reports.
- **Security**: emergency stop, limits, permissions, approvals and audit log.

</details>

<details>
<summary><b>🧭 Honest status & roadmap</b></summary>

**Works:** the office, the internal PBX with softphone, and Maya answering internal calls in Spanish and English.

**Pending / limitations:**

- Calls from external phones require a paid SIP provider and a number (see `docs/TELEFONIA.md`); not configured.
- German is only tested with synthetic voices; real-call validation is pending.
- Maya does not yet perform external actions: emailing a call summary, sending proposals to clients, transferring or scheduling appointments.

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

<img src="docs/assets/mascota.png" width="160" alt="Island Crew">

<sub>Your island. Your workflow. Your crew.</sub>

</div>
