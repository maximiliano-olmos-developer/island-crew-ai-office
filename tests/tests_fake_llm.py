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

    if "Consulta interna de" in user:
        return json.dumps({"answer": "Sí: un reel corto de 20 segundos para Instagram encaja bien con esa campaña."})

    if "Has consultado internamente" in user:
        return json.dumps({"reply": "He hablado con nuestro productor de vídeo: un reel corto para Instagram encajaría muy bien."})

    if "Llamada entrante en tu extensión" in user:
        user = user.replace("Campos de tu respuesta: los indicados", "Campos de tu respuesta")
        ext = re.search(r"Llamada entrante en tu extensión (\d+)", user).group(1)
        last = user.rsplit("Cliente:", 1)[-1].split("\n", 1)[0].split("Campos de tu respuesta")[0].split("Responde SOLO JSON")[0].lower()  # solo la línea del cliente
        base = {"transfer_to": None, "end_call": False, "intents": []}
        if "marketing" in last and "campaña en" in last:  # imita el fallo real: el modelo intenta pasarla a otro departamento
            return json.dumps({**base, "reply": "Marketing está inactivo. Te paso con Atención al cliente.", "transfer_to": "SUPPORT",
                               "summary_for_transfer": "quiere una campaña de marketing"})
        if "factura" in last and ext != "700":
            return json.dumps({**base, "reply": "Te paso con Administración.", "transfer_to": "ADMIN", "intents": ["ADMIN"],
                               "summary_for_transfer": "el cliente pregunta por una factura de octubre"})
        if "persona " in last or last.rstrip().endswith("persona"):
            return json.dumps({**base, "reply": "Te paso con una persona del equipo.", "transfer_to": "HUMAN:1",
                               "summary_for_transfer": "quiere hablar con una persona"})
        if "web" in last and ext == "100":
            return json.dumps({**base, "reply": "Nuestro especialista web es la persona adecuada, te paso.", "transfer_to": "WEB",
                               "intents": ["WEB"], "summary_for_transfer": "quiere una web para su restaurante"})
        if "carta y reservas" in last:
            return json.dumps({**base, "reply": "Perfecto, con eso preparo el brief.", "intents": ["WEB"],
                               "brief": {"department": "WEB", "title": "Web restaurante Corralejo",
                                         "collected": {"negocio": "restaurante en Corralejo", "funciones": "carta y reservas",
                                                       "presupuesto": "desconocido"},
                                         "missing": ["dominio", "fotos"]}})
        if "vídeo" in last and ext == "400":
            return json.dumps({**base, "reply": "Déjame comprobarlo.", "consult": {"department": "VIDEO", "question": "¿Encaja un vídeo?"}})
        if "personal" in last and "marketing" in last:
            return json.dumps({**base, "reply": "Te paso con empleo y dejo nota a marketing.", "transfer_to": "HR",
                               "intents": ["HR", "MARKETING"], "summary_for_transfer": "restaurante que busca camarero y promoción"})
        return json.dumps({**base, "reply": "Entendido, lo reviso ahora mismo."})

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


def tone(amplitude: int, seconds: float, freq: float = 1000.0) -> bytes:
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
