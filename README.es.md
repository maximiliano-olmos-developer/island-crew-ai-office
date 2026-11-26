<div align="center">

<img src="docs/assets/header-celeste.png" alt="Island Crew IA CALL CENTER SOFTWARE AND HARDWARE" width="100%">

**Tu oficina virtual de IA y centralita telefónica con recepcionista de voz — en tu propio Mac.**

[![English](https://img.shields.io/badge/🇬🇧-English-555555?style=for-the-badge)](README.md) [![Español](https://img.shields.io/badge/🇪🇸-Español-1f6feb?style=for-the-badge)](README.es.md) [![Deutsch](https://img.shields.io/badge/🇩🇪-Deutsch-555555?style=for-the-badge)](README.de.md)

<img src="docs/assets/banner-es.jpg" alt="Island Crew Centralita" width="900">

<sub>Imagen promocional conceptual: pantallas y cifras ilustrativas.</sub>

[Qué es](#a-what) · [Cómo funciona](#a-how) · [Hardware](#a-hw) · [Capturas](#a-shots) · [Descargas](#a-dl) · [Centralita](#a-pbx) · [Estado](#a-status)

[![Mac](https://img.shields.io/badge/⬇-Mac_chip_Apple-000000?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/tag/v1.3.0) [![Windows](https://img.shields.io/badge/⬇-Windows_10%2F11-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/tag/v1.3.0)

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white) ![Asterisk](https://img.shields.io/badge/Asterisk-PBX-F68F1E) ![Ollama](https://img.shields.io/badge/Ollama-local%20AI-000000) ![Voice](https://img.shields.io/badge/voice-ES%20%7C%20EN%20%7C%20DE-success) ![Version](https://img.shields.io/badge/version-1.3.0-blue)

</div>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-what"></a>

## ✨ ¿Qué es?

**Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** es un software que convierte tu ordenador en una **oficina virtual con inteligencia artificial** y en una **centralita telefónica con recepcionista de voz**. Una CEO IA y un orquestador reciben tus instrucciones y las reparten entre **16 departamentos y 53 agentes**; los agentes trabajan, se piden ayuda, sus entregables se verifican y todo queda registrado. Además, **Maya** (extensión 100) atiende las llamadas, entiende lo que necesita quien llama y lo pasa al especialista adecuado.

- 🏢 **Oficina completa**: CEO, orquestador, tareas, proyectos, memoria y conocimiento.
- 📞 **Centralita real** (Asterisk) con softphone y agentes de voz con transferencias.
- 🔒 **Local y privada**: los datos viven en tu equipo; parada de emergencia y auditoría.
- 🗣️ **Voz en español, inglés y alemán** con respuesta en streaming.
- 💶 **Software gratuito**: la nube usa planes gratuitos con límites.

<div align="center">

<img src="docs/assets/equipo.jpg" alt="Island Crew agents" width="900">

</div>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-how"></a>

## 🧭 Cómo funciona

| 1️⃣ Llama alguien | 2️⃣ Maya escucha y entiende | 3️⃣ El agente adecuado resuelve |
|---|---|---|
| Una persona llama (hoy, por softphone interno). | Maya transcribe, razona y responde con voz natural en el idioma de quien llama. | Si hace falta, transfiere a un agente especialista con un resumen; lo no resuelto se convierte en tarea. |

```mermaid
sequenceDiagram
  participant C as Llamante
  participant A as Asterisk
  participant M as Maya
  participant D as Agente del departamento
  C->>A: Llama a la ext. 100
  A->>M: Audio en tiempo real (AudioSocket)
  M->>M: Voz → texto → IA → voz
  M-->>C: Responde con voz natural
  M->>D: Transfiere con resumen
  D-->>C: Continúa la llamada
```

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-hw"></a>

## 🔌 Próximamente: el hardware

![status](https://img.shields.io/badge/PRÓXIMAMENTE-F5B84A?style=for-the-badge)

Estamos diseñando una **caja Island Crew AI Call Center**: un equipo dedicado, siempre encendido, que lleva la centralita y a Maya sin depender de tu ordenador, con entrada para **SIM y SIP** para recibir llamadas de teléfonos externos. Está en **fase de diseño**: la imagen es un concepto, todavía no hay unidades ni precio.

<div align="center">

<img src="docs/assets/hardware.jpg" alt="Island Crew hardware" width="800">

<sub>Concepto del hardware Island Crew (no es un producto disponible).</sub>

</div>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

## 📊 Funciones y estado

| Función | Estado |
|---|---|
| Recepción de llamadas (interna) | ✅ |
| Agente IA Maya (ES / EN) | ✅ |
| Alemán en llamada real | 🟡 probado solo con voces sintéticas |
| Informes y trazabilidad (registro, informes diarios) | 🟡 |
| Cumplimiento RGPD (avisos de grabación, retención) | 🟡 revisión legal pendiente |
| Emails con el resumen de la llamada | 🟡 listo; el envío necesita configurar tu correo SMTP |
| Agenda y citas (con invitación .ics) | 🟡 se registran al colgar la llamada |
| Llamadas desde teléfonos externos (SIM / SIP) | 🔜 |
| Sincronización en la nube | 🔜 |
| Hardware Island Crew | 🔜 concepto |

<sub>✅ disponible · 🟡 parcial · 🔜 en desarrollo / planificado</sub>

```mermaid
flowchart LR
  n0["<b>✅ Ahora</b><br/>Oficina · 53 agentes · centralita interna · Maya ES/EN · instaladores Mac y Windows"]
  n1["<b>🔜 Siguiente</b><br/>Citas en vivo durante la llamada · número SIP para llamadas externas"]
  n2["<b>🔜 Hardware</b><br/>Caja Island Crew con SIM/SIP"]
  n3["<b>🔜 Después</b><br/>Revisión RGPD · sincronización en la nube · versión empresa"]
  n0 --> n1 --> n2 --> n3
  style n0 fill:#14532d,color:#fff,stroke:#22c55e
  style n1 fill:#1e3a8a,color:#fff
  style n2 fill:#1e3a8a,color:#fff
  style n3 fill:#374151,color:#fff
```

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-shots"></a>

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

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<a id="a-dl"></a>

## ⬇️ Descargas

![Island Crew Centralita](docs/assets/promo-centralita.jpg)

Versión **1.3.0**. El repositorio es privado: necesitas acceso para descargar.

| | |
|---|---|
| 🍎 **Mac (chip Apple)** | [Island-Crew-IA-Call-Center-1.3.0.dmg](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg) |
| 🪟 **Windows 10/11** | [Island-Crew-IA-Call-Center-Setup-1.3.0.exe](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe) |
| 🔐 SHA-256 | [SHA256.txt](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/download/v1.3.0/SHA256.txt) |

[➡️ Releases / v1.3.0](https://github.com/MAXIMILIANOGROSS/island-crew-ai-office/releases/tag/v1.3.0)

> ⚠️ **Windows está sin probar en un PC real** y no incluye la centralita. Los instaladores no están firmados: macOS y Windows pueden avisar de «desarrollador no verificado».

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

## 🎨 Diseño de la interfaz

| | |
|---|---|
| ![Centralita: conversación con la cabra, estado de la oficina y acciones rápidas](docs/assets/diseno-centralita-1.jpg) | ![Vista de conversación en curso](docs/assets/diseno-centralita-2.jpg) |
| Centralita: conversación con la cabra, estado de la oficina y acciones rápidas | Vista de conversación en curso |

<a id="a-pbx"></a>

## 🏗️ Cómo está construida la centralita

Asterisk **no corre de forma nativa y fiable en macOS**, así que vive en una **VM Linux ligera (Colima, 2 CPU · 2 GB)** en el mismo Mac. La oficina (FastAPI) corre en el Mac y Asterisk le habla por HTTP (registro y enrutado) y por **AudioSocket** (audio en tiempo real).

```mermaid
flowchart LR
  SP["Softphone (Mac)<br/>ext 1001"] -- "SIP / RTP (UDP)" --> AST
  subgraph VM["Máquina virtual Linux"]
    AST["Asterisk 20<br/>PJSIP · queues · voicemail"]
  end
  AST -- "HTTP: registro y enrutado" --> API
  AST -- "AudioSocket TCP 9092<br/>audio 8 kHz" --> AS
  subgraph Mac["Mac"]
    API["Oficina (FastAPI)"] --- AS["Servidor AudioSocket<br/>VAD → STT → LLM → TTS"]
  end
```

- **Asterisk 20** con PJSIP, colas, buzón de voz y grabación opcional.
- **Red vzNAT**: el softphone del Mac habla directo con la VM, sin reenvío de puertos UDP.
- **AudioSocket** en lugar de un motor de voz extra: el cerebro y las transferencias ya son de la oficina.
- **Cada departamento** tiene cola de personas; si nadie contesta en 25 s, atiende su **agente de voz IA**.

**Plan de numeración**

| Ext. | Destino |
|---|---|
| 100 | Recepción (Maya) |
| 101 | Dirección |
| 200–950 | Departamentos |
| 0 | Una persona (softphone del propietario) |
| 1001–1099 | Softphones |
| *97 | Buzón de voz |

**Qué puede hacer un agente en una llamada**

- Transferir a otro agente IA con un resumen.
- Consultar a otro especialista sin transferir (máx. 3 por llamada).
- Pasar a una persona real si su softphone está conectado y en horario.
- Crear un brief con lo que dijo el cliente; lo desconocido queda «pendiente».
- Convertir lo no atendido en una tarea de seguimiento al colgar.
- Si el departamento no está disponible: toma mensaje y pide devolución.

`scripts/test_telephony.sh` ejecuta pruebas reales (A–I): registro SIP, llamada interna, recepción IA, transferencia, departamento no disponible, varias llamadas, IA caída, registro y reinicio. Nada se marca PASS por existir un archivo de configuración.

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

## 🧑‍💼  Los 53 agentes por departamento

```mermaid
pie showData title 53 agentes por departamento
  "Recepción" : 1
  "Dirección" : 2
  "Ventas" : 5
  "Atención al cliente" : 5
  "Marketing" : 7
  "Redes sociales" : 1
  "Publicidad" : 1
  "Diseño y marca" : 1
  "Vídeo y audiovisual" : 1
  "Desarrollo" : 7
  "Web y soluciones digitales" : 1
  "Investigación" : 5
  "Administración" : 4
  "Recursos humanos" : 4
  "Finanzas" : 4
  "Operaciones" : 4
```

<details>
<summary><b>📋  Los 53 agentes por departamento</b></summary>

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

Total: 53 agentes. Maya (ext. 100) los transfiere con contexto.

</details>

<img src="docs/assets/franja-celeste.png" alt="" width="100%">

<details>
<summary><b>📞 Maya: la recepcionista de voz</b></summary>

```
Teléfono → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (streaming) → TTS → llamante
```

<img src="docs/assets/mascota.png" align="right" width="200" alt="Maya">

- **STT**: Whisper (nube Groq, respaldo local MLX / faster-whisper), detección automática ES/EN/DE.
- **Cerebro**: modelos en la nube con rotación y respaldo local en Ollama.
- **Voz**: Kokoro / voces del sistema; la primera frase sale en streaming.
- **Robustez**: filtro de zumbidos, fin de turno, caché caliente del modelo.
- Maya conoce la web (islandcrew.es) y explica cómo subir el CV.

</details>

<details>
<summary><b>🚀 Instalación desde el código</b></summary>

Abre **Terminal** y pega:

```bash
cd ~/callcenter/ISLAND_CREW_AI_OFFICE && bash scripts/install.sh
```

- Voz (opcional): `bash scripts/install_voice.sh`
- Centralita: `bash scripts/install_telephony.sh` — ver `docs/TELEFONIA.md`

</details>

<details>
<summary><b>🖥️ Uso diario</b></summary>

Doble clic en el icono **Island Crew IA CALL CENTER SOFTWARE AND HARDWARE**. Al cerrar la ventana, la oficina se apaga de forma ordenada.

| Acción | Comando |
|---|---|
| Arrancar (con ventana) | `scripts/start.sh` |
| Servicio 24/7 | `scripts/start.sh --sin-ventana` |
| Apagar | `scripts/stop.sh` |
| Estado / salud | `scripts/status.sh` |
| Copia de seguridad | `scripts/backup.sh` |
| Pruebas automáticas | `scripts/test.sh` |
| Pruebas reales de la centralita | `scripts/test_telephony.sh` |

Dirección local: `http://127.0.0.1:8765` (solo accesible desde este equipo).

</details>

<details>
<summary><b>📦 Qué hay dentro</b></summary>

- **Sede**: estado real de tareas, agentes, llamadas y salud.
- **CEO / Orquestador**: objetivos por departamento con dependencias e informe final.
- **Agentes y Departamentos**: plantilla editable, herramientas y permisos.
- **Tareas y Proyectos**: tablero, hitos, aprobaciones y memoria.
- **Chat interno** con la empresa, la CEO, un departamento o un agente.
- **Conocimiento**: PDF/DOCX/TXT/MD con búsqueda y citas.
- **Memoria** por empresa, agente, cliente y proyecto.
- **Automatizaciones** e informes diarios/semanales.
- **Seguridad**: parada de emergencia, límites, permisos y auditoría.

</details>

<a id="a-status"></a>

<details>
<summary><b>🧭 Limitaciones honestas</b></summary>

- Las llamadas desde teléfonos externos requieren un operador SIP de pago y un número (ver `docs/TELEFONIA.md`); no está configurado.
- El alemán solo se probó con voces sintéticas.
- Maya aún no envía emails ni agenda citas.
- El instalador de Windows no está probado en un PC real; en Windows no hay centralita.
- Revisión legal pendiente de un componente de voz (espeak-ng, GPL-3.0) antes de distribuir comercialmente.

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

<img src="docs/assets/mascota.png" width="150" alt="Island Crew">

<sub>Tu isla. Tu oficina. Tu crew.</sub>

</div>
