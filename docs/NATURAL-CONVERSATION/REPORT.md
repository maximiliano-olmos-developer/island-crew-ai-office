# Fase 5 — informe honesto (motor real: Ollama qwen2.5:7b, Mac mini M4)
Benchmark: `scripts/convo_bench.py` (6 diálogos sintéticos, BD temporal, sin voz). Resultados en bench_nuevo.json / bench_antiguo.json.
Latencia por turno (texto completo, ruta corta de voz): mediana ≈ 3,0–3,6 s; primera frase ≈ 2,0–2,6 s. Motor antiguo (solo hotel_es y correcciones_es medidos): mediana 2,9–3,0 s, primera frase 1,7–2,0 s.
=> el motor nuevo NO es más rápido (prompt ≈ 7,5 k caracteres por turno). La latencia sigue siendo el problema principal y requiere recortar prompt/modelo.
Primer turno en frío: hasta 19 s (modelo sin precalentar en el benchmark).
Mejoras verificadas con el modelo real: cálculo 4×90=360 y 6×90=540 correcto (lo calcula el sistema); idioma en/de ahora se respeta; no inventa condiciones sin definir.
Defectos conocidos: preguntas dobles ocasionales, muletillas ("Perfecto,…") residuales, repetición de pregunta en algún turno, alemán/inglés con el 7B a veces confunden roles.
Sin verificar: voz/TTS, barge-in, streaming a TTS en llamada real, llamadas reales, panel visual de pruebas, métricas p95 con muestras suficientes.
