# Interview Simulator — estado (2026-11-23)
Hecho y probado con tests automáticos (64 en total OK): configuración (tipo, idioma ES/EN/DE, dificultad, feedback), pregunta con IA local o banco de respaldo si el modelo falla, evaluación DETERMINISTA de respuestas (vacías, breves, sin ejemplo, certificaciones/cifras/empleo de desarrollador sin respaldo), informe con plan de estudio y comparación con la sesión anterior, historial y borrado, sesiones interrumpidas persistentes (career.db), resolución de discrepancias de CV sin sobrescribir los originales.
Verificado en pantalla: solo Crew Command y Max Professional en estado inicial (captura headless). NO verificado en pantalla: el flujo de entrevista, la resolución de conflictos, cambio de perfil.
No hecho: voz (STT/TTS) en el simulador, preguntas generadas con el modelo real en una sesión completa, informes con valoración técnica por LLM, historial visible en la UI.
Costes: ninguno (Ollama local). No requiere claves.
