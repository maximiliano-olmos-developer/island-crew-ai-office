import pytest
from backend.app import agents, brand, config, context as pctx, phone, talker

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50


@pytest.fixture(autouse=True)
def _clean():
    yield
    brand.FILE().unlink(missing_ok=True)
    for f in brand.LOGO_DIR().glob("logo.*") if brand.LOGO_DIR().exists() else []:
        f.unlink()


def test_defaults_are_island_crew_and_unchanged_behavior(client):
    assert brand.is_default() and brand.t("Hola, Island Crew") == "Hola, Island Crew"
    assert "Island Crew" in phone._greeting({"name": "Lia"}, "Recepción")
    a = agents.get(next(e for e in phone.extensions() if e["department"] == "RECEPTION")["agent_id"])
    assert talker.persona("RECEPTION") and "ISLAND CREW TALKER" in phone.call_system_prompt(a)


def test_custom_brand_changes_greeting_prompt_and_context(client):
    brand.save({"company_name": "Inspecta Norte", "business_description": "Inspección industrial END en Zaragoza.", "business_hours": "L-V 8-17"})
    assert "Inspecta Norte" in phone._greeting({"name": "Lia"}, "x") and "Island Crew" not in phone._greeting({"name": "Lia"}, "x")
    ext = next(e for e in phone.extensions() if e["department"] == "RECEPTION")
    a = agents.get(ext["agent_id"])
    p = phone.call_system_prompt(a)
    assert "Inspecta Norte" in p and "Inspección industrial END" in p and "ISLAND CREW TALKER" not in p and "90 €" not in p.split("Island")[0]
    c = phone.start(ext["extension"], "x", "TEXT")
    try:
        assert pctx.for_call(a, phone._call(c["id"])).business == "Inspecta Norte"
    finally:
        phone.end(c["id"], "test")


def test_custom_welcome_template():
    brand.save({"company_name": "Hotel Mar", "welcome": "Buenas, {name} de Hotel Mar al aparato."})
    assert phone._greeting({"name": "Ana"}, "x").startswith("Buenas, Ana de Hotel Mar")


def test_validation_rejects_bad_input():
    for bad in ({"primary": "red"}, {"company_name": "<script>x</script>"}, {"languages": ["xx"]}, {"nope": 1}, {"company_name": ""}, {"contact_email": "sin-arroba"}, {"tagline": "x" * 300}):
        with pytest.raises(ValueError):
            brand.save(bad)
    assert brand.is_default()


def test_broken_file_falls_back_to_default():
    brand.FILE().write_text("{not json")
    assert brand.load()["company_name"] == "Island Crew"
    brand.FILE().write_text('{"primary": "javascript:alert(1)"}')
    assert brand.load()["primary"] == "#278cff"


def test_logo_validation():
    assert brand.set_logo(PNG) == "png" and brand.logo_path().name == "logo.png"
    for bad in (b"<svg onload=alert(1)>", b"", b"x" * 2_000_000, b"RIFF0000XXXX"):
        with pytest.raises(ValueError):
            brand.set_logo(bad)


def test_brand_is_per_installation_data_dir(tmp_path, monkeypatch):
    brand.save({"company_name": "Empresa A"})
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    assert brand.name() == "Island Crew"  # otra instalación = su propia marca
    brand.save({"company_name": "Empresa B"})
    monkeypatch.undo()
    assert brand.name() == "Empresa A"


def test_api_roundtrip_and_readiness(client):
    r = client.put("/api/brand", json={"company_name": "Taller Sur", "primary": "#112233"})
    assert r.status_code == 200 and r.json()["primary"] == "#112233" and any("catálogo" in w or "plantilla" in w for w in r.json()["warnings"])
    assert client.put("/api/brand", json={"primary": "nope"}).status_code == 400
    assert client.get("/api/brand").json()["company_name"] == "Taller Sur"
    assert client.post("/api/brand/logo", files={"file": ("l.png", PNG, "image/png")}).status_code == 200
    assert client.post("/api/brand/logo", files={"file": ("l.svg", b"<svg/>", "image/svg+xml")}).status_code == 400
    assert client.get("/api/brand/logo").status_code == 200


def test_other_brand_never_quotes_island_crew_prices(client):
    brand.save({"company_name": "Inspecta Norte"})
    ext = next(e for e in phone.extensions() if e["department"] == "SALES" or e["department"] == "RECEPTION")
    p = phone.call_system_prompt(agents.get(ext["agent_id"]))
    assert "299" not in p and "90 €" not in p and "Crew Starter" not in p and "no inventes" in p.lower()
