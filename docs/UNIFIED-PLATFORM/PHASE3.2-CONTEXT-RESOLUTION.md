# Fase 3.2 — Resolución de contexto, puerta de cierre y Maya (captación)

Estado: **VOZ NO LISTA PARA PRODUCCIÓN.** El cerebro conversacional está corregido y probado con texto y con voz *sintética*. No se ha hecho ninguna prueba con voz humana ni con una llamada SIP real.

## 1. Archivos cambiados
- `backend/app/convo.py` (copias: `convo.py.antes_ctx`, `convo.py.antes_maya`): respuesta corta ligada a la pregunta activa, horario, experiencia, cargo, rol declarado, reglas de Maya.
- `backend/app/voice.py` (copia `voice.py.antes_ctx`): `initial_prompt` de vocabulario local (Corralejo, Lajares…, hotel, camareros, números) para el reconocimiento de voz. Variable `ICO_STT_PROMPT`.
- `tests/test_audiosocket.py`: el test de «centralita desconectada» ya no depende del Mac (3 estados simulados).
- `tests/test_convo.py`: dos tests ajustados al comportamiento nuevo pedido (Maya ya no interroga; texto de «no aseguro vacante»).
- `tests/test_context_resolution.py` (nuevo, 8 tests).
- `scripts/voice_diag.py`, `scripts/voice_ctx_real.py`, `scripts/maya_worker_eval.py` (nuevos); datos en `docs/VOICE-INTELLIGENCE/*.json`.

## 2. Fallos corregidos (medidos antes/después)
| Fallo | Antes | Después |
|---|---|---|
| «Tres» tras «¿Cuántos camareros?» | se guardaba como «trabajador» | `camarero=3` |
| «Dos» tras «¿Cuántos cocineros?» | no se guardaba (la pregunta no se reconocía) | `cocinero=2`, sin tocar los camareros |
| «Por la mañana» / «mejor por la tarde» | no se guardaba o se confundía con «mañana = día siguiente» | `horario`, con historial `mañana→tarde` |
| «¿Qué tipo de negocio?» | se tomaba por pregunta de puestos | `negocio=hotel` |
| «No estoy seguro» (experiencia) | perdido | `experiencia=no seguro` |
| «5 años» / «Cinco años» | perdido | `5 años` |
| «Soy el director» / «Soy director de un hotel» | rol «unknown» | `cargo=director de hotel`, rol empleador |
| Cambio de tema (precio) | — | conserva lo recogido |

## 3. Tests
Batería completa tras los cambios: **149 pasan, 0 fallan, 0 omitidos, 0 excluidos**, 1 aviso de deprecación (no es un test).
- El test excluido antes (`test_pbx_status_reports_disconnected_without_asterisk`) ahora está dentro de la batería, con Asterisk simulado en tres estados: no instalado, instalado y apagado, conectado.
- Flaky: `test_ai_down_never_silent` falló una vez en una fase anterior y pasó al repetirlo; no ha fallado en las últimas ejecuciones. No lo doy por resuelto: sigue siendo sospechoso.

## 4. Voz real: qué se probó y qué no
Cadena medida: voz de macOS (`say`, 8 kHz) → faster-whisper → motor de contexto → Ollama real. **Es audio sintético, no humano.**
- 28 frases ×2 voces: nombre «Maximiliano» 18/18; error de palabras medio 8 % identidad, 3 % preguntas, 0 % intenciones, 25 % respuestas cortas.
- Segunda prueba con modelo real (14 turnos): 8/14 con el estado correcto. Fallos: «Corralejo» → «lejos» / «por alejo», «Tres» → vacío, «Un hotel» → «una del». Con el vocabulario añadido, en una prueba aparte de 8 palabras sueltas con 2 voces hubo 15/16 correctas («Un hotel» con la voz Mónica → «Una del»). **No se ha repetido la prueba completa de 14 turnos tras ese cambio.**
- Tiempos por etapa (sintético): STT ≈ 0,9 s por frase corta; cerebro 2,4–4,1 s hasta la respuesta de texto completa (Ollama qwen2.5:7b). Falta medir «fin de habla → primer audio» de extremo a extremo; el corte de turno por silencio añade 0,9 s fijos.
- Limitación: STT sigue forzado a español; inglés y alemán se transcriben mal (se vio en la prueba G). No se ha cambiado.
- Resultado honesto: la respuesta corta ya se asocia a la pregunta en estado; **en el modelo real a veces la respuesta del agente sigue preguntando algo no relacionado** («¿buscas trabajo o personal?»). No está resuelto del todo.

## 5. Maya — captación de trabajadores
Antes: para un trabajador, el motor pedía experiencia, zona, disponibilidad y alojamiento, y el modelo llegó a inventar «necesitamos cocineros en Corralejo y Canarias» (captura del propietario).
Ahora: sin preguntas de CV; un solo paso (registrarse y completar perfil y CV en la web); sin vacantes ni funciones inventadas; respuestas verificadas a las dudas típicas (gratis, cómo registrarse, sin CV, sin tiempo/internet, ya tengo trabajo, cómo funciona, hay trabajo); máximo una pregunta.
Prueba con el modelo real, texto, 13 escenarios / 17 turnos: >1 pregunta 0; piden datos de CV 0; inventan 0; con URL 17/17; mediana 4,8 s.
- Web: `islandcrew.es` (dominio confirmado por el propietario). **La ruta exacta del registro y el flujo real de creación de CV NO están verificados** (no se auditó la web); por eso Maya dice solo el dominio y «crea tu cuenta de trabajador», sin inventar botones.
- «Es gratis»: se apoya en la decisión del propietario de garantizar la gratuidad; conviene confirmarlo con la política vigente.
- Defectos que quedan: algún saludo con «¿Has visitado islandcrew.es?» (poco natural); en inglés/alemán el modelo no sigue la regla tan fielmente; «para empezar a recibir ofertas» sugiere ofertas. No se han medido embudo ni conversiones: no hay analítica enlazada.

## 6. Asterisk / SIP — procedimiento local (NO ejecutado)
Estado visto en pantalla: extensiones 1001, 1002 y 1003 «No registrado»; sin canales activos.
1. Estado del servicio: pantalla Centralita → «Canales activos en Asterisk»; o `GET /api/pbx/status?force=true` debe dar `CONNECTED` y `audiosocket: true`.
2. Registrar Linphone en 1001 con las credenciales de la pantalla de configuración de la centralita; el punto pasa a «Registrado» (verde).
3. Segundo cliente SIP (otro móvil o softphone) en 1002.
4. Llamar 1001→1002 y 1002→1001; comprobar audio en ambos sentidos.
5. Llamar a la extensión de Maya (100) desde 1001: comprobar que escucha, entiende, responde y habla.
6. Hablar encima de Maya: debe callarse (barge-in).
7. Colgar desde cada lado: la llamada debe cerrarse en la pantalla y en el registro.
8. Error: apagar Asterisk y comprobar que la pantalla lo avisa.
No se ha ejecutado ninguno de los pasos; no se han tocado credenciales externas ni números.
Número real (+34 613 191 271): es el móvil del propietario. Para recibir llamadas externas hace falta un proveedor SIP con número entrante (coste) y, si se quiere desviar el móvil, depende del operador. No se contrata ni se desvía nada hasta superar las pruebas locales.

## 7. Estado
| Elemento | Estado |
|---|---|
| Resolución de respuestas cortas, correcciones, rol (estado determinista) | VERIFIED (tests + modelo real en texto) |
| Respuesta del modelo coherente con la pregunta activa | PARTIALLY VERIFIED |
| Reconocimiento de voz de nombres/palabras sueltas (sintético) | PARTIALLY VERIFIED |
| Reconocimiento con voz humana | NOT VERIFIED |
| Inglés/alemán en audio | NOT VERIFIED (fallo conocido) |
| Maya captación de trabajadores (texto) | PARTIALLY VERIFIED |
| URL/flujo de registro y CV en la web | NOT VERIFIED |
| Test de Asterisk ausente/presente | VERIFIED (simulado) |
| Batería de tests | VERIFIED: 149 pasan, 0 omitidos |
| Registro 1001/1002, llamada, audio, barge-in, colgar | NOT VERIFIED |
| Llamada externa por número real | NOT VERIFIED |
| Latencia fin de habla → primer audio | NOT VERIFIED |

## 8. Siguiente paso del propietario
Registrar Linphone en la extensión 1001 y llamar a Maya con su voz; decirme qué pasa. Antes, abrir islandcrew.es, comprobar el camino de registro de trabajador y confirmar que es gratis.
