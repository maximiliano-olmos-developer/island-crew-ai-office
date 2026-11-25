# MAX PROFESSIONAL TWIN — Fase 2/3 (identidad + vault con 2 CV)

## Hecho y probado (14 tests en tests/test_career.py; suite completa 56 OK)
- backend/app/career.py: vault en BD separada data/career.db; espacios IT / NDT / SHARED; HYBRID = recuperación controlada, no CV fusionado.
- Cada hecho tiene fuente (CV IT o CV NDT) y estado FROM_CV / CONFIRMED / CONFLICT / REJECTED. Nada está verificado hasta que el usuario lo confirma.
- Router de perfil: puesto/contexto -> IT, NDT, HYBRID o GENERAL; ambiguo -> pregunta; selección explícita gana; la voz no decide identidad.
- Firewall: sin sesión CAREER explícita -> FirewallError (HTTP 403). Un test comprueba que ningún módulo de negocio referencia career.
- API /api/career/* y vista "Max Professional" (3 tarjetas, confirmar/rechazar hechos, discrepancias, huecos).

## Discrepancias entre los CV (por resolver)
PLD Space (2019-2023 vs 04.2023-02.2024), Bureau Veritas (2023-24 vs 02-09.2024), SR Technics (Customer Service vs NDT Specialist), inglés B2 vs C1, alemán A1 vs A1-A2.

## NO hecho / NO probado
- Entrevista por voz, Interview Simulator, Live Copilot, calendario, idioma por voz: pendientes.
- career_prompt() no probado con el LLM real. Recuperación por palabras clave, no semántica.
- Router de llamadas entrantes no conectado todavía a la telefonía.
- Interfaz no verificada visualmente.
