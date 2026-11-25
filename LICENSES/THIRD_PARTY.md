# Componentes de terceros (todos gratuitos)

| Componente | Uso | Licencia |
|---|---|---|
| FastAPI, Starlette, Pydantic | API | MIT |
| Uvicorn, websockets, httpx | Servidor y tiempo real | BSD-3 |
| psutil | Monitor del sistema | BSD-3 |
| pypdf | Lectura de PDF | BSD-3 |
| python-multipart | Subida de archivos | Apache-2.0 |
| pywebview | Ventana nativa de macOS | BSD-3 |
| SQLite (con FTS5) | Base de datos | Dominio público |
| Ollama | IA local | MIT |
| Qwen2.5 3B (modelo) | Cerebro por defecto | Licencia Qwen (uso comercial permitido bajo sus condiciones) |
| nomic-embed-text (opcional) | Búsqueda semántica | Apache-2.0 |
| faster-whisper (opcional) | Reconocimiento de voz | MIT |
| sounddevice (opcional) | Micrófono | MIT |
| Voces de macOS (`say`) | Síntesis de voz | Incluidas en macOS |

El código de ISLAND CREW AI OFFICE es propiedad de Maximiliano Olmos Sánchez para Island Crew Marketing.

## Voces neuronales (v1.2)

| Componente | Licencia | Notas |
|---|---|---|
| Kokoro-82M (pesos del modelo y voces) | Apache-2.0 | Se descarga desde la publicación oficial en el ordenador del usuario (`scripts/install_voices.sh`). |
| kokoro-onnx | MIT | Librería Python. |
| onnxruntime | MIT | |
| espeak-ng (vía espeakng-loader / phonemizer-fork) | GPL-3.0 | Dependencia de fonetización de kokoro-onnx. **Revisión legal pendiente antes de cualquier distribución comercial** (misma política que en la suite: se instala en el equipo del cliente desde su origen oficial, no se empaqueta). |

No se usa Piper (su versión actual es GPL-3.0) ni modelos de clonación de voz de personas reales.
