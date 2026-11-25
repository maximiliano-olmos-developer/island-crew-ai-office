# Fase 2 — Marca por instalación (White Label)
Implementado: brand.py (brand.json en la carpeta de datos, validado, por instalación; sin archivo = Island Crew), API /api/brand (+logo PNG/JPG/WebP ≤1 MB, sin SVG),
tarjeta «Marca de esta instalación» en Ajustes, aplicación en menú/título/colores/logo, saludo y prompts de llamada (nombre, descripción, horario),
mensajes de fuera de servicio y despedida, contexto de llamada (business). Una marca ajena NO usa la persona Talker ni el catálogo/precios de plantilla de Island Crew (verificado con test).
Aún fijo (no configurable): nombres de los 53 agentes y 16 departamentos y sus prompts (plantilla Island Crew), vistas internas con textos «Island Crew» (hero Centralita, CV de agente, ayuda de micrófono),
pronunciación de «Island Crew» en voz, iconos/cabra de la interfaz, instalador/icono de la app, documentos generados, idiomas/voz por instalación (campo guardado, no aplicado).
Verificado: 123 tests; captura de la pantalla Ajustes con la marca aplicada (render, sin hacer clic en Guardar). NO verificado: subida de logo desde la interfaz, llamada real, instalación independiente.
