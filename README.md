# ISLAND CREW AI OFFICE

Oficina virtual de IA que funciona **en tu Mac, sin suscripciones ni claves de pago**. Una CEO IA y un orquestador reciben tus instrucciones, las reparten entre 11 departamentos (48 agentes), los agentes trabajan con una IA local, se piden ayuda entre ellos, sus entregables se verifican y todo queda registrado.

## Instalación (una sola vez)

Abre **Terminal** y pega:

```bash
cd ~/callcenter/ISLAND_CREW_AI_OFFICE && bash scripts/install.sh
```

El instalador: revisa tu Mac (guarda el informe en `docs/HARDWARE.md`), crea un entorno Python aislado dentro de la carpeta, instala Ollama si no lo tienes (gratis, sin sudo), descarga el modelo `qwen2.5:3b` (≈ 1,9 GB; va al disco **T5** si está conectado) y crea la aplicación **Island Crew AI Office** en Aplicaciones con acceso directo en el Escritorio.

Voz de viva voz (opcional): `bash scripts/install_voice.sh`

**Centralita telefónica real (Asterisk):** `bash scripts/install_telephony.sh` — ver `docs/TELEFONIA.md`.

## Uso diario

**Doble clic en el icono «Island Crew AI Office».** Arranca la IA local, la oficina y abre su propia ventana. Al cerrar la ventana, la oficina se apaga de forma ordenada.

| Acción | Comando |
|---|---|
| Arrancar (con ventana) | `scripts/start.sh` |
| Arrancar como servicio 24/7 (sin ventana) | `scripts/start.sh --sin-ventana` |
| Apagar | `scripts/stop.sh` (añade `--ia` para apagar también Ollama) |
| Estado / salud | `scripts/status.sh` |
| Copia de seguridad | `scripts/backup.sh` |
| Restaurar (pide escribir RESTAURAR) | `scripts/restore.sh <nombre>` |
| Pruebas automáticas | `scripts/test.sh` |
| Pruebas reales de la centralita (A–I) | `scripts/test_telephony.sh` |
| Apagar también la centralita | `scripts/stop.sh --centralita` |

- Dirección local (solo accesible desde este Mac): `http://127.0.0.1:8765` (requiere la clave privada de `data/owner.token`; el icono la usa automáticamente).
- Datos: `data/office.db` (SQLite), entregables en `data/deliverables/`, documentos en `data/knowledge/`, transcripciones en `data/calls/`.
- Copias: `data/backups/` o, si el T5 está conectado, `/Volumes/<T5>/IslandCrew/AI_OFFICE_backups/`.

## Qué hay dentro

- **Sede**: estado real (tareas, agentes, llamadas, aprobaciones, salud) y actividad en directo.
- **CEO / Orquestador**: das objetivos; se planifican en pasos por departamento con dependencias; al final la CEO redacta el informe.
- **Agentes / Departamentos / Oficina virtual**: plantilla editable (crear, editar con versión, clonar, pausar, desactivar, borrar con confirmación), herramientas y permisos por agente, estados reales.
- **Tareas**: tablero por estados, creación con validación, reasignación, cancelación, reintento, verificación, aprobaciones (al aprobar aparece la siguiente).
- **Proyectos**: objetivo, hitos, cronograma, mensajes entre departamentos, memoria e informe final.
- **Chat interno**: con la empresa (@Departamento), la CEO, un departamento o un agente concreto.
- **Centralita**: Asterisk real con extensiones 100–950, softphones SIP, agentes de voz IA (AudioSocket + Whisper + Ollama + voces de macOS), transferencias en vivo con contexto, colas, buzón, devoluciones, grabación opcional, panel en vivo y pruebas A–I.
- **Conocimiento**: PDF/DOCX/TXT/MD, búsqueda (y semántica real si instalas `nomic-embed-text`), permisos por departamento, versiones; los agentes citan las fuentes.
- **Memoria**: empresa, departamento, agente, cliente, proyecto y tarea; detección de contradicciones; caducidad; revisable y borrable.
- **Automatizaciones**: briefing, informes diario y semanal, alertas de bloqueos y errores, salud, copias, limpieza de memoria, análisis de rendimiento con propuestas de mejora que tú apruebas.
- **Seguridad**: parada de emergencia real, límites anti-caos, matriz de permisos, cola de aprobaciones y auditoría.
- **Modelos IA, Monitor, Analítica, Registro, Copias, Ajustes**.

Documentación: `docs/ARQUITECTURA.md`, `docs/GUIA.md`, `docs/TELEFONIA.md`, estado del proyecto en `ESTADO.md`.

Costes: software 0 €. Solo la electricidad del Mac. Un número de teléfono público (SIP externo) tendría coste del operador y no es necesario.
