# AUDIT — Island Crew AI Office (2026-11-23)

Auditoría basada en el código real. Lo no probado en vivo se marca como tal.

## Qué existe (verificado en código)
- Backend FastAPI + SQLite (`backend/app/`): agentes (53, 14 departamentos con personalidad de cabra), tareas, eventos, CRM (`crm.py`: contactos, leads, bitácora, Excel), telefonía (`phone.py`, `pbx.py`, AudioSocket, Asterisk en Colima), voz (faster-whisper, Kokoro), LLM local (Ollama qwen2.5:7b).
- Frontend SPA vanilla-JS (`frontend/`): nav por grupos, vista Sede (KPIs), Centralita (pestañas Conversación, Bitácora, Llamantes y pedidos, Extensiones…), i18n ES/EN/DE.
- Tests: 42 pasan (`tests/`), 1 test que requiere Asterisk real se excluye.

## Qué NO está verificado
- Llamada real extremo a extremo con el código nuevo (CRM poblado desde llamada real, Excel abierto desde la app).
- Pestaña Conversación durante una llamada activa.
- Alertas de Colima/Asterisk ("limactl not found") vistas antes; estado posterior CONNECTED.
- Windows: no probado.
- Traducciones EN/DE: algunas débiles (generadas con modelo local + glosario).

## Huecos frente al plan "Project Elevation"
| Área | Estado |
|---|---|
| Crew Command (home) | **Hecho en esta fase** (`views4.js`), solo datos reales |
| Centralita 2.0 | Parcial (Conversación/Bitácora/Clientes) |
| Crew Brain / Orquestador | Existe vista `orquestador`; sin auditar a fondo |
| Opportunity Radar | No existe (los leads de `crm.py` son la base de datos) |
| Autopilot, Simulator, Memory, Pulse | No existen |
| Human Approval Center | No existe como tal |
| Identidades Business/Career + Vault | No existe (programa aparte: MAX-PROFESSIONAL-TWIN) |

## Riesgos
- Precios del catálogo son iniciales; deben validarse.
- Dependencia de permiso de micrófono de macOS atribuido a la app que lanza.
- Sin métricas de valor real aún: Crew Command muestra solo contadores reales.
