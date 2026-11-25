# Estado del proyecto · v1.1.0 (20-11-2026)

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

## v1.1 — Centralita IA real
- Asterisk 20 (Alpine) en VM Colima, PJSIP, plan de marcación 100–950/0/10xx/*97, colas por departamento con alternativa IA, buzón, grabación opcional, gancho de colgado.
- Puente AudioSocket propio: VAD, barge-in, DTMF (0 = persona), silencios, duración máxima, faster-whisper, Ollama, voces de macOS, métricas de latencia por turno.
- Transferencias reales (Asterisk vuelve a enrutar la llamada viva) con contexto; cola de espera cuando se supera el límite de llamadas IA; devoluciones con estados.
- Panel en vivo con datos reales de Asterisk (o DESCONECTADA), historial con filtros y ficha, softphones, pruebas A–I y ajustes de privacidad.
- Pruebas automáticas: 28 (incluido el protocolo AudioSocket por TCP real: transferencia, concurrencia aislada, DTMF, IA caída, rechazo).

## Telefonía: resultados en el Mac
- Pendiente de ejecutar `scripts/install_telephony.sh` y la batería A–I en el Mac (no se puede ejecutar Asterisk ni macOS en el entorno de construcción). Resultados en `docs/TELEFONIA_RESULTADOS.txt`.
- Número público: no incluido (requiere operador de pago).

## 2026-11-23 · Escucha, velocidad, perfiles y CRM
- Modelo de conversación qwen2.5:7b (T5); filtro anti-repetición; turno de voz con JSON mínimo y 110 tokens máx.; fin de frase a 0,7 s.
- 53 agentes con perfil de llamada + estrategia de venta común (`crm.sales_playbook`, catálogo editable en ajuste `catalog_json`; solo la web base «desde 249 €» tiene precio, el resto a propuesta).
- CRM (`backend/app/crm.py`): reconoce el número, saluda por el nombre, guarda llamantes y pedidos; pestañas Bitácora y «Llamantes y pedidos» en Centralita; Excel `data/exports/Island_Crew_Llamadas.xlsx` se actualiza tras cada llamada (botón Abrir/Descargar).
- Pendiente: cerrar lista de servicios y precios; probar en llamada real con el iPhone tras reiniciar la app.

## 2026-11-23 · Imagen y traducción
- Icono nuevo (cabra) en las apps de Escritorio y ~/Applications; tema oscuro azul/neón (`frontend/theme.css`); avatares: las 14 cabras por departamento (`frontend/assets/agents/`), cabra grande en Centralita.
- Selector de idioma ES/EN/DE arriba (`frontend/i18n.js` + `frontend/i18n/{en,de}.json`; glosario revisado a mano en la fusión; el resto traducido con el modelo local, sin coste). Añadir `?lang=en` a la URL fuerza el idioma.
- Catálogo/packs comerciales (AI Office 299–2.499 €, Carta Viva, Cabra Social, Ads, Cabra Beat, CRM, Automation; packs Starter/Business/Pro/Enterprise) en `crm.py`: son precios INICIALES a validar, sin IVA.
- Personalidades de las 14 cabras añadidas a `call_prompt` de las 53 agentes.
