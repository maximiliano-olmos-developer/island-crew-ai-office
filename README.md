<div align="center">

<img src="docs/assets/logo.png" alt="Island Crew AI Office" width="220">

# 🏝️ ISLAND CREW AI OFFICE

**Your AI virtual office and phone switchboard with a voice receptionist — running on your own Mac.**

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

<div align="center">

<img src="docs/assets/centralita.jpg" alt="Island Crew AI Office interface" width="900">

<sub>Concept image of the switchboard interface. Figures shown are illustrative.</sub>

</div>

<div align="center">

<img src="docs/assets/equipo.jpg" alt="Island Crew agent team" width="900">

</div>

<details>
<summary><b>🧑‍💼 The 53 agents by department</b></summary>

| Ext. | Department | Agents |
|---|---|---|
| 100 | 📞 Reception | 1 |
| 101 | 🏛️ Management | 2 |
| 200 | 📈 Sales | 5 |
| 300 | 🛟 Support | 5 |
| 400 | 📣 Marketing | 7 |
| 410 | 📱 Social | 1 |
| 420 | 🎯 Ads | 1 |
| 430 | 🎨 Design | 1 |
| 440 | 🎬 Video | 1 |
| 500 | 💻 Dev | 7 |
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
- **Switchboard**: extensions 100–950, SIP softphones, AI voice agents, context-aware transfers, queues, voicemail and a live panel.
- **Knowledge**: PDF/DOCX/TXT/MD with search and source citations.
- **Memory**: per company, agent, client and project, with contradiction detection.
- **Automations** and daily/weekly **reports**.
- **Security**: emergency stop, limits, permissions, approvals and audit log.

</details>

<details>
<summary><b>📞 Maya: the voice receptionist</b></summary>

<img src="docs/assets/mascota.png" align="right" width="260" alt="Maya / Island Crew">

Call flow:

```
Phone → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (streaming) → TTS → caller
```

- **STT**: Whisper (Groq cloud, with local MLX / faster-whisper fallback), automatic ES/EN/DE detection.
- **Brain**: cloud models with rotation and a local Ollama fallback.
- **Voice**: Kokoro / macOS voices; first sentence streamed to cut waiting time.
- **Robustness**: hum filtering, end-of-turn detection, warm model cache.
- Maya knows the website (islandcrew.es) and explains how to upload a CV.

</details>

<details>
<summary><b>🧭 Honest status & roadmap</b></summary>

**Works:** the office, the internal PBX with softphone, Maya answering internal calls in Spanish and English.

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
