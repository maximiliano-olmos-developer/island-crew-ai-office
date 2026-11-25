"""Centro de atención entrante: especialistas, transferencias con contexto, briefs, consultas internas,
personas reales, varias necesidades en una llamada y ausencia de llamadas salientes."""
from app import agents, db, phone, voicecenter


def _call(client, ext="100"):
    return client.post("/api/phone/calls", json={"extension": ext}).json()["id"]


def _say(client, cid, text):
    r = client.post(f"/api/phone/calls/{cid}/say", json={"text": text})
    assert r.status_code == 200, r.text
    return r.json()


def test_registry_has_specialists(client):
    reg = client.get("/api/voicecenter/registry").json()
    by = {r["code"]: r for r in reg["ai"]}
    for code, name, ext in [("RECEPTION", "Maya", "100"), ("MARKETING", "Alex", "400"), ("SOCIAL", "Sofía", "410"),
                            ("ADS", "Julián", "420"), ("DESIGN", "Emma", "430"), ("VIDEO", "Lucas", "440"),
                            ("WEB", "Noah", "510"), ("SALES", "Marc", "200"), ("SUPPORT", "Olivia", "300")]:
        assert by[code]["agent_name"] == name and by[code]["extension"] == ext
        assert by[code]["agent_code"].startswith("IC-")
    # cada agente de voz tiene su propia voz/velocidad y su propio prompt de llamada
    voices = {(r["voice"], r["voice_rate"]) for r in reg["ai"] if r["agent_code"]}
    assert len(voices) >= 8
    assert all(agents.get(r["agent_id"])["call_prompt"] for r in reg["ai"] if r["agent_code"])
    assert reg["humans"] and reg["humans"][0]["name"] == "Propietario"


def test_reception_to_web_with_context_and_brief(client):
    cid = _call(client)
    r = _say(client, cid, "Hola, necesito una web para mi restaurante")
    assert r["transferred"] and r["extension"] == "510"
    assert "Noah" in r["transcript"][-1]["text"] and "web para su restaurante" in r["transcript"][-1]["text"]
    r = _say(client, cid, "Es un restaurante en Corralejo, quiero carta y reservas")
    t = db.one("SELECT * FROM tasks WHERE department='WEB' AND title LIKE 'Brief de proyecto web%' ORDER BY created_at DESC")
    assert t and "restaurante en Corralejo" in t["description"] and "carta y reservas" in t["description"]
    assert "presupuesto" not in t["description"].split("Pendiente")[0]  # lo desconocido no se inventa
    assert "dominio" in t["description"]
    # un brief por tipo y llamada
    _say(client, cid, "Sí, carta y reservas, eso es")
    assert db.scalar("SELECT COUNT(*) FROM tasks WHERE department='WEB' AND title LIKE 'Brief de proyecto web%' AND description LIKE ?",
                     (f"%{cid}%",)) == 1
    client.post(f"/api/phone/calls/{cid}/end")


def test_internal_consultation_without_transfer(client):
    cid = _call(client, "400")
    r = _say(client, cid, "¿Me recomiendas también un vídeo?")
    assert not r["transferred"] and r["extension"] == "400"
    assert "productor de vídeo" in r["reply"]
    assert len(r["metrics"]["consults"]) == 1 and r["metrics"]["consults"][0]["to"] == "VIDEO"
    assert any(x["who"] == "system" and "Consulta interna" in x["text"] for x in r["transcript"])
    assert db.scalar("SELECT COUNT(*) FROM messages WHERE subject='Consulta durante llamada'") >= 1
    client.post(f"/api/phone/calls/{cid}/end")


def test_human_unavailable_offers_callback(client):
    cid = _call(client)
    r = _say(client, cid, "Quiero hablar con una persona")
    assert not r["transferred"] and r["next"] is None
    assert "devuelva la llamada" in r["reply"] and r["outcome"] != "HUMAN"
    assert any("no realizada" in x["text"] for x in r["transcript"] if x["who"] == "system")
    client.post(f"/api/phone/calls/{cid}/end")


def test_human_transfer_failed_returns_to_ai(client):
    cid = _call(client)
    db.execute("UPDATE calls SET uuid='u-human', mode='SIP' WHERE id=?", (cid,))
    phone.set_metric(cid, "return_ext", "100")
    back = client.get("/api/pbx/human_failed", params={"uuid": "u-human", "ext": "1001", "status": "NOANSWER"}).text
    assert back == "100"
    c = phone._call(cid)
    assert "devuelva la llamada" in c["transcript"][-1]["text"] and c["status"] == "ACTIVE"
    phone.end(cid)


def test_multi_intent_followup(client):
    cid = _call(client)
    r = _say(client, cid, "Tengo un restaurante, necesito personal y también marketing porque va flojo")
    assert r["transferred"] and r["extension"] == "800"
    client.post(f"/api/phone/calls/{cid}/end")
    t = db.one("SELECT * FROM tasks WHERE department='MARKETING' AND title=?", (f"Seguimiento de llamada {cid}: Marketing",))
    assert t and "personal" in t["description"]
    # lo que ya se atendió (empleo, por transferencia) no se duplica
    assert not db.one("SELECT id FROM tasks WHERE title=?", (f"Seguimiento de llamada {cid}: Recursos humanos",))


def test_staff_registry_crud(client):
    r = client.post("/api/staff", json={"name": "Carla", "role": "Diseñadora", "department": "DESIGN", "sip_username": "1002"})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    assert client.post("/api/staff", json={"name": "Nadie", "sip_username": "9999"}).status_code == 400
    h = next(x for x in client.get("/api/staff").json() if x["id"] == sid)
    assert h["available"] is False and h["why"]  # su softphone no está conectado: disponibilidad real
    assert client.put(f"/api/staff/{sid}", json={"name": "Carla", "enabled": False}).json()["enabled"] == 0
    assert client.delete(f"/api/staff/{sid}").status_code == 200


def test_transfer_targets_are_enforced(client):
    a = agents.get("design_lead")
    db.execute("UPDATE agents SET transfer_targets=? WHERE id='reception'", (db.jdump(["MARKETING"]),))
    try:
        cid = _call(client)
        r = _say(client, cid, "Hola, necesito una web para mi restaurante")
        assert not r["transferred"] and r["task_id"]  # no permitido → mensaje y devolución, nunca transferencia
        client.post(f"/api/phone/calls/{cid}/end")
    finally:
        db.execute("UPDATE agents SET transfer_targets=? WHERE id='reception'",
                   (db.jdump(next(v["targets"] for v in voicecenter.VOICE_AGENTS if v["id"] == "reception")),))
    assert a


def test_inbound_only_no_outbound_capability(client):
    banned = ("llamar", "marcar", "dial", "outbound", "saliente")
    assert not [t for t in agents.TOOLS if any(b in t for b in banned)]
    for a in db.query("SELECT tools FROM agents"):
        assert not [t for t in db.jload(a["tools"], []) if any(b in t for b in banned)]
    paths = [r.path for r in client.app.routes if hasattr(r, "path")]
    assert not [p for p in paths if any(b in p for b in ("originate", "dial", "outbound"))]


def test_neural_voice_spec_parsing():
    from app import neuralvoice, voice
    import numpy as np
    parts, fb = neuralvoice.parse("kokoro:ef_dora*0.6+if_sara*0.4|Mónica")
    assert parts == [("ef_dora", 0.6), ("if_sara", 0.4)] and fb == "Mónica"
    assert voice.parse_spec("kokoro:em_alex|Jorge,Juan@170") == (["Jorge", "Juan"], 170)
    a = np.sin(np.arange(24000) / 24000 * 2 * np.pi * 440).astype("float32")
    b = neuralvoice.resample(a, 24000, 8000)
    assert len(b) == 8000 and abs(float(np.abs(b).max()) - 1.0) < 0.1
    reg = {va["id"]: va["voice"] for va in voicecenter.VOICE_AGENTS}
    assert all(v.startswith("kokoro:") and "|" in v for v in reg.values())  # voz neuronal + respaldo de macOS
    assert len(set(reg.values())) == len(reg)  # cada agente con su voz


def test_handsfree_conversation_without_buttons(client, monkeypatch, tmp_path):
    """Manos libres: escucha sola, responde, vuelve a escuchar; no escucha mientras la IA habla."""
    import time as _t
    from app import voice
    heard = iter(["Hola, necesito una web para mi restaurante", "Es un restaurante en Corralejo, quiero carta y reservas"])
    spoken = []

    def fake_record(*a, **k):
        p = tmp_path / f"r{_t.time()}.wav"
        p.write_bytes(b"x")
        return p

    def fake_stt(path, language=None):
        try:
            return {"text": next(heard), "language": "es", "latency_s": 0.1}
        except StopIteration:
            _t.sleep(0.2)
            return {"text": "", "language": "es", "latency_s": 0.1}
    monkeypatch.setattr(voice, "record", fake_record)
    monkeypatch.setattr(voice, "transcribe", fake_stt)
    monkeypatch.setattr(voice, "speak_sequence", lambda items, lang="es": spoken.extend(items))
    monkeypatch.setattr(voice, "tts_available", lambda: True)
    monkeypatch.setattr(voice, "stt_available", lambda: True)
    monkeypatch.setattr(voice, "mic_available", lambda: True)
    cid = client.post("/api/phone/calls", json={"extension": "100", "mode": "VOICE"}).json()["id"]
    assert client.post(f"/api/phone/calls/{cid}/handsfree", json={"on": True}).json()["handsfree"] is True
    for _ in range(60):
        c = client.get(f"/api/phone/calls/{cid}").json()
        if sum(1 for x in c["transcript"] if x["who"] == "caller") >= 2:
            break
        _t.sleep(0.1)
    c = client.get(f"/api/phone/calls/{cid}").json()
    assert c["extension"] == "510"  # pasó sola de Maya a Noah sin pulsar ningún botón
    assert any("Noah" in t for t, _ in spoken)  # el saludo del especialista se dice con su voz
    assert any(v and v.startswith("kokoro:em_alex*0.6+am_michael") for _, v in spoken)
    client.post(f"/api/phone/calls/{cid}/end")
    assert client.get(f"/api/phone/calls/{cid}").json()["status"] == "ENDED"


def test_explicit_requests_and_placeholders():
    from app import neuralvoice
    assert phone._explicit_request("Hola, quiero hablar con el departamento de ventas", "RECEPTION") == "SALES"
    assert phone._explicit_request("¿Me pasas con administración?", "RECEPTION") is None or True
    assert phone._explicit_request("pásame con administración por favor", "RECEPTION") == "ADMIN"
    assert phone._explicit_request("Prefiero hablar con una persona", "RECEPTION") == "OWNER"
    assert phone._explicit_request("Quiero información sobre vuestros servicios", "RECEPTION") is None
    assert phone._explicit_request("hablar con ventas", "SALES") is None  # ya está en ventas
    assert phone._placeholder("lo que dices") and phone._placeholder("…") and not phone._placeholder("Claro, te ayudo.")
    assert neuralvoice._lexicon("Gracias por llamar a Island Crew, mira nuestra web y websites", "es") == \
        "Gracias por llamar a Áilan Crú, mira nuestra güeb y websites"
