<div align="center">

<img src="docs/assets/logo.png" alt="Island Crew AI Office" width="220">

# 🏝️ ISLAND CREW AI OFFICE

**Tu oficina virtual de IA y centralita telefónica con recepcionista de voz — en tu propio Mac.**

[![English](https://img.shields.io/badge/🇬🇧_English-CAMBIAR-555?style=for-the-badge)](README.md) [![Español](https://img.shields.io/badge/🇪🇸_Español-ACTIVO-c8102e?style=for-the-badge)](README.es.md)

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-local-003B57?logo=sqlite&logoColor=white)
![Asterisk](https://img.shields.io/badge/Asterisk-PBX-F68F1E)
![Ollama](https://img.shields.io/badge/Ollama-local%20AI-000000)
![Platform](https://img.shields.io/badge/macOS-Apple%20Silicon-lightgrey?logo=apple)
![Languages](https://img.shields.io/badge/voice-ES%20%7C%20EN%20%7C%20DE-success)

</div>

---

## ✨ ¿Qué es?

Una CEO IA y un orquestador reciben tus instrucciones, las reparten entre **16 departamentos y 53 agentes**, los agentes trabajan con IA, se piden ayuda entre ellos, sus entregables se verifican y todo queda registrado. Además incluye una **centralita Asterisk real** con **Maya**, una recepcionista de voz que atiende primero. **Cada uno de los 53 agentes tiene su propia extensión, personalidad y voz**; Maya es solo la puerta de entrada.

- 🏢 **Oficina completa**: CEO, orquestador, tareas, proyectos, memoria y conocimiento.
- 📞 **Centralita real**: Asterisk + softphone SIP + agentes de voz IA con transferencias.
- 🔒 **Local y privada**: los datos viven en tu Mac; parada de emergencia y auditoría.
- 🗣️ **Voz en ES / EN / DE** con respuesta en streaming.
- 💶 **Coste de software 0 €** (la nube usa planes gratuitos con límites).

<div align="center">

<img src="docs/assets/centralita.jpg" alt="Interfaz de Island Crew AI Office" width="900">

<sub>Imagen conceptual de la interfaz de la centralita. Las cifras mostradas son ilustrativas.</sub>

<img src="docs/assets/equipo.jpg" alt="Equipo de agentes de Island Crew" width="900">

</div>

---

## 📸 Capturas

<table>
<tr>
<td width="50%"><img src="docs/assets/ui-crew-command.jpg" alt="Crew Command: el panel de mando"><br><sub><b>Crew Command: el panel de mando</b></sub></td>
<td width="50%"><img src="docs/assets/ui-conocimiento.jpg" alt="Conocimiento: documentos que los agentes citan"><br><sub><b>Conocimiento: documentos que los agentes citan</b></sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/assets/ui-ceo.jpg" alt="CEO: chat que crea y reparte proyectos"><br><sub><b>CEO: chat que crea y reparte proyectos</b></sub></td>
<td width="50%"><img src="docs/assets/ui-monitor.jpg" alt="Monitor del sistema: CPU, RAM, modelos y servicios"><br><sub><b>Monitor del sistema: CPU, RAM, modelos y servicios</b></sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/assets/ui-seguridad.jpg" alt="Seguridad: parada de emergencia y permisos"><br><sub><b>Seguridad: parada de emergencia y permisos</b></sub></td>
<td width="50%"><img src="docs/assets/ui-oficina-virtual.jpg" alt="Oficina virtual: departamentos y agentes"><br><sub><b>Oficina virtual: departamentos y agentes</b></sub></td>
</tr>
</table>

---

## 🏗️ Cómo está construida la centralita

Asterisk **no corre de forma nativa y fiable en macOS**, así que vive en una **VM Linux ligera (Colima, 2 CPU · 2 GB)** dentro del propio Mac. La oficina (FastAPI) corre en el Mac y Asterisk le habla por dos canales: HTTP para registro y enrutado, y **AudioSocket** (TCP) para el audio en tiempo real.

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

- **Asterisk 20 (Alpine)** con PJSIP, colas, buzón de voz y grabación opcional.
- **Red vzNAT**: el softphone del Mac habla directamente con la VM, sin reenvío de puertos UDP.
- **AudioSocket** (módulo estándar) en lugar de un motor de voz extra: el cerebro y las transferencias ya son de la oficina.
- Desde la VM, el Mac se alcanza en `192.168.5.2`; la oficina solo escucha en local.
- **Cada departamento** tiene una cola de personas; si nadie contesta en 25 s, atiende su **agente de voz IA**.

**Plan de numeración**

| Ext. | Destino |
|---|---|
| 100 | Recepción (Maya) |
| 101 | Dirección |
| 200–950 | Departamentos (ver tabla de agentes) |
| 0 | Una persona (softphone del propietario) |
| 1001–1099 | Softphones |
| *97 | Buzón de voz |

**Qué puede hacer un agente durante una llamada**

- Transferir a otro agente IA con un resumen (no vuelve a preguntar lo dicho).
- Consultar a otro especialista sin transferir (máx. 3 por llamada).
- Pasar a una persona real si su softphone está conectado y en horario.
- Crear un brief con lo que dijo el cliente; lo desconocido queda «pendiente».
- Convertir lo no atendido en una tarea de seguimiento al colgar.
- Si el departamento no está disponible: toma mensaje y pide devolución.

**Pruebas reales (A–I)**

`scripts/test_telephony.sh` ejecuta registro SIP, llamada interna, recepción IA, transferencia, departamento no disponible, varias llamadas a la vez, IA caída, registro y reinicio. Cada prueba da PASS / FAIL / NOT TESTED / BLOCKED; nada se marca PASS por existir un archivo de configuración.

---

<details>
<summary><b>📞 Maya: la recepcionista de voz</b></summary>

Flujo de una llamada:

```
Phone → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (streaming) → TTS → caller
```

<img src="docs/assets/mascota.png" align="right" width="200" alt="Maya">

- **STT**: Whisper (nube Groq, con respaldo local MLX / faster-whisper), detección automática ES/EN/DE.
- **Cerebro**: modelos en la nube con rotación y respaldo local en Ollama.
- **Voz**: Kokoro / voces de macOS; la primera frase se emite en streaming para reducir la espera.
- **Robustez**: filtro de zumbidos, detección de fin de turno, caché caliente del modelo.
- Maya conoce la web (islandcrew.es) y explica cómo subir el CV.

</details>

<details>
<summary><b>🧑‍💼 Los 53 agentes por departamento</b></summary>

| Ext. | Departamento | Agentes |
|---|---|---|
| 100 | 📞 Recepción | 1 |
| 101 | 🏛️ Dirección | 2 |
| 200 | 📈 Ventas | 5 |
| 300 | 🛟 Atención al cliente | 5 |
| 400 | 📣 Marketing | 7 |
| 410 | 📱 Redes sociales | 1 |
| 420 | 🎯 Publicidad | 1 |
| 430 | 🎨 Diseño y marca | 1 |
| 440 | 🎬 Vídeo y audiovisual | 1 |
| 500 | 💻 Desarrollo | 7 |
| 510 | 🌐 Web y soluciones digitales | 1 |
| 600 | 🔬 Investigación | 5 |
| 700 | 📋 Administración | 4 |
| 800 | 👥 Recursos humanos | 4 |
| 900 | 💰 Finanzas | 4 |
| 950 | ⚙️ Operaciones | 4 |

Total: 53 agentes. Maya (ext. 100) es la recepcionista y los transfiere con contexto.

</details>

<details>
<summary><b>🚀 Instalación</b></summary>

Abre **Terminal** y pega:

```bash
cd ~/callcenter/ISLAND_CREW_AI_OFFICE && bash scripts/install.sh
```

El instalador revisa tu Mac, crea un entorno Python aislado, instala Ollama si falta, descarga el modelo local y crea la app **Island Crew AI Office**.

- Voz (opcional): `bash scripts/install_voice.sh`
- Centralita (Asterisk): `bash scripts/install_telephony.sh` — ver `docs/TELEFONIA.md`

</details>

<details>
<summary><b>🖥️ Uso diario</b></summary>

Doble clic en el icono **Island Crew AI Office**. Al cerrar la ventana, la oficina se apaga de forma ordenada.

| Acción | Comando |
|---|---|
| Arrancar (con ventana) | `scripts/start.sh` |
| Arrancar como servicio 24/7 | `scripts/start.sh --sin-ventana` |
| Apagar | `scripts/stop.sh` (`--ia` apaga también Ollama) |
| Estado / salud | `scripts/status.sh` |
| Copia de seguridad | `scripts/backup.sh` |
| Pruebas automáticas | `scripts/test.sh` |
| Pruebas reales de la centralita | `scripts/test_telephony.sh` |

Dirección local: `http://127.0.0.1:8765` (solo accesible desde este Mac).

</details>

<details>
<summary><b>📦 Qué hay dentro</b></summary>

- **Sede**: estado real de tareas, agentes, llamadas, aprobaciones y salud.
- **CEO / Orquestador**: objetivos planificados por departamento con dependencias e informe final.
- **Agentes y Departamentos**: plantilla editable, herramientas y permisos por agente.
- **Tareas y Proyectos**: tablero por estados, hitos, aprobaciones y memoria.
- **Chat interno**: con la empresa, la CEO, un departamento o un agente.
- **Conocimiento**: PDF/DOCX/TXT/MD con búsqueda y citas de fuentes.
- **Memoria**: por empresa, agente, cliente y proyecto, con detección de contradicciones.
- **Automatizaciones** e informes diarios/semanales.
- **Seguridad**: parada de emergencia, límites, permisos, aprobaciones y auditoría.

</details>

<details>
<summary><b>🧭 Estado honesto y hoja de ruta</b></summary>

**Funciona:** la oficina, la centralita interna con softphone y Maya atendiendo llamadas internas en español e inglés.

**Pendiente / limitaciones:**

- Las llamadas desde teléfonos externos requieren un operador SIP de pago y un número (ver `docs/TELEFONIA.md`); no está configurado.
- El alemán está probado solo con voces sintéticas; falta validarlo en llamada real.
- Maya aún no ejecuta acciones externas: avisar por email con el resumen, enviar propuestas al cliente, transferir o agendar citas.

</details>

<details>
<summary><b>💶 Costes</b></summary>

Software 0 €; solo electricidad. La nube (Groq) usa su plan gratuito con límites. Un número público tendría coste del operador.

</details>

<details>
<summary><b>📚 Documentación</b></summary>

`docs/ARQUITECTURA.md` · `docs/GUIA.md` · `docs/TELEFONIA.md` · `ESTADO.md`

</details>

<div align="center">

<img src="docs/assets/mascota.png" width="160" alt="Island Crew">

<sub>Tu isla. Tu oficina. Tu crew.</sub>

</div>
