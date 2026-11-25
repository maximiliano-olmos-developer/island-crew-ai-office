<div align="center">

<img src="docs/assets/logo.png" alt="Island Crew AI Office" width="220">

# 🏝️ ISLAND CREW AI OFFICE

**Tu oficina virtual de IA y centralita telefónica con recepcionista de voz — corriendo en tu propio Mac.**

[![English](https://img.shields.io/badge/🇬🇧_English-CAMBIAR-555?style=for-the-badge)](README.md) [![Español](https://img.shields.io/badge/🇪🇸_Español-ACTIVO-c8102e?style=for-the-badge)](README.es.md)

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-local-003B57?logo=sqlite&logoColor=white)
![Asterisk](https://img.shields.io/badge/Asterisk-centralita-F68F1E)
![Ollama](https://img.shields.io/badge/Ollama-IA%20local-000000)
![Plataforma](https://img.shields.io/badge/macOS-Apple%20Silicon-lightgrey?logo=apple)
![Idiomas](https://img.shields.io/badge/voz-ES%20%7C%20EN%20%7C%20DE-success)

</div>

---

## ✨ ¿Qué es?

Una CEO IA y un orquestador reciben tus instrucciones, las reparten entre **16 departamentos y 53 agentes**, los agentes trabajan con IA, se piden ayuda entre ellos, sus entregables se verifican y todo queda registrado. Además incluye una **centralita Asterisk real** con **Maya**, una recepcionista de voz que atiende primero. **Cada uno de los 53 agentes tiene su propia extensión, personalidad y voz**; Maya solo es la puerta de entrada.

<div align="center">

<img src="docs/assets/centralita.jpg" alt="Interfaz de Island Crew AI Office" width="900">

<sub>Imagen conceptual de la interfaz de la centralita. Las cifras mostradas son ilustrativas.</sub>

</div>

<div align="center">

<img src="docs/assets/equipo.jpg" alt="Equipo de agentes de Island Crew" width="900">

</div>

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
| 440 | 🎬 Vídeo | 1 |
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
- **Centralita**: extensiones 100–950, softphones SIP, agentes de voz IA, transferencias con contexto, colas, buzón y panel en vivo.
- **Conocimiento**: PDF/DOCX/TXT/MD con búsqueda y citas de fuentes.
- **Memoria**: por empresa, agente, cliente y proyecto, con detección de contradicciones.
- **Automatizaciones** e **informes** diarios/semanales.
- **Seguridad**: parada de emergencia, límites, permisos, aprobaciones y auditoría.

</details>

<details>
<summary><b>📞 Maya: la recepcionista de voz</b></summary>

<img src="docs/assets/mascota.png" align="right" width="260" alt="Maya / Island Crew">

Flujo de una llamada:

```
Teléfono → Asterisk → AudioSocket (PCM 8 kHz) → VAD → STT → LLM (streaming) → TTS → llamante
```

- **STT**: Whisper (nube Groq, con respaldo local MLX / faster-whisper), detección automática ES/EN/DE.
- **Cerebro**: modelos en la nube con rotación y respaldo local en Ollama.
- **Voz**: Kokoro / voces de macOS; primera frase en streaming para reducir la espera.
- **Robustez**: filtro de zumbidos, detección de fin de turno, caché caliente del modelo.
- Maya conoce la web (islandcrew.es) y explica el flujo para subir el CV.

</details>

<details>
<summary><b>🧭 Estado honesto y hoja de ruta</b></summary>

**Funciona:** la oficina, la centralita interna con softphone, Maya atendiendo llamadas internas en español e inglés.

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
