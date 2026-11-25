import asyncio
from app import crm, db, phone, llm


def test_crm_flujo_completo(client):
    """Una llamada con número crea contacto + pedido, se reconoce al volver a llamar y el Excel se actualiza."""
    async def fake(model, messages, json_mode, temperature):
        return '{"name":"Lucía","business":"Pizzería Napoli","whatsapp":"612345678","email":null,"service":"WEB","request":"web con pedidos online","budget":null,"next_step":"enviar propuesta","hot":true,"interest":"web para pizzería"}'
    old = llm._provider
    llm._provider = fake
    try:
        ext = next(e for e in phone.extensions() if e["available"])
        c = phone._create(ext, "Lucía", "SIP", "uuid-crm-1", "+34612345678", "Lucía", "t")
        phone._add(c["id"], "caller", "Quiero una web para mi pizzería con pedidos online", ext["extension"])
        phone.end(c["id"], "test")
        asyncio.get_event_loop().run_until_complete(crm.record_call(c["id"]))
    finally:
        llm._provider = old
    k = crm.lookup("612345678")
    assert k and k["name"] == "Lucía" and k["calls"] == 1
    assert "Cliente conocido" in crm.caller_context("+34612345678")
    assert crm.bitacora()[0]["service"] == "WEB"
    assert crm.EXCEL_PATH.exists()
