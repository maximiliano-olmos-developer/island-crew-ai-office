# Diagnóstico de la conversación (Fase 0) — por lectura de código, SIN medidas de latencia aún
Ruta de voz (phone.say): 1 llamada al LLM con streaming (JSON mínimo, num_predict 110, temp 0.3) + hasta 3 extra solo en fallos
(plantilla copiada, repetición exacta, consulta a otro agente). Primera frase se habla en cuanto aparece (streaming real del texto).
Causas encontradas:
1. Sin estado de conversación: solo las últimas 8 líneas crudas; cada turno el modelo reconstruye el contexto → eco y "Entiendo que…".
2. Sin resolución de referencias ("cuánto", "eso", número suelto).
3. Repetición: solo se detecta la respuesta idéntica a una anterior (_is_repeat); no eco del cliente ni preguntas ya contestadas.
4. Prompt de sistema largo (persona + COMMON_RULES + playbook CRM + Talker + catálogo) por turno; Ollama lo cachea (parte fija estable).
5. Modelo local qwen2.5:7b en M4/16 GB: la latencia real depende del modelo; NO medida todavía.
6. Barge-in, prosodia del TTS y calidad por idioma: no verificados.
# Implementado (convo.py, sin llamadas extra al LLM)
Estado por llamada (negocio, zona, habitaciones, perfiles/cantidades, plazo, tema, preguntas hechas), número suelto asignado a la última pregunta,
pistas de referencias (precio: 90 €/trabajador como cálculo orientativo; "y si necesito también…" suma; "pensármelo" sin presión),
bloque "ya sabes / no repitas" en el prompt, STYLE hablado (corto, humano, risa breve, cambio de idioma sin avisar) y filtro determinista de la respuesta.
# No hecho / no verificado
Medición real de latencia antes/después, benchmark con el modelo real en es/en/de, TTS/prosodia, barge-in, panel de pruebas y métricas, llamadas reales.
