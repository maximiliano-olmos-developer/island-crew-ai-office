"""Proveedor de IA determinista SOLO para pruebas automatizadas.

Permite verificar el motor real (delegación, verificación, reintentos, aprobaciones,
transferencias) sin depender de un modelo. En producción se usa siempre Ollama.
"""
import json
import re

CALLS = {"n": 0}


async def fake_llm(model, messages, json_mode, temperature):
    CALLS["n"] += 1
    user = messages[-1]["content"]
    allu = "\n".join(m["content"] for m in messages)

    if "falla siempre" in allu and "TAREA" in user:
        raise RuntimeError("fallo simulado del agente")

    if "Departamentos disponibles" in user:
        if "estado" in user.lower().split("detalle:")[0]:
            return json.dumps({"reply": "Estado real: todo en orden.", "steps": []})
        return json.dumps({"project_name": "Campaña", "priority": 2, "steps": [
            {"department": "RESEARCH", "title": "Analizar restaurantes de Lanzarote", "objective": "Mercado",
             "deliverables": ["Análisis de mercado"], "depends_on": []},
            {"department": "MARKETING", "title": "Crear estrategia de campaña", "objective": "Captar 50 restaurantes",
             "deliverables": ["Estrategia"], "depends_on": [0]},
        ]})

    if "Revisa el entregable" in user:
        ok = "MALO" not in user
        return json.dumps({"approved": ok, "missing": [] if ok else ["contenido"], "feedback": "" if ok else "Falta contenido"})

    if "INFORME FINAL" in user:
        return json.dumps({"deliverable": "# Informe final\n\n" + "Resultados consolidados de todos los departamentos. " * 5,
                           "summary": "Proyecto completado."})

    if "llamada telefónica" in user:
        last = user.rsplit("Cliente:", 1)[-1].lower()
        if "factura" in last and "(extensión 700)" not in user:
            return json.dumps({"reply": "Te paso con Administración.", "transfer_to": "ADMIN",
                               "summary_for_transfer": "el cliente pregunta por una factura de octubre", "end_call": False})
        return json.dumps({"reply": "Entendido, lo reviso ahora mismo.", "transfer_to": None, "end_call": False})

    if "Propón valores" in user:
        fields = re.search(r"Rellena SOLO estos campos: \[(.*?)\]", user).group(1)
        keys = [k.strip(" '\"") for k in fields.split(",")]
        return json.dumps({k: (["Entregable A"] if k in ("expected", "milestones") else f"Sugerencia para {k}") for k in keys})

    if "TAREA" in user:
        title = user.split("\n", 1)[0]
        if "ayuda" in title.lower() and "Ayuda para" not in title and "Respuesta de" not in user:
            return json.dumps({"status": "need_help", "help_request": {"department": "RESEARCH", "request": "Datos del mercado local"}})
        if "publica" in title.lower():
            return json.dumps({"status": "needs_approval", "sensitive_action": "publicar_externo",
                               "deliverable": "Borrador de publicación listo para revisar. " * 6, "summary": "Borrador listo"})
        if "corto" in title.lower():
            return json.dumps({"status": "done", "deliverable": "MALO", "summary": "x"})
        used = re.findall(r"\[Fuente: (.*?)\]", user)
        body = f"## Entregable\n\n{title}. " + "Trabajo detallado y concreto con pasos y conclusiones. " * 4
        if "Resultado recibido de" in user:
            body += "\n\nBasado en el resultado recibido del otro departamento."
        return json.dumps({"status": "done", "deliverable": body, "summary": "Hecho: " + title[:60],
                           "memory": "La empresa prioriza restaurantes de Lanzarote" if "Lanzarote" in user else None,
                           "sources": used})

    return "Respuesta directa de prueba."


# ---- Voz de pruebas para el protocolo AudioSocket (audio real por TCP, reconocimiento simulado) ----
import math
import struct

PHRASES = {1: "Hola, llamo por una factura de octubre", 2: "Quiero pedir información sobre vuestros servicios",
           3: "Necesito ayuda con mi pedido"}


def tone(amplitude: int, seconds: float, freq: float = 300.0) -> bytes:
    n = int(8000 * seconds)
    return b"".join(struct.pack("<h", int(amplitude * math.sin(2 * math.pi * freq * i / 8000))) for i in range(n))


def fake_stt(pcm: bytes, language=None):
    """Identifica qué «frase» envió el llamante por la amplitud de su audio (1000→1, 2000→2, 3000→3)."""
    import numpy as np
    a = np.frombuffer(pcm, dtype="<i2").astype("float32")
    peak = float(np.percentile(np.abs(a), 99)) if a.size else 0
    key = min(PHRASES, key=lambda k: abs(k * 1000 - peak))
    return {"text": PHRASES[key], "language": "es", "latency_s": 0.01}


def fake_tts(text: str, lang: str, voice=None) -> bytes:
    return tone(800, min(1.2, 0.02 * len(text)), freq=440)
