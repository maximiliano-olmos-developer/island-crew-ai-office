from backend.app import convo


def run(turns):
    s, last = None, ""
    for user, agent in turns:
        s = convo.update(s, user, last)
        last = agent
    return s


def test_hotel_rooms_bare_number_and_price():
    s = convo.update(None, "Tengo un hotel en Corralejo.", "")
    s = convo.update(s, "28.", "Ah, genial. ¿Cuántas habitaciones tienes?")
    assert s["slots"]["business"] == "hotel" and s["slots"]["location"] == "Corralejo" and s["slots"]["rooms"] == 28
    s = convo.update(s, "Necesito dos camareros", "Vale. ¿Qué puestos necesitas cubrir?")
    s = convo.update(s, "¿Y cuánto me costaría?", "")
    h = " ".join(convo.resolve(s, "¿Y cuánto me costaría?"))
    assert "90 €" in h and "180 €" in h
    s = convo.update(s, "¿Y si necesito también dos recepcionistas?", "")
    assert convo.total_workers(s) == 4 and any("SUMA" in x for x in convo.resolve(s, "¿Y si necesito también dos recepcionistas?"))
    assert any("pensarlo" in x or "pensar" in x for x in convo.resolve(s, "Vale, pero quiero pensármelo."))


def test_employer_four_waiters_es_en_de():
    for first, q, ans, need in [("Necesito contratar gente para la temporada.", "¿Qué perfiles buscas? ¿Cuántos?", "Cuatro camareros", 4),
                                ("I'm looking for staff for the summer.", "How many people do you need?", "Four waiters", 4),
                                ("Ich suche Mitarbeiter für die Sommersaison.", "Wie viele ungefähr?", "Vier Kellner", 4)]:
        s = run([(first, q), (ans, "")])
        assert convo.total_workers(s) == need, first


def test_bare_number_after_workers_question():
    s = run([("Busco camareros", "¿Cuántos necesitas?"), ("cuatro", "")])
    assert convo.total_workers(s) == 4


def test_price_ambiguous_without_topic():
    s = convo.update(None, "¿Cuánto cuesta?", "")
    assert "ambiguo" in " ".join(convo.resolve(s, "¿Cuánto cuesta?"))


def test_no_repeat_known_questions_block():
    s = run([("Tengo un restaurante en Lajares, necesito 4 camareros para el verano", "")])
    b = convo.state_block(s, "ok")
    assert "NO lo vuelvas a preguntar" in b and "Lajares" in b


def test_clean_removes_robot_and_known_question():
    s = convo.update(None, "Tengo un hotel en Corralejo", "")
    r = convo.clean("Entiendo perfectamente que tienes un hotel. ¿Dónde está tu hotel? ¿Cuántas habitaciones tiene?", s, "Tengo un hotel en Corralejo")
    assert not r.lower().startswith("entiendo") and "Dónde" not in r and "habitaciones" in r


def test_clean_keeps_important_info_and_plain_text():
    assert convo.clean("Son 90 € por trabajador.", convo.new_state(), "cuánto") == "Son 90 € por trabajador."


def test_clean_drops_echo_sentence():
    r = convo.clean("Quieres cuatro camareros para el verano en tu hotel. ¿Para cuándo empezarían?", convo.new_state(), "quiero cuatro camareros para el verano en mi hotel")
    assert r == "¿Para cuándo empezarían?"


def test_additions_corrections_replacements():
    s = run([("Necesito cinco camareros.", ""), ("Mejor tres.", ""), ("Añade dos cocineros.", "")])
    assert s["workers"] == {"camarero": 3, "cocinero": 2}
    s = convo.update(s, "No, solo un cocinero.", "")
    assert s["workers"]["cocinero"] == 1 and convo.total_workers(s) == 4
    s = convo.update(s, "Dos más", "")
    assert s["workers"]["cocinero"] == 3
    s = convo.update(s, "Y otros dos camareros", "")
    assert s["workers"]["camarero"] == 5


def test_state_block_has_system_calculation():
    s = run([("Necesito cuatro camareros", ""), ("y también dos cocineros", "")])
    assert "6 perfiles" in convo.state_block(s, "¿cuánto?") and "540" in convo.state_block(s, "¿cuánto?")


def test_clean_drops_generic_echo_but_keeps_price():
    s = run([("Cuatro camareros para diciembre", "")])
    r = convo.clean("Perfecto, necesitas cuatro camareros para diciembre. ¿Tienes preferencia de experiencia?", s, "Para diciembre")
    assert r == "¿Tienes preferencia de experiencia?"
    assert "360" in convo.clean("Son 360 € para cuatro camareros. ¿Seguimos?", s, "cuánto")


def test_state_isolated_between_calls():
    a = convo.update(None, "Tengo un hotel en Corralejo", "")
    b = convo.update(None, "Tengo un bar en Lajares", "")
    assert a["slots"]["business"] == "hotel" and b["slots"]["business"] == "bar" and "rooms" not in b["slots"]


def test_language_detection_and_block():
    assert convo.detect_lang("I need staff for the summer") == "en"
    assert convo.detect_lang("Ich brauche Personal für Dezember") == "de"
    assert convo.detect_lang("Necesito camareros para diciembre") == "es"
    assert convo.detect_lang("28", "de") == "de"
    s = convo.update(None, "I have a hotel in Corralejo", "")
    assert "inglés" in convo.state_block(s, "I have a hotel")


def test_guard_blocks_invented_policy_and_wrong_prices():
    s = run([("Cuatro camareros", "")])
    assert "definido" in convo.guard("Sí, hay garantía de sustitución.", s, "¿Y si uno se va?", "es")
    assert "360" in convo.guard("Serían 450 € en total.", s, "¿cuánto?", "es")
    assert convo.guard("Son 360 € en total.", s, "¿cuánto?", "es") == "Son 360 € en total."
    assert "defined" in convo.guard("We offer a full refund.", s, "what about a refund?", "en")


def test_speakable_skips_echo():
    s = run([("Cuatro camareros para diciembre", "")])
    part = "Perfecto, necesitas cuatro camareros para diciembre. ¿Tienes preferencia de experiencia?\x00"
    assert convo.speakable(part, s, "Para diciembre") == "¿Tienes preferencia de experiencia?"


def test_role_without_count_then_bare_number_any_language():
    for turns in ([("I have a hotel", ""), ("28 rooms.", ""), ("Waiters.", "How soon do you need them?"), ("Four.", "")],
                  [("Ich habe ein Hotel", ""), ("28 Zimmer.", ""), ("Kellner.", "Wann?"), ("Vier.", "")]):
        s = run(turns)
        assert s["slots"]["rooms"] == 28 and convo.total_workers(s) == 4


def test_unconfirmed_role_not_counted():
    s = run([("Camareros.", "")])
    assert convo.total_workers(s) == 0 and "Cálculo vigente" not in convo.state_block(s, "hola")


def test_guard_forces_price_when_asked_and_missing():
    s = run([("Cuatro camareros", "")])
    assert "360" in convo.guard("¿Tienes preferencia de experiencia?", s, "¿Cuánto cuesta?", "es")
    assert "definido" in convo.guard("¿Qué experiencia buscas?", s, "¿Y si uno se va?", "es")


def test_price_followup_after_addition_gets_new_total():
    s = run([("Cuatro camareros", ""), ("¿Cuánto cuesta?", ""), ("¿Y si necesito también dos cocineros?", "")])
    assert "540" in convo.guard("¿Te interesa más información?", s, "¿Y si necesito también dos cocineros?", "es")
    assert not convo.clean("Ya entiendo, estás buscando camareros. ¿Cuántos?", s, "camareros").lower().startswith("ya entiendo")


def test_role_inference_es_en_de():
    cases = [("Busco trabajo de camarero", "worker"), ("Necesito personal para mi hotel", "employer"), ("Mi restaurante tiene poca visibilidad y quiero más clientes", "marketing_client"),
             ("Hola, llamamos por una posición de técnico, ¿está disponible?", "personal_inquiry"), ("Quiero hablar con Maximiliano", "personal_inquiry"),
             ("I'm looking for a job in a hotel", "worker"), ("I need staff for the summer", "employer"), ("Ich suche Mitarbeiter für die Sommersaison", "employer"),
             ("Ich suche Arbeit", "worker")]
    for text, role in cases:
        assert convo.update(None, text, "")["role"] == role, text


def test_role_switch_keeps_context_and_progress():
    s = run([("Tengo un hotel en Corralejo", ""), ("Necesito cuatro camareros", "")])
    assert s["role"] == "employer" and s["slots"]["location"] == "Corralejo"
    s = convo.update(s, "Y también quiero más clientes, tengo poca visibilidad en redes", "")
    assert s["role"] == "marketing_client" and s["slots"]["location"] == "Corralejo" and convo.total_workers(s) == 4 and s["changes"]


def test_next_goal_progression_never_repeats_known():
    s = run([("Necesito personal", "")])
    assert s["next_goal"] == "business"
    s = convo.update(s, "Tengo un restaurante en Lajares", "")
    assert s["next_goal"] == "workers"
    s = convo.update(s, "tres camareros", "")
    assert s["next_goal"] == "timeline"
    s = convo.update(s, "para el verano", "")
    assert s["next_goal"] is None
    assert "dato que falta" not in convo.state_block(s, "ok")


def test_personal_inquiry_block_denies_personal_info_and_asks_contact():
    s = convo.update(None, "Hola, llamamos por una posición de técnico, ¿está disponible?", "")
    b = convo.state_block(s, "")
    assert "NO tienes acceso" in b and "no confirmes" in b and "empresa, puesto" in b and "dato que falta" not in b


def test_worker_goal_flow():
    s = run([("Busco trabajo", ""), ("Tengo experiencia en hostelería", ""), ("Puedo empezar mañana", "")])
    assert s["role"] == "worker" and s["next_goal"] is None  # Maya ya no interroga: el CV se completa en la web


def test_conversation_kept_without_handoff_unless_asked():
    w = convo.update(None, "Busco trabajo", "")
    assert convo.keeps_conversation(w, "RECEPTION", False) and not convo.keeps_conversation(w, "RECEPTION", True)
    assert not convo.keeps_conversation(w, "ADMIN", False) and not convo.keeps_conversation(convo.update(None, "hola", ""), "RECEPTION", False)


def test_goal_not_repeated_forever_when_user_does_not_answer():
    s = run([("Busco trabajo", "")])
    goals = []
    for u in ("No tengo alojamiento", "¿Puedo usar la aplicación?", "¿Hay algo disponible?", "ok"):
        s = convo.update(s, u, "")
        goals.append(s["next_goal"])
    assert goals.count("location") <= 2 and goals[-1] != "location"


def test_worker_never_told_about_invented_vacancies():
    s = run([("Busco trabajo", "")])
    assert "no quiero asegurarte" in convo.guard("Ya tenemos algunas oportunidades en hostelería.", s, "¿hay algo?", "es").lower()
    assert "rather not promise" in convo.guard("We have several openings for you.", s, "anything?", "en")
    assert convo.guard("No podemos garantizar trabajo.", s, "¿me aseguráis?", "es") == "No podemos garantizar trabajo."
    e = run([("Necesito personal", "")])
    assert convo.guard("Tenemos varias ofertas.", e, "x", "es") == "Tenemos varias ofertas."  # solo aplica a trabajadores
