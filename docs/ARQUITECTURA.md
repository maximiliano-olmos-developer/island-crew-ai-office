# Arquitectura

```mermaid
flowchart LR
  subgraph Mac["Mac mini (local, 127.0.0.1)"]
    W["Ventana nativa<br/>pywebview + WebKit"] -- REST + WebSocket --> API
    subgraph API["FastAPI · backend/app"]
      MAIN[main.py<br/>API, auth, límites] --> ENG[engine.py<br/>Motor de tareas · Orquestador · Bus de mensajes · Chat]
      ENG --> AG[agents.py<br/>Registro, herramientas, permisos, prompts]
      ENG --> KN[knowledge.py<br/>Documentos FTS5 + embeddings · Memoria]
      MAIN --> PH[phone.py<br/>Centralita, transferencias]
      PH --> VO[voice.py<br/>faster-whisper · say · micrófono]
      MAIN --> AU[automations.py<br/>Programador nativo + eventos]
      MAIN --> SY[system.py<br/>Monitor · Copias]
      ENG & PH & AU --> EV[events.py<br/>Tiempo real + auditoría]
    end
    ENG -- HTTP --> OL["Ollama<br/>qwen2.5:3b compartido"]
    API --> DB[("SQLite<br/>data/office.db")]
  end
```

## Decisiones (y por qué)

| Decisión | Motivo |
|---|---|
| SQLite (una sola base) en lugar de PostgreSQL | Cero servicios extra, copias atómicas con la API de backup, suficiente para una oficina local. Incluye FTS5 para búsqueda. |
| Orquestador propio en lugar de LangGraph/CrewAI | Flujo determinista y auditable (plan → subtareas con dependencias → verificación → informe) sin frameworks solapados. |
| Interfaz sin compilación (JS nativo) en lugar de React+Vite | Nada que compilar en tu Mac, menos dependencias, misma funcionalidad. Se sirve desde la API y se abre en ventana propia. |
| Programador nativo en lugar de n8n | Sin otro servidor Node; las automatizaciones crean tareas reales en el mismo motor. |
| Un modelo de 3B compartido, 2 trabajos en paralelo | Mac mini M4 de 16 GB: respuesta fluida sin agotar la memoria. Cambiable en Modelos IA. |
| Sin Docker | No hace falta y Docker Desktop consume RAM y disco. |
| Telefonía en la propia app (ver TELEFONIA.md) | Asterisk/AVA están pensados para Linux/Docker; la lógica de recepción y transferencias es un módulo sustituible. |

## Flujo de una tarea

`Tú (Tareas/Chat/Proyecto) → API valida y autentica → engine.create_task (BD) → trabajador elige por prioridad y dependencias → agente (contexto: dependencias, respuestas de otros departamentos, documentos, memoria) → JSON estructurado → si pide ayuda: subtarea + mensaje REQUEST → al volver la respuesta continúa → entregable → verificación por el jefe del departamento → (aprobación humana si hay acción sensible) → COMPLETADA, archivo .md, mensajes RESULT, memoria, evento en tiempo real.`

## Protecciones anti-caos

Profundidad de delegación, tareas máximas por proyecto, mensajes máximos por tarea, reintentos limitados, detección de duplicados, dependencias solo hacia pasos anteriores (sin ciclos), tiempo máximo por llamada a la IA, concurrencia global y por agente, parada de emergencia, recuperación tras reinicio.

## Estados

Tareas: INBOX, PENDING, ASSIGNED, IN_PROGRESS, WAITING, BLOCKED, REVIEW, APPROVAL_REQUIRED, COMPLETED, FAILED, CANCELLED.
Agentes: IDLE, THINKING, WORKING, COMMUNICATING, ON_CALL, REVIEWING, WAITING, ERROR, OFFLINE (reflejan el trabajo real del motor).
Mensajes: REQUEST, RESPONSE, DELEGATION, STATUS_UPDATE, BLOCKER, RESULT, REVIEW, APPROVAL_REQUEST, APPROVAL, ERROR.
