"""Fase 3.2: la respuesta corta se resuelve contra la pregunta activa (estado determinista, sin LLM)."""
from app import convo


def seq(*turns):
    s = None
    for q, a in turns:
        s = convo.update(s, a, q)
    return s


def test_quantity_binds_to_role_in_question():
    s = seq(("¿Cuántos camareros necesitas?", "Tres."))
    assert s["workers"] == {"camarero": 3}
    s = convo.update(s, "Dos.", "¿Cuántos cocineros?")
    assert s["workers"] == {"camarero": 3, "cocinero": 2}


def test_schedule_and_correction_keep_other_data():
    s = seq(("¿Dónde está el negocio?", "Corralejo."), ("¿Qué turno?", "Por la mañana."))
    s = convo.update(s, "No, mejor por la tarde.", "¿Confirmo mañana?")
    assert s["slots"]["schedule"] == "tarde" and s["slots"]["location"] == "Corralejo"
    assert any("mañana→tarde" in c for c in s["changes"])


def test_experience_uncertain_years_and_business():
    assert seq(("¿Tienes experiencia?", "No estoy seguro."))["slots"]["experience"] == "no seguro"
    assert seq(("¿Qué experiencia tienes?", "Cinco años."))["slots"]["experience"] == "5 años"
    assert seq(("¿Qué experiencia tienes?", "5 años"))["slots"]["experience"] == "5 años"
    assert seq(("¿Qué tipo de negocio tienes?", "Un hotel."))["slots"]["business"] == "hotel"


def test_cargo_and_role_declared():
    s = seq(("¿Qué tipo de negocio tienes?", "Un hotel."), ("¿Cuál es tu cargo?", "Soy el director."))
    assert s["slots"]["cargo"] == "director de hotel" and s["role"] == "employer"
    assert seq(("", "Soy director de un hotel"))["role"] == "employer"


def test_topic_change_preserves_collected_data():
    s = seq(("¿Cuántos camareros necesitas?", "Tres."))
    s = convo.update(s, "¿Cuánto cuesta?", "¿Para cuándo los necesitas?")
    assert s["workers"] == {"camarero": 3}


def _worker(text):
    return convo.update(None, text, "")


def test_maya_worker_no_interview_and_verified_cta():
    s = _worker("Hola, busco trabajo de camarero.")
    assert s["role"] == "worker" and s["next_goal"] is None
    r = convo.guard("Cuéntame tu experiencia y dónde vives.", s, "busco trabajo", "es")
    assert "islandcrew.es" in r and "experiencia" not in r.lower()


def test_maya_never_invents_vacancies_or_features():
    s = _worker("Busco trabajo")
    assert "necesitamos" not in convo.guard("Perfecto, necesitamos cocineros en Corralejo.", s, "busco trabajo de cocinero", "es").lower()
    assert "notific" not in convo.guard("Te avisamos con notificaciones cuando haya vacantes.", s, "ok", "es").lower()


def test_maya_common_answers_and_single_question():
    s = _worker("Busco trabajo")
    assert convo.guard("x", s, "¿Esto es gratis?", "es").startswith("Sí, es gratis")
    assert "islandcrew.es" in convo.guard("x", s, "Ahora no tengo internet", "es")
    assert convo.guard("Hola. ¿Quieres? ¿Seguro? ¿Y tú?", s, "hola", "es").count("?") <= 1
    e = convo.update(None, "Necesito personal", "")
    assert convo.guard("Tenemos varias ofertas.", e, "x", "es") == "Tenemos varias ofertas."  # no afecta a empresas


def test_self_introduction_is_not_a_personal_inquiry():
    for t in ("Soy Maximiliano.", "Me llamo Maximiliano Olmos, encantado", "Mi nombre es Maximiliano Olmos.", "Hola de nuevo, soy Maximiliano"):
        assert convo.update(None, t, "¿Cómo te llamas?")["role"] != "personal_inquiry", t
    assert convo.update(None, "Quiero saber si Maximiliano está disponible", "")["role"] == "personal_inquiry"


def test_hangup_request_ends_call():
    assert convo.wants_hangup("Quiero que cortes tú la llamada") and convo.wants_hangup("Vale, hasta luego")
    assert not convo.wants_hangup("Busco trabajo de camarero")


def test_company_looking_for_maximiliano_remembers_what_was_said():
    from app import convo
    s = convo.new_state()
    last = ""
    for t in ["Hola, llamo de una empresa. Buscamos a Maximiliano para ofrecerle un trabajo",
              "Es para un puesto de jefe de mantenimiento en Tenerife", "Somos el Hotel Atlántico Sur"]:
        convo.update(s, t, last)
    assert s["role"] == "personal_inquiry"
    assert s["slots"]["pi_position"].startswith("jefe de mantenimiento")
    assert s["slots"]["pi_location"] == "Tenerife"
    assert "Atlántico" in s["slots"]["pi_company"]
    blk = convo.state_block(s, "ok")
    assert "no lo vuelvas a preguntar" in blk and "Falta: contacto" in blk


def test_personal_inquiry_never_promises_unverified_notification():
    from app import convo
    s = {"role": "personal_inquiry", "slots": {}, "workers": {}}
    out = convo.guard("Perfecto, le avisaré a Maximiliano para que pueda contactar con usted.", s, "gracias", "es")
    assert "avisar" not in out.lower() and "anotado" in out.lower()
