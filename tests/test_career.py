import pytest
from app import career


@pytest.fixture(autouse=True)
def _vault(tmp_path, monkeypatch):
    monkeypatch.setattr(career, "DB_FILE", tmp_path / "career.db")
    career.init()


def S(pos="", ctx="", ex=None):
    return career.start_session(pos, ctx, ex)


def test_1_software_dev_activates_it():
    assert S("Software Developer")["mode"] == "IT_PROFILE"
    assert S("Web Developer")["mode"] == "IT_PROFILE"


def test_2_ndt_technician_activates_ndt():
    assert S("NDT Technician")["mode"] == "NDT_PROFILE"
    assert S("NDT Inspector")["mode"] == "NDT_PROFILE"


def test_3_qaqc_uses_quality_without_inventing_certs():
    s = S("QA/QC Inspector")
    assert s["mode"] == "NDT_PROFILE"
    texts = " ".join(f["text"] for f in career.retrieve(s["id"], "certificaciones ISO 9001 auditor calidad"))
    assert "NO consta" in texts  # declara el hueco en lugar de inventar vigencia
    assert "Level 2" not in texts and "Nivel 2" not in texts


def test_4_hybrid_retrieves_both():
    s = S("Software developer for industrial inspection software")
    assert s["mode"] == "HYBRID_PROFILE" and s["route"]["ask"]
    profs = {f["profile"] for f in career.retrieve(s["id"], "desarrollo apps inspección radiografía soldadura", 10)}
    assert {"IT", "NDT"} <= profs


def test_5_it_question_does_not_retrieve_ndt_claims():
    s = S("Python Developer")
    for f in career.retrieve(s["id"], "radiografía soldadura PLD Space Miura penetrantes Camp Nou", 20):
        assert f["profile"] != "NDT"


def test_6_ndt_question_does_not_claim_software_employment():
    s = S("NDT Technician")
    for f in career.retrieve(s["id"], "desarrollo software apps iOS publicadas", 20):
        assert f["profile"] != "IT"


def test_7_never_invents_certifications():
    s = S("NDT Inspector")
    p = career.career_prompt(s["id"], "certificación radiografía vigencia")
    assert "no inventes" in p.lower()
    assert not any("Level 2" in f["text"] or "ASNT" in f["text"].replace("ASNT)", "") for f in career.list_facts(s["id"], "NDT") if f["category"] == "certificaciones" and "NO consta" not in f["text"])


def test_8_gaps_and_conflicts_are_reported():
    s = S("NDT Inspector")
    g = " ".join(career.gaps(s["id"]))
    assert "vigencia" in g and "salarial" in g
    assert {c["tema"] for c in career.conflicts(s["id"])} >= {"PLD Space", "Inglés"}


def test_9_manual_switch_and_10_persistence():
    s = S("Python Developer")
    career.switch(s["id"], "NDT_PROFILE")
    for _ in range(3):
        assert career.retrieve(s["id"], "radiografía PT MT", 5)
        assert all(f["profile"] in ("NDT", "SHARED") for f in career.retrieve(s["id"], "software apps", 10))
    assert S("x", "", "HYBRID_PROFILE")["mode"] == "HYBRID_PROFILE"


def test_ambiguous_asks_and_voice_is_not_identity():
    r = career.route("Electronics Technician")
    assert r["mode"] == "GENERAL_PROFILE" and r["ask"]
    assert "voz" not in str(career.route.__doc__).lower() or "NUNCA" in career.route.__doc__


def test_firewall_business_cannot_open_vault():
    with pytest.raises(career.FirewallError):
        career.start_session("x", identity="BUSINESS")
    with pytest.raises(career.FirewallError):
        career.retrieve("sesion-inexistente", "radiografía")
    with pytest.raises(career.FirewallError):
        career.list_facts(None)
    s = S("NDT"); career.end_session(s["id"])
    with pytest.raises(career.FirewallError):
        career.retrieve(s["id"], "radiografía")


def test_business_modules_never_touch_career_data():
    import pathlib, re
    base = pathlib.Path(career.__file__).parent
    for f in base.glob("*.py"):
        if f.name in ("career.py", "interview.py", "radar.py", "main.py"):
            continue
        assert not re.search(r"\bcareer\b", f.read_text()), f"{f.name} referencia career"
    assert career.DB_FILE.name == "career.db"


def test_confirm_fact_and_audit():
    s = S("NDT Inspector")
    fid = career.list_facts(s["id"], "NDT")[0]["id"]
    career.set_status(s["id"], fid, "CONFIRMED")
    assert [f for f in career.list_facts(s["id"]) if f["id"] == fid][0]["status"] == "CONFIRMED"


def test_api_firewall_and_flow(client):
    r = client.post("/api/career/session", json={"position": "NDT Inspector"})
    assert r.status_code == 200 and r.json()["mode"] == "NDT_PROFILE"
    sid = r.json()["id"]
    assert client.get(f"/api/career/session/{sid}/retrieve", params={"q": "radiografía PLD Space"}).json()
    assert client.get("/api/career/session/nope/facts").status_code == 403
    assert client.post("/api/career/session", json={"explicit": "XX"}).status_code == 400
