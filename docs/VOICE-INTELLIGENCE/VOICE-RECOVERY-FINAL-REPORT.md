# Informe de recuperación de voz — Maya (medido, 24-nov-2026)

## Estado: PARCIALMENTE VERIFICADO
Verificado con Ollama real y prompt real (`scripts/call_stage_probe.py`). NO verificado: llamada telefónica real tras estos cambios (la app aún no se ha reiniciado con el código nuevo).

## Latencia medida (qwen2.5:7b, M4 16 GB, 5 turnos)
| Etapa | Antes | Después |
|---|---|---|
| Lectura del prompt (turnos en caliente) | 0,3–2,1 s (mediana ≈2,0 s) | 0,3–0,9 s |
| Generación (≈21 tok/s, 40–55 tokens) | 1,4–2,6 s | 1,3–2,5 s (sin cambio) |
| Total LLM por turno (mediana) | 3,8–4,3 s | 2,6 s |
| Primer turno en frío | 19,6 s (17,6 s leyendo prompt) | pendiente de medir tras reinicio (precalentamiento ya añadido) |
Llamadas reales previas (BD): LLM 2,7–7,2 s; STT 1,0–1,5 s (hasta 3,7 s en frío); TTS primera frase 0,3–1 s.
Modelo 3b: 2,3 s de mediana pero responde peor (inventa «te guío paso a paso»): descartado.
Objetivo 1–1,5 s NO alcanzado: STT (≈1,2 s) + silencio de fin de turno (0,9 s) + LLM por sí solos ya lo superan.

## Cambios
1. `phone.py`: en voz (VOICE/SIP) el prompt omite el playbook de ventas (−1.526 caracteres; 2.719→2.243 tokens).
2. `convo.py`/`phone.py`: reglas fijas de trabajador al principio del bloque y estado/documentos al final → mejor reutilización de caché.
3. `convo.py`: registro determinista para «consulta sobre una persona» (empresa que busca a Maximiliano): recuerda puesto, lugar, empresa y teléfono, una sola pregunta por turno, no repregunta, se despide con «gracias/adiós».
4. `convo.py`: Maya no promete «le avisaré» (no verificado) → «Lo dejo anotado».
5. Tests: +2 (154 pasan, 23 s). Corregido aislamiento: `conftest.py` ya no desactiva el motor (regresión mía que rompía 8 E2E) y restaura el bucle de eventos entre tests.

## Limitaciones conocidas
- Generación de 7B ≈ 2 s por turno: solo baja con frase más corta, streaming por frase (ya hecho) o modelo más rápido.
- Empresa que dice el puesto antes que su nombre: el modelo a veces dice «ya tengo toda la información» aunque falte la empresa.
- STT por micro del Mac vía Telefon: errores (no medido por palabra); inglés/alemán: STT forzado a español.
- Barge-in, silencio, cambio de idioma y 5 minutos de llamada: NO VERIFICADOS en llamada real.
- Que exista una tarea/callback real al colgar en «consulta sobre persona»: NO VERIFICADO.

---
# Diagnóstico de audio / eco (24-nov-2026) — CALL-2026-00066, 68, 69

## Hallazgos CONFIRMADOS con audio real capturado (CALL-00068)
- Ruta: Telefon (micro del Mac) → Asterisk → AudioSocket (PCM 8 kHz, frames 20 ms) → VAD por RMS → faster-whisper → LLM → TTS → AudioSocket → Telefon. NO hay AEC ni referencia de reproducción.
- Eco acústico real: correlación de envolvente salida→entrada +0,88 con ≈280 ms de retardo, acople ≈ −18 dB (0,12) (Telefon y altavoces en el mismo Mac).
- Los primeros ≈1,6 s de micrófono llegan en ráfaga (147 frames seguidos) y contienen el eco del saludo (hasta ≈1.050) → con el umbral fijo de 150 se creaba un falso turno 1 («Hola, ¿qué tal todos?»). El STT transcribió fielmente el eco: sin sesgo de prompt da lo mismo (voces sintéticas y audio real).
- La frase real del usuario quedaba en cola detrás del turno falso → respuesta 8–13 s tarde.
- Alucinación del STT: con audio casi en silencio devolvía el texto de initial_prompt («Tres, dos, cuatro», luego nombres de lugares). Sin prompt: vacío.
- Colgado: en 66, 68 y 69 cerró el lado de Telefon (causa 16); Maya/aplicación no colgaron.
- Los 13,6 s de CALL-00066: NO reproducidos; hipótesis = arranque en frío del modelo (primera petición ≈14 s medida en 69 durante el precalentamiento).

## Cambios
- `audiosocket.py`: umbral de voz con referencia de eco (`speech_threshold`): ECHO_GAIN 0,2, margen 1,8, ventana 1 s (todo lo reproducido durante los primeros 3 s); el ruido de fondo no se actualiza mientras Maya suena fuerte. No silencia el micro.
- `voice.py`: `initial_prompt` desactivado por defecto (variable ICO_STT_PROMPT para activarlo).
- Diagnóstico temporal (`data/DIAG_AUDIO` + `data/diag_audio_tmp`, borrado a las 3 h) y `audio_closed` ahora registra el motivo del cierre.
- Tests: 155 pasan (+1 que protege el umbral).

## Verificación en llamada real (CALL-00069, altavoces)
- Silencio tras el saludo: sin transcripción falsa (un segmento de ruido de 1,2 s dio texto vacío y se ignoró). VERIFICADO.
- «Hola, me escuchas?» reconocida correctamente; respuesta coherente. VERIFICADO.
- Interrupción: en un momento (≈18,2 s) la reproducción se detuvo en ≈150 ms, PERO el usuario informó que en otras interrupciones Maya siguió hablando. NO VERIFICADO / FALLO. Causa en el código: el barge-in cortaba solo el audio que sonaba; el turno seguía vivo y podía decir el resto o una respuesta obsoleta. Corregido con «época de conversación» (`Session.epoch`); pendiente de prueba real.
- Latencia percibida (fin de frase → primer audio): ≈3,5–4 s (silencio de fin de turno 0,9 + STT 0,9–1,0 + LLM primera frase ≈1,0 + TTS ≈0,6–0,9). Primer turno tras reinicio: más lenta (precalentamiento ≈14 s). NO alcanza 1–1,5 s.
## Pendiente / NO verificado
- «Espera, tengo una pregunta» a mitad de una frase larga (las respuestas son cortas y se dijo después de terminar).
- Con auriculares; con otro micrófono/volumen (constante de eco medida en una sola llamada).
- Calidad conversacional: Maya sigue haciendo small talk («¿cómo estás?»); ver fase de humanización.

## Velocidad (24-nov, tras la queja de «muchos segundos»)
Medido en llamada real (CALL-00069): fin de frase → primer audio ≈3,3-3,7 s = silencio de fin de turno 0,9 + STT 0,9-1,0 + LLM primera frase ≈1,0 + TTS 0,4-0,6.
- Silencio de fin de turno 0,9 → 0,64 s (`ICO_END_SILENCE_FRAMES`).
- STT en la GPU con MLX (proceso auxiliar, entorno en el T5 EVO `/Volumes/T5 EVO/IslandCrew/mlx_stt`): ≈209 ms/frase vs ≈730-1.240 ms en CPU, mismas transcripciones en 6 frases sintéticas. Respaldo automático a faster-whisper (8 hilos). Pruebas sintéticas: pendiente validar con voz real.
- Estimado tras reinicio (NO medido en llamada): ≈1,9-2,3 s. Quedan LLM (≈1 s) y TTS (≈0,5 s).
