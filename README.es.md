<div align="center">

<p><a href="README.md"><img src="https://img.shields.io/badge/%F0%9F%87%AC%F0%9F%87%A7%20English-161B22?style=for-the-badge&labelColor=07132D" alt="English"></a> <a href="README.es.md"><img src="https://img.shields.io/badge/%F0%9F%87%AA%F0%9F%87%B8%20Espa%C3%B1ol-00D9FF?style=for-the-badge&labelColor=07132D" alt="Español"></a> <a href="README.de.md"><img src="https://img.shields.io/badge/%F0%9F%87%A9%F0%9F%87%AA%20Deutsch-161B22?style=for-the-badge&labelColor=07132D" alt="Deutsch"></a> <a href="README.pt.md"><img src="https://img.shields.io/badge/%F0%9F%87%B5%F0%9F%87%B9%20Portugu%C3%AAs-161B22?style=for-the-badge&labelColor=07132D" alt="Português"></a> <a href="README.zh.md"><img src="https://img.shields.io/badge/%F0%9F%87%A8%F0%9F%87%B3%20%E4%B8%AD%E6%96%87-161B22?style=for-the-badge&labelColor=07132D" alt="中文"></a> <a href="README.pl.md"><img src="https://img.shields.io/badge/%F0%9F%87%B5%F0%9F%87%B1%20Polski-161B22?style=for-the-badge&labelColor=07132D" alt="Polski"></a> <a href="README.ru.md"><img src="https://img.shields.io/badge/%F0%9F%87%B7%F0%9F%87%BA%20%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-161B22?style=for-the-badge&labelColor=07132D" alt="Русский"></a></p>

<img src="docs/assets/ui/hero-es.svg" alt="ISLAND CREW AI CALL CENTER" width="100%">
<!-- contador:inicio -->
<p align="center"><img src="https://komarev.com/ghpvc/?username=MAXIMILIANOGROSS-island-crew-ai-office&label=%F0%9F%91%81%20VISITAS&color=00d4ff&style=for-the-badge" alt="VISITAS"></p>
<!-- contador:fin -->

<a href="#a-what"><img src="docs/assets/ui/nav-es-what.svg" alt="QUÉ ES" height="44"></a> <a href="#a-feat"><img src="docs/assets/ui/nav-es-features.svg" alt="FUNCIONES" height="44"></a> <a href="#a-shots"><img src="docs/assets/ui/nav-es-shots.svg" alt="CAPTURAS" height="44"></a> <a href="#a-dl"><img src="docs/assets/ui/nav-es-download.svg" alt="DESCARGA" height="44"></a> <a href="#a-pbx"><img src="docs/assets/ui/nav-es-arch.svg" alt="ARQUITECTURA" height="44"></a> <a href="#a-hw"><img src="docs/assets/ui/nav-es-hardware.svg" alt="HARDWARE" height="44"></a>

<h3>Tu oficina virtual de IA y centralita telefónica con recepcionista de voz — en tu propio Mac.</h3>

<img src="docs/assets/banner-es.jpg" alt="Island Crew" width="100%">

<sub>Imagen promocional conceptual: pantallas y cifras ilustrativas.</sub>

<a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg"><img src="https://img.shields.io/badge/Descargar%20para%20Mac-Apple%20silicon-00D9FF?style=for-the-badge&labelColor=07132D&logo=apple&logoColor=white" alt="Descargar para Mac"></a>&nbsp;<a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe"><img src="https://img.shields.io/badge/Descargar%20para%20Windows-10%20%2F%2011-873DFF?style=for-the-badge&labelColor=07132D" alt="Descargar para Windows"></a>

<img src="docs/assets/ui/ticker-es.svg" alt="status" width="100%">
<img src="docs/assets/ui/pulse.svg" alt="" width="100%">

</div>

<a id="a-what"></a>

<img src="docs/assets/ui/section-es-1.svg" alt="QUÉ ES" width="100%">

## ✨ Qué es

**Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** es un software que convierte tu ordenador en una **oficina virtual con inteligencia artificial** y en una **centralita telefónica con recepcionista de voz**. Una CEO IA y un orquestador reciben tus instrucciones y las reparten entre **16 departamentos y 53 agentes**; los agentes trabajan, se piden ayuda, sus entregables se verifican y todo queda registrado. Además, **Maya** (extensión 100) atiende las llamadas, entiende lo que necesita quien llama y lo pasa al especialista adecuado.

- 🏢 **Oficina completa**: CEO, orquestador, tareas, proyectos, memoria y conocimiento.
- 📞 **Centralita real** (Asterisk) con softphone y agentes de voz con transferencias.
- 🔒 **Local y privada**: los datos viven en tu equipo; parada de emergencia y auditoría.
- 🗣️ **Voz en español, inglés y alemán** con respuesta en streaming.
- 💶 **Software gratuito**: la nube usa planes gratuitos con límites.

<img src="docs/assets/ui/stats-es.svg" alt="stats" width="100%">

<div align="center"><img src="docs/assets/equipo.jpg" alt="Island Crew" width="100%"></div>

<a id="a-how"></a>

<img src="docs/assets/ui/section-es-2.svg" alt="CÓMO FLUYE UNA LLAMADA" width="100%">

## 🧭 Cómo fluye una llamada

<img src="docs/assets/ui/pipeline-es.svg" alt="pipeline" width="100%">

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

<a id="a-feat"></a>

<img src="docs/assets/ui/section-es-3.svg" alt="FUNCIONES Y ESTADO" width="100%">

## ⚡ Funciones y estado

<table>
<tr><td width="50%"><img src="docs/assets/ui/feature-es-1.svg" width="100%"></td><td width="50%"><img src="docs/assets/ui/feature-es-2.svg" width="100%"></td></tr>
<tr><td width="50%"><img src="docs/assets/ui/feature-es-3.svg" width="100%"></td><td width="50%"><img src="docs/assets/ui/feature-es-4.svg" width="100%"></td></tr>
<tr><td width="50%"><img src="docs/assets/ui/feature-es-5.svg" width="100%"></td><td width="50%"><img src="docs/assets/ui/feature-es-6.svg" width="100%"></td></tr>
</table>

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
  style n0 fill:#0B1B3F,color:#fff,stroke:#2BFF88
  style n1 fill:#0B1B3F,color:#fff,stroke:#00D9FF
  style n2 fill:#0B1B3F,color:#fff,stroke:#873DFF
  style n3 fill:#0B1B3F,color:#fff,stroke:#FFB52E
```

<a id="a-shots"></a>

<img src="docs/assets/ui/section-es-4.svg" alt="CAPTURAS" width="100%">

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

<table>
<tr><td width="50%"><img src="docs/assets/diseno-centralita-1.jpg" alt="Centralita: conversación con la cabra, estado de la oficina y acciones rápidas"><br><sub><b>Centralita: conversación con la cabra, estado de la oficina y acciones rápidas</b></sub></td><td width="50%"><img src="docs/assets/diseno-centralita-2.jpg" alt="Vista de conversación en curso"><br><sub><b>Vista de conversación en curso</b></sub></td></tr>
</table>

<div align="center"><img src="docs/assets/video.webp" alt="ISLAND CREW AI CALL CENTER" width="100%"></div>

<!-- crew:inicio -->

## 🐐 La Crew

<p align="center"><i>Las cabras de Island Crew, en la barra</i></p>

<table>
<tr><td width="33%" align="center"><img src="docs/assets/crew/cabra-curriculums.jpg" alt="Revisando currículums" width="100%"><br><sub><b>Revisando currículums</b></sub></td><td width="33%" align="center"><img src="docs/assets/crew/cabra-presenta.jpg" alt="Te presenta Island Crew" width="100%"><br><sub><b>Te presenta Island Crew</b></sub></td><td width="33%" align="center"><img src="docs/assets/crew/cabra-encargada.jpg" alt="La encargada del local" width="100%"><br><sub><b>La encargada del local</b></sub></td></tr>
</table>

<!-- crew:fin -->


<a id="a-dl"></a>

<img src="docs/assets/ui/section-es-5.svg" alt="DESCARGA" width="100%">

## ⬇️ Descargas

<p align="center"><a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg"><img src="https://img.shields.io/badge/Descargar%20para%20Mac-Apple%20silicon-00D9FF?style=for-the-badge&labelColor=07132D&logo=apple&logoColor=white"></a>&nbsp;<a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe"><img src="https://img.shields.io/badge/Descargar%20para%20Windows-10%20%2F%2011-873DFF?style=for-the-badge&labelColor=07132D"></a></p>

<img src="docs/assets/promo-centralita.jpg" alt="Island Crew Centralita" width="100%">

Versión **1.3.0**. El repositorio es privado: necesitas acceso para descargar.

| | |
|---|---|
| 🍎 **Mac (chip Apple)** | [Island-Crew-IA-Call-Center-1.3.0.dmg](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg) |
| 🪟 **Windows 10/11** | [Island-Crew-IA-Call-Center-Setup-1.3.0.exe](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe) |
| 🔐 SHA-256 | [SHA256.txt](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/SHA256.txt) |

[➡️ Releases / v1.3.0](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/tag/v1.3.0)

> ⚠️ **Windows está sin probar en un PC real** y no incluye la centralita. Los instaladores no están firmados: macOS y Windows pueden avisar de «desarrollador no verificado».

<a id="a-pbx"></a>

<img src="docs/assets/ui/section-es-6.svg" alt="ARQUITECTURA" width="100%">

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

<details>
<summary><b>☎️ Plan de numeración</b></summary>

| Ext. | Destino |
|---|---|
| 100 | Recepción (Maya) |
| 101 | Dirección |
| 200–950 | Departamentos |
| 0 | Una persona (softphone del propietario) |
| 1001–1099 | Softphones |
| *97 | Buzón de voz |

</details>

<details>
<summary><b>🔀 Qué puede hacer un agente en una llamada</b></summary>

- Transferir a otro agente IA con un resumen.
- Consultar a otro especialista sin transferir (máx. 3 por llamada).
- Pasar a una persona real si su softphone está conectado y en horario.
- Crear un brief con lo que dijo el cliente; lo desconocido queda «pendiente».
- Convertir lo no atendido en una tarea de seguimiento al colgar.
- Si el departamento no está disponible: toma mensaje y pide devolución.

`scripts/test_telephony.sh` ejecuta pruebas reales (A–I): registro SIP, llamada interna, recepción IA, transferencia, departamento no disponible, varias llamadas, IA caída, registro y reinicio. Nada se marca PASS por existir un archivo de configuración.

</details>

<details>
<summary><b>📞 Maya: la recepcionista de voz</b></summary>

```
Teléfono → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (streaming) → TTS → llamante
```

<img src="docs/assets/mascota.png" align="right" width="180" alt="Maya">

- **STT**: Whisper (nube Groq, respaldo local MLX / faster-whisper), detección automática ES/EN/DE.
- **Cerebro**: modelos en la nube con rotación y respaldo local en Ollama.
- **Voz**: Kokoro / voces del sistema; la primera frase sale en streaming.
- **Robustez**: filtro de zumbidos, fin de turno, caché caliente del modelo.
- Maya conoce la web (islandcrew.es) y explica cómo subir el CV.

</details>

<img src="docs/assets/ui/agents-es.svg" alt="53 agentes por departamento" width="100%">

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


<img src="docs/assets/ui/section-es-7.svg" alt="TECNOLOGÍA" width="100%">

## 🛠️ Tecnología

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

<img src="docs/assets/ui/section-es-8.svg" alt="HARDWARE" width="100%">

## 🔌 Próximamente: el hardware

<p align="center"><img src="https://img.shields.io/badge/PR%C3%93XIMAMENTE-v2-FFB52E?style=for-the-badge&labelColor=07132D" alt="PRÓXIMAMENTE"></p>

Estamos diseñando una **caja Island Crew AI Call Center**: un equipo dedicado, siempre encendido, que lleva la centralita y a Maya sin depender de tu ordenador, con entrada para **SIM y SIP** para recibir llamadas de teléfonos externos. Está en **fase de diseño**: la imagen es un concepto, todavía no hay unidades ni precio.

<div align="center">

<img src="docs/assets/hardware.jpg" alt="Island Crew hardware" width="100%">

<sub>Concepto del hardware Island Crew (no es un producto disponible).</sub>

</div>

<a id="a-status"></a>

<img src="docs/assets/ui/section-es-9.svg" alt="USO Y DOCUMENTACIÓN" width="100%">

## 🧰 Uso y documentación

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


<img src="docs/assets/ui/pulse.svg" alt="" width="100%">

<div align="center">

<img src="docs/assets/mascota.png" width="150" alt="Island Crew">

<sub><i>Tu isla. Tu oficina. Tu crew.</i></sub>

Creado por **[Maximiliano Olmos Sánchez](https://www.linkedin.com/in/maximiliano-olmos-sanchez/)** para Island Crew Marketing<br>
© 2026 [Maximiliano Olmos Sánchez](https://www.linkedin.com/in/maximiliano-olmos-sanchez/) para Island Crew Marketing · Todos los derechos reservados.<br>
**hola@islandcrew.es** · <b>Hecho en Canarias 🌴</b>

</div>
