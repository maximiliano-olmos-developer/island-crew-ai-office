# Telefonía: evaluación y decisión

## Lo que funciona hoy (coste 0 €)

- Extensiones internas 100 (Recepción), 101 (Dirección), 200 Ventas, 300 Atención al cliente, 400 Marketing, 500 Desarrollo, 600 Investigación, 700 Administración, 800 RR. HH., 900 Finanzas, 950 Operaciones.
- Llamadas desde la **Centralita** de la app: en modo texto o en modo voz (micrófono del Mac → faster-whisper → IA local → voz de macOS por los altavoces).
- Recepción entiende la intención, transfiere al departamento correcto **pasándole el contexto** (el agente receptor no vuelve a preguntar), crea tareas o toma mensajes si nadie está disponible, y nunca deja la llamada muda: si la IA falla responde con un mensaje de cortesía y crea una tarea.
- Barge-in: al empezar a hablar se corta la voz del agente. Detección de silencio y tiempo máximo de escucha.
- Historial, transcripciones (`data/calls/`), transferencias y eventos en tiempo real.

## Evaluación de bases externas

| Opción | Resultado |
|---|---|
| **AVA – AI Voice Agent for Asterisk** (MIT) | Muy completa (Asterisk vía ARI con AudioSocket/RTP), pero se instala con Docker Compose y está optimizada para hosts Linux con Asterisk/FreePBX. En un Mac mini de 16 GB obligaría a Docker Desktop + una VM Linux. **No instalada.** Es el candidato si algún día se monta un servidor Linux con número público. |
| **Helix AI Virtual Receptionist** | No se ha podido verificar públicamente su arquitectura ni su licencia durante la construcción. **No instalada.** |
| **Asterisk** | Oficialmente para Linux; en macOS no tiene soporte nativo fiable. **No instalado.** |
| **Linphone** (softphone) | Útil solo con una centralita SIP. Queda para la fase SIP. |

## Siguiente paso opcional (fase SIP)

El módulo `backend/app/phone.py` expone `start / say / transfer / end`. Un conector SIP (Asterisk ARI en una VM Linux gratuita como UTM, o en otro equipo de la red) solo tiene que traducir audio ↔ esas funciones; el orquestador y los agentes no cambian.

Un **número público** requiere un operador SIP (tiene coste). No es necesario para usar la oficina.
