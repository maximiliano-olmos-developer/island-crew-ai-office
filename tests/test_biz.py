import pytest
from backend.app import biz


@pytest.fixture(autouse=True)
def _biz_init():
    biz._init()


def test_recruit_value_programmatic():
    assert biz.recruit_value(1) == 90 and biz.recruit_value(7) == 630
    with pytest.raises(ValueError):
        biz.recruit_value(0)


def test_ai_cannot_override_price():
    b = biz.add_business("Hotel Sol", "Hotel", "Corralejo")["id"]
    r = biz.add_opportunity(b, "RECRUITMENT", workers=3, est_value=1, price=5)
    assert r["est_value"] == 270 and r["value_state"] == "POTENTIAL"


def test_dedupe_and_marketing_no_invented_price():
    a = biz.add_business("Bar X", "Bar", "Lajares")
    assert biz.add_business("bar x", "Bar", "Lajares")["duplicate"]
    o = biz.add_opportunity(a["id"], "MARKETING")
    assert o["est_value"] is None


def test_value_state_rules_and_history():
    b = biz.add_business("Cafe Y", "Café", "Villaverde")["id"]
    o = biz.add_opportunity(b, "RECRUITMENT", workers=2)["id"]
    with pytest.raises(ValueError):
        biz.set_value_state(o, "WON")
    biz.move(o, "WON", "cerrado")
    biz.set_value_state(o, "WON")
    with pytest.raises(ValueError):
        biz.set_value_state(o, "POTENTIAL")
    assert len(biz.timeline(o)) == 2


def test_contact_needs_approval_and_sends_nothing():
    t = biz.submit("contacta con el hotel Sol por email")
    assert t["status"] == "NEEDS_APPROVAL" and t["approvals"]
    t2 = biz.decide(t["approvals"][0]["id"], True)
    assert "NO se envió" in t2["output"]


def test_search_does_not_invent_businesses():
    before = biz.kpis()["businesses"]
    t = biz.submit("busca restaurantes que necesiten camareros")
    assert t["status"] == "WAITING" and biz.kpis()["businesses"] == before


def test_unknown_and_empty():
    assert biz.submit("zzz qqq")["status"] == "FAILED"
    with pytest.raises(ValueError):
        biz.submit("  ")


def test_business_does_not_touch_career():
    import inspect
    assert "career" not in inspect.getsource(biz)
