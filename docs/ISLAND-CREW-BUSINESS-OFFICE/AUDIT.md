# Auditoría Fase 0 y estado Fase 1
Baseline: 74 tests (ahora 82 con tests/test_biz.py). BD real: 0 contactos, 0 leads.
Existente: crm.py (contacts/leads/catálogo con RECLUTAMIENTO 90 €), Talker, firewall career.
Nuevo: backend/app/biz.py (tablas biz_*), endpoints /api/biz/*, vista "Centro Comercial".
Reglas: precio solo por constante RECRUIT_FEE; marketing sin precio; potencial ≠ propuesto ≠ ganado ≠ realizado;
contacto externo = aprobación y hoy sin canal; búsqueda sin conector = WAITING, no se inventa nada; biz.py no referencia career.
NO construido: Lead Hunter real, propuestas, scoring, seguimientos, base de conocimiento, autonomía por niveles, UI probada con clics.
