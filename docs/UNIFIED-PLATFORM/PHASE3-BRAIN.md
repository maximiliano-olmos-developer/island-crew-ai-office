# Fase 3 — cerebro único contextual
convo.py (compartido por todos los agentes de voz) infiere el ROL conversacional del llamante (trabajador / negocio que busca personal / marketing / consulta profesional sobre una persona) con reglas es/en/de.
El rol orienta el diálogo (qué dato falta, una sola pregunta, sin repetir tras 2 intentos); NO cambia identidad, permisos ni conocimiento (eso lo fija context.py).
Cambio de tema conserva lo ya dicho. Recepción/Ventas no transfieren a otro agente por trabajadores/empresas/consultas personales salvo petición explícita del cliente.
Consulta personal: el perfil personal sigue inactivo; el agente solo toma nota y avisa (empresa, puesto, contacto). Guardas: sin inventar precios, condiciones ni vacantes.
Medido con Ollama qwen2.5:7b (texto): turnos con prompt en caché ≈ 2,7–3,7 s; los primeros turnos de cada conversación tardaron 14–45 s (coherente con procesar el prompt largo de ~7,5k caracteres sin caché; no medido por separado).
NO hecho: calendario, perfil personal activo, llamadas reales, voz, recorte del prompt, medición p95.
