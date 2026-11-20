# Estado del proyecto · v1.0.0 (20-11-2026)

## Hecho y verificado (pruebas ejecutadas)
- Backend FastAPI + SQLite con migraciones, autenticación por clave privada, límite de peticiones, auditoría.
- Organigrama: 11 departamentos, 48 agentes configurables (versión de configuración, herramientas, memoria, límites).
- Motor de tareas con dependencias, prioridades, concurrencia, reintentos, verificación por revisor, aprobaciones humanas, cancelación en cascada, reasignación y recuperación tras reinicio.
- Orquestador: plan multidepartamento → subtareas con dependencias → mensajes DELEGATION/REQUEST/RESPONSE/RESULT → informe final de la CEO.
- Chat interno (empresa, CEO, departamentos, agentes), proyectos con cronograma e informe, conocimiento con fuentes, memoria con conflictos y caducidad.
- Centralita con transferencia contextual y fallback; voz local opcional (faster-whisper + say).
- Automatizaciones nativas y propuestas de mejora con aprobación; parada de emergencia real; copias y restauración.
- Interfaz de escritorio completa (19 pantallas) con tiempo real por WebSocket.
- Pruebas: `tests/test_e2e.py` (19 pruebas, incluidos los 7 recorridos E2E) y `tests/ui_check.py` (Playwright: todas las pantallas + tarea, chat y llamada desde la interfaz).

## Pendiente de verificar en el Mac real
- Ejecución con el modelo real `qwen2.5:3b` (las pruebas automáticas usan una IA de pruebas determinista; en el entorno de construcción no había acceso al registro de modelos de Ollama).
- Ventana nativa (pywebview) e icono .app; micrófono y voces de macOS.

## No incluido (decisión)
- Asterisk/SIP real y número público: ver `docs/TELEFONIA.md`.
