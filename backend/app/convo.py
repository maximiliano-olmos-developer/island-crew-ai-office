"""Motor de conversación compartido (es/en/de): estado corto, resolución de referencias, no repetir preguntas y filtro anti-robot.
Determinista y sin llamadas extra al LLM (no añade latencia). Solo usa lo que el cliente ha dicho de verdad."""
import os
import re
from typing import Any, Dict, List, Optional

ENABLED = not os.environ.get("ICO_NO_CONVO")  # solo para comparar «antes/después» en el benchmark
FEE = 90  # tarifa base de reclutamiento por trabajador (cálculo orientativo; las condiciones de cobro no están definidas)

BUSINESS = {"hotel": r"hotel|aparthotel|resort|hostal|alojamiento|apartamentos", "restaurante": r"restaurant\w*|restaurante|chiringuito|pizzer\w+",
            "bar": r"\bbar\b|pub|cervecer\w+", "cafetería": r"cafeter\w+|caf[eé]\b|cafe\b|coffee", "beach club": r"beach ?club", "tienda": r"tienda|shop|store|laden"}
ROLES = {"camarero": r"camarer[oa]s?|waiters?|waitress\w*|kellner\w*|servicio de sala", "cocinero": r"cociner[oa]s?|cooks?|chefs?|k[oö]ch\w+",
         "recepcionista": r"recepcionistas?|receptionists?|empfang\w*|recepci[oó]n", "ayudante": r"ayudantes? de cocina|pinches?|kitchen ?hands?|k[uü]chenhilfe",
         "barman": r"barmans?|barristas?|bartenders?|camarer[oa]s? de barra"}
NUMW = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "doce": 12,
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
        "ein": 1, "eine": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10,
        "veinte": 20, "twenty": 20, "zwanzig": 20, "veintiocho": 28, "twenty-eight": 28, "achtundzwanzig": 28, "treinta": 30, "cincuenta": 50}
PLACES = r"corralejo|lajares|el cotillo|villaverde|puerto del rosario|caleta de fuste|morro jable|costa calma|gran tarec[oa]|c[oó]rdoba|lanzarote|fuerteventura|tarajalejo|la oliva|pájara|pajara"
TIMELINE = r"enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre|january|february|march|april|june|july|august|september|october|november|december|dezember|januar|verano|temporada|ma[ñn]ana|esta semana|ya mismo|inmediat\w+|pr[oó]ximo mes|summer|season|tomorrow|this week|asap|next month|sommer(saison)?|saison|morgen|diese woche"
TOPICS = {"recruitment": r"trabajador|personal|staff|camarer|contratar|selecci[oó]n|recruit|hire|mitarbeiter|personalvermittlung|empleado|plantilla",
          "centralita": r"centralita|recepcionista virtual|llamadas|call ?center|ai receptionist|telefonzentrale",
          "marketing": r"marketing|visibilidad|redes|publicidad|clientes nuevos|visibility|werbung",
          "web": r"p[aá]gina web|web\b|website|webseite",
          "job_seeker": r"busco trabajo|buscando trabajo|looking for (a )?job|i need a job|suche (eine )?arbeit|suche einen job|quiero trabajar"}
ASKS = {"rooms": r"habitaciones|rooms|zimmer", "workers": r"cu[aá]nt[oa]s .*(necesit|busc)|cu[aá]nt[oa]s (camarer|cociner|recepcion|ayudant|barman|personas|trabajador|empleados)|how many (people|staff|do you need)|wie viele", "role": r"qu[eé] (puestos|perfiles|tipo de (puesto|perfil))|which roles|which roles|what (kind of )?roles|welche positionen",
        "location": r"d[oó]nde|en qu[eé] zona|where|wo ", "experience": r"experiencia|experienced|erfahrung", "schedule": r"qu[eé] (turno|horario)|what (shift|hours)|welche schicht", "timeline": r"para cu[aá]ndo|cu[aá]ndo los|when do you|wann", "business": r"qu[eé] (tipo de )?negocio|tipo de (negocio|establecimiento)|what kind of business|welche art"}
ROBOT = re.compile(r"^\s*(ya (s[eé]|entiendo|veo)( que)?|entiendo perfectamente( que)?|entiendo que|gracias por (proporcionar|compartir|explicarme|tu informaci[oó]n)[^.,;:!?]*|"
                   r"seg[uú]n la informaci[oó]n que me has (proporcionado|dado)|en base a lo que me (acabas de )?(comentar|decir)|"
                   r"perm[ií]teme analizar tu solicitud|voy a proceder a|como inteligencia artificial|i understand that|thank you for providing[^.,;:!?]*|"
                   r"ich verstehe, dass)[\s,.:;-]*", re.I)


def _num(tok: str) -> Optional[int]:
    tok = tok.lower().strip()
    return int(tok) if tok.isdigit() else NUMW.get(tok)


def new_state() -> Dict[str, Any]:
    return {"slots": {}, "workers": {}, "topic": None, "asked": [], "last_ask": None, "turns": 0, "refs": []}


def _last_ask(agent_text: str) -> Optional[str]:
    t = (agent_text or "").lower()
    q = t[t.rfind("¿"):] if "¿" in t else t[-120:]
    for k, rx in ASKS.items():
        if re.search(rx, q):
            return k
    return None


def update(state: Optional[Dict[str, Any]], user_text: str, last_agent_text: str = "") -> Dict[str, Any]:
    """Actualiza el estado con lo que dijo el cliente. Un número suelto se asigna a lo último que se le preguntó."""
    s = state or new_state()
    t = (user_text or "").lower()
    s["turns"] += 1
    s["lang"] = detect_lang(user_text, s.get("lang"))
    if PRICEQ.search(user_text or ""):
        s["price_asked"] = True
    ask = _last_ask(last_agent_text) or s.get("last_ask")
    for name, rx in BUSINESS.items():
        if re.search(rx, t):
            s["slots"]["business"] = name
    m = re.search(PLACES, t)
    if m:
        s["slots"]["location"] = m.group(0).title()
    m = re.search(TIMELINE, t)
    if m:
        s["slots"]["timeline"] = m.group(0)
    mr = re.search(r"(\d+|[a-zñ\-]+)\s+(?:habitaciones|rooms|zimmer)\b", t)
    if mr and _num(mr.group(1)):
        s["slots"]["rooms"] = _num(mr.group(1))
    for k, rx in TOPICS.items():
        if re.search(rx, t):
            s["topic"] = k if k != "job_seeker" else "job_seeker"
    corr = re.search(r"\b(mejor|en realidad|no,? (solo|solamente)|solo|solamente|actually|make it|only|eigentlich|nur|doch)\b", t)
    add = re.search(r"\b(a[ñn]ade|a[ñn]adir|tambi[eé]n|adem[aá]s|otros?|m[aá]s|add|also|more|zus[aä]tzlich|auch|noch)\b", t)
    cm = re.search(r"\b(\d+|" + "|".join(sorted((k for k in NUMW if k.isalpha()), key=len, reverse=True)) + r")\b", t)
    if corr and cm and not any(re.search(rx, t) for rx in ROLES.values()) and s["workers"]:
        s["workers"][s["active_role"] if s.get("active_role") in s["workers"] else list(s["workers"])[-1]] = _num(cm.group(1))
        s.setdefault("changes", []).append("corrección de cantidad")
    found = False
    for role, rx in ROLES.items():
        for mm in re.finditer(r"(?:(\d+|\w+)\s+)?(?:" + rx + ")", t):
            n = _num(mm.group(1)) if mm.group(1) else None
            if n is not None or mm.group(0):
                prev = s["workers"].get(role)
                if prev and add and not corr and n:  # (prev None = sin cantidad todavía: se trata como sustitución)
                    s["workers"][role] = prev + n  # «otros dos camareros» / «dos más» = suma
                    s.setdefault("changes", []).append(f"suma {n} {role}")
                else:
                    s["workers"][role] = n or prev  # «mejor tres», «solo un cocinero» = sustituye; sin cantidad dicha queda sin definir (None)
                s["active_role"] = role
                found = True
    if found and "workers" not in s["asked"]:
        s["asked"].append("workers")
    mm2 = re.fullmatch(r"\s*(?:y\s+)?(\w+)\s+m[aá]s[.!]?\s*", t)
    if mm2 and _num(mm2.group(1)) and s["workers"]:
        r = s.get("active_role") or list(s["workers"])[-1]
        s["workers"][r] = (s["workers"][r] or 0) + _num(mm2.group(1))
    bare = re.fullmatch(r"\s*(\d+|[a-zñáéíóúü\-]+)\s*[.!]?\s*", t)
    pend = [r for r, v in s["workers"].items() if v is None]
    if bare and _num(bare.group(1)) is not None and (ask in ("rooms", "workers") or pend):
        if ask not in ("rooms", "workers"):
            ask = "workers"
        n = _num(bare.group(1))
        if ask == "rooms":
            s["slots"]["rooms"] = n
        elif ask not in ("rooms",) and ask != "workers" and not s["workers"]:
            pass
        else:
            r = pend[-1] if pend else (s.get("active_role") or next(iter(s["workers"]), "trabajador"))
            s["workers"][r] = n
    s["last_ask"] = ask
    if ask and ask not in s["asked"]:
        s["asked"].append(ask)
    return s


def total_workers(s: Dict[str, Any]) -> int:
    return sum(v for v in s["workers"].values() if isinstance(v, int))


def resolve(s: Dict[str, Any], user_text: str) -> List[str]:
    """Referencias del último mensaje → pistas para el modelo (nunca inventa precios fuera de la tarifa base)."""
    t = (user_text or "").lower()
    hints: List[str] = []
    if re.search(r"cu[aá]nto (cuesta|me costar|vale|cobr)|how much|what('s| is) the (price|cost)|was kostet|wie teuer|\bprecio\b", t):
        if s.get("topic") == "recruitment" or s["workers"]:
            n = total_workers(s)
            hints.append("«cuánto» = precio del servicio de selección de personal: tarifa base 90 € por trabajador posicionado"
                         + (f" ({n} trabajadores ≈ {n * FEE} € como cálculo orientativo, no presupuesto cerrado)" if n else "") + ". No inventes descuentos ni otras condiciones.")
        elif s.get("topic"):
            hints.append(f"«cuánto» se refiere al tema actual ({s['topic']}). Si no tienes precio verificado, dilo con naturalidad y ofrece pasar con ventas.")
        else:
            hints.append("«cuánto» es ambiguo: pregunta con naturalidad a qué servicio se refiere (selección de personal, centralita, marketing).")
    if re.search(r"\b(y si necesito|y tambi[eé]n|tambi[eé]n necesito|adem[aá]s|and if i also|und wenn ich auch)\b", t):
        hints.append("Lo nuevo se SUMA a lo ya hablado en la misma conversación; no empieces de cero.")
    if re.search(r"\b(eso|esos|esas|lo|la|ellos|all[ií]|ese servicio|that|those|it|there|das|dort|die)\b", t) and s.get("topic"):
        hints.append(f"Los pronombres del cliente se refieren al tema actual ({s['topic']}) y a lo último dicho.")
    if re.search(r"pens[aá]rmelo|pensarlo|lo pienso|let me think|think about it|ich überlege|überlegen", t):
        hints.append("El cliente quiere pensarlo: responde con naturalidad que no hay prisa y que puede volver cuando quiera, sin presionar ni repetir la venta.")
    return hints


def state_block(s: Dict[str, Any], user_text: str) -> str:
    """Bloque compacto para el prompt de este turno."""
    known = []
    for k, v in s["slots"].items():
        known.append(f"{k}={v}")
    for r, n in s["workers"].items():
        known.append(f"{r}s={n}")
    if s.get("topic"):
        known.append(f"tema={s['topic']}")
    lines = []
    if s.get("lang"):
        lines.append(f"IDIOMA DEL CLIENTE: {LANG_NAME[s['lang']]}. Responde SOLO en {LANG_NAME[s['lang']]}.")
    if UNDEFINED.search(user_text or ""):
        lines.append("Nota interna: lo que pregunta (garantías, sustituciones, devoluciones, descuentos, IVA, contrato) NO está definido: di con naturalidad que lo confirma el equipo; no inventes condiciones.")
    if known:
        lines.append("Ya sabes (NO lo vuelvas a preguntar ni lo repitas en voz alta): " + ", ".join(known) + ".")
    n = total_workers(s)
    if n:
        det = " + ".join(f"{v} {k}{'s' if v != 1 else ''}" for k, v in s["workers"].items() if isinstance(v, int))
        lines.append(f"Cálculo vigente (hecho por el sistema, úsalo tal cual si preguntan el precio): {det} = {n} perfiles → {n * FEE} € de tarifa base (90 € por trabajador posicionado; sin otras condiciones definidas).")
    for h in resolve(s, user_text):
        lines.append("Nota interna (no la menciones ni la cites): " + h)
    if s.get("asked"):
        lines.append("Ya has preguntado por: " + ", ".join(s["asked"]) + ". Pasa a lo siguiente útil.")
    return "\n".join(lines)


STYLE = ("ESTILO HABLADO: responde como una persona al teléfono, no como un informe. 1-2 frases cortas, una sola idea y como mucho UNA pregunta. "
         "No repitas lo que acaba de decir el cliente ni su nombre en cada turno; usa pronombres y referencias naturales (eso, ahí, esos). "
         "No empieces con «Entiendo que», «Perfecto, necesitas…» ni resúmenes de lo que acaba de decir; no cierres con «¿necesitas más información?»: haz la siguiente pregunta útil o termina. Si preguntan algo sin condición definida (devoluciones, sustituciones, garantías), di con naturalidad que eso aún no está definido y lo confirma el equipo. Cálido y profesional; si surge algo gracioso puedes reírte con un «ja, ja» breve, sin exagerar. "
         "Responde en el idioma en que te habla el cliente (es, en, de) y cambia de idioma con él sin avisar. Si te interrumpe o cambia de tema, sigue lo que dice ahora.")


def clean(reply: str, s: Optional[Dict[str, Any]] = None, user_text: str = "") -> str:
    """Filtro determinista: quita muletillas robóticas iniciales, el eco del mensaje del cliente y preguntas sobre datos ya conocidos."""
    r = (reply or "").strip()
    for _ in range(2):
        r2 = ROBOT.sub("", r, count=1).lstrip()
        if r2 and r2 != r:
            r = r2[0].upper() + r2[1:]
    sents = re.split(r"(?<=[.!?])\s+", r)
    if s and len(sents) > 1:
        keep = []
        for sent in sents:
            if "?" in sent:
                q = sent.lower()
                dup = ("location" in s["slots"] and re.search(r"d[oó]nde|en qu[eé] zona|where|wo ", q)) or \
                      ("business" in s["slots"] and re.search(r"qu[eé] (tipo de )?negocio|what kind of business", q)) or \
                      ("rooms" in s["slots"] and re.search(r"habitaciones|rooms", q))
                if dup:
                    continue
            keep.append(sent)
        if keep:
            sents = keep
    known = set()
    if s:
        for v in list(s["slots"].values()) + list(s["workers"]):
            known |= set(re.findall(r"\w+", str(v).lower()))
        known |= {k + "s" for k in s["workers"]} | {k + "es" for k in s["workers"]}
        known |= {w for w, nv in NUMW.items() if nv in s["workers"].values()} | {str(nv) for nv in s["workers"].values()}
    stop = {"el","la","los","las","un","una","de","en","para","y","a","que","tu","tus","su","con","por","the","a","an","for","in","and","your","ein","eine","der","die","das","für","und","ihr","su","es","son","necesitas","buscas","tienes","tiene","quieres","ya","entiendo","estás","estas","great","hear","from","ich","verstehe","sie","perfecto","vale","genial","claro","entendido","ok","okay","great","got","alles","klar","verstanden","also"}
    hist = set(re.findall(r"\w+", (user_text or "").lower())) | known
    kept = []
    for i, sent in enumerate(sents):
        words = [w for w in re.findall(r"\w+", sent.lower()) if w not in stop]
        if i < len(sents) - 1 and "?" not in sent and not re.search(r"\d+\s*€|€|\d{3}", sent) and words and sum(w in hist for w in words) / len(words) >= 0.75:
            continue  # frase de puro eco de lo ya dicho
        kept.append(sent)
    if kept:
        sents = kept
    ut = set(re.findall(r"\w+", (user_text or "").lower()))
    if len(ut) >= 4 and len(sents) > 1:  # eco: la primera frase repite casi todo lo que dijo el cliente
        w = set(re.findall(r"\w+", sents[0].lower()))
        if w and len(w & ut) / len(w) > 0.7:
            sents = sents[1:]
    return " ".join(sents).strip() or (reply or "").strip()


# ---------------------------------------------------------------- idioma, términos sin definir, comprobación de importes, habla anticipada
LANG_WORDS = {"en": r"\b(the|and|i|you|need|have|how|much|what|looking|staff|for|we|can|it|let me|think|about|please|hello|waiters?|cooks?)\b",
              "de": r"\b(ich|und|der|die|das|nicht|ein|eine|brauche|habe|suche|für|was|wie|kostet|mitarbeiter|kellner|k[oö]che|bitte|hallo|wir|sie|auch)\b",
              "es": r"\b(el|la|los|las|y|que|necesito|tengo|busco|para|cu[aá]nto|hola|por|con|una|un|quiero|camareros|tambi[eé]n|vale)\b"}
PRICEQ = re.compile(r"cu[aá]nto (cuesta|me costar|vale|cobr|saldr)|how much|what.{0,12}(price|cost)|was kostet|wie teuer|\\bprecio\\b", re.I)
LANG_NAME = {"es": "español", "en": "inglés", "de": "alemán"}


def detect_lang(text: str, prev: Optional[str] = None) -> Optional[str]:
    """Idioma del último mensaje por palabras funcionales (es/en/de); si no hay evidencia, se mantiene el anterior."""
    t = (text or "").lower()
    sc = {k: len(re.findall(rx, t)) for k, rx in LANG_WORDS.items()}
    if re.search(r"[äöüß]", t):
        sc["de"] += 1
    if re.search(r"[¿¡ñáéíóú]", t):
        sc["es"] += 1
    best = max(sc, key=sc.get)
    return best if sc[best] > 0 and list(sc.values()).count(sc[best]) == 1 else prev


UNDEFINED = re.compile(r"garant|devol|reembols|sustitu|reempla|si (uno|alguien|el trabajador) se (va|marcha)|si se (va|marcha)|descuent|iva\b|vat\b|factur|contrato|refund|replac|guarantee|discount|if one leaves|erstattung|ersatz|garantie|rabatt|mwst|wenn einer geht", re.I)
CLAIM = re.compile(r"garant|devol|reembols|descuent|gratis|sin coste|sustitu|reposici|reposition|reempla|iva\b|refund|replac|discount|free of charge|erstatt|ersatz|rabatt|kostenlos", re.I)
SAFE = {"es": "Eso todavía no lo tengo definido; lo confirma el equipo y te lo digo con seguridad. ¿Seguimos con lo demás?",
        "en": "I don't have that defined yet; the team will confirm it so I don't promise anything wrong. Shall we carry on?",
        "de": "Das ist noch nicht festgelegt; das bestätigt das Team, damit ich nichts Falsches verspreche. Machen wir weiter?"}
MONEY = {"es": "Por {n} {w} serían {t} € como cálculo base (90 € por trabajador posicionado); el resto de condiciones aún no está definido.",
         "en": "For {n} {w} it would be {t} € as a base calculation (90 € per positioned worker); the other terms aren't defined yet.",
         "de": "Für {n} {w} wären es {t} € als Basisberechnung (90 € pro vermitteltem Mitarbeiter); die übrigen Bedingungen sind noch nicht festgelegt."}
WORD = {"es": ("trabajador", "trabajadores"), "en": ("worker", "workers"), "de": ("Mitarbeiter", "Mitarbeiter")}


def guard(reply: str, s: Optional[Dict[str, Any]], user_text: str, lang: Optional[str] = None) -> str:
    """Comprobaciones de hechos: no inventar políticas sin definir y no dar importes distintos al cálculo del sistema."""
    lang = lang if lang in SAFE else "es"
    r = reply or ""
    if UNDEFINED.search(user_text or "") and CLAIM.search(r) and not re.search(r"no (lo )?(tengo|est[aá]) definid|confirm|not defined|noch nicht", r, re.I):
        return SAFE[lang]
    if UNDEFINED.search(user_text or "") and not re.search(r"no (lo )?(tengo|est[aá]) definid|confirm|not defined|noch nicht|nicht festgelegt", r, re.I):
        return SAFE[lang]
    n = total_workers(s) if s else 0
    follow = bool(s and s.get("price_asked") and re.search(r"tambi[eé]n|y si|adem[aá]s|m[aá]s|solo|mejor|also|more|instead|auch|noch|nur|statt", user_text or "", re.I))
    if n and (PRICEQ.search(user_text or "") or follow) and not re.search(r"€|euro", r, re.I):
        return MONEY[lang].format(n=n, w=WORD[lang][0 if n == 1 else 1], t=n * FEE)
    if n:
        amounts = [int(x.replace(".", "")) for x in re.findall(r"(\d[\d.]*)\s*(?:€|euros?|eur)", r, re.I)]
        if amounts and any(a not in (FEE, n * FEE) for a in amounts):
            w = WORD[lang][0 if n == 1 else 1]
            return MONEY[lang].format(n=n, w=w, t=n * FEE)
    return r


def is_echo(sentence: str, s: Optional[Dict[str, Any]], user_text: str) -> bool:
    """¿La frase solo repite lo que el cliente ya dijo o lo que ya se sabe (sin pregunta ni importe)?"""
    if "?" in sentence or "€" in sentence or re.search(r"\d{3}", sentence):
        return False
    return clean(sentence + " x?", s, user_text).strip() == "x?"


def speakable(partial: str, s: Optional[Dict[str, Any]], user_text: str) -> str:
    """Primera frase COMPLETA de la respuesta a medio generar que no sea eco (para empezar a hablar antes sin decir el eco)."""
    done = partial.endswith("\x00")
    p = partial.rstrip("\x00")
    parts = [x.strip() for x in re.findall(r".+?[.!?…](?:\s|$)", p, re.S)]
    tail = p[len("".join(re.findall(r".+?[.!?…](?:\s|$)", p, re.S))):].strip()
    if done and tail:
        parts.append(tail)
    for x in parts:
        if len(x) >= 12 and not is_echo(x, s, user_text):
            return x
    return ""


# ---------------------------------------------------------------- Fase 3: quién llama y qué falta (contexto conversacional, NO permisos)
PERSONAL = re.compile(r"\bmaximiliano\b|\bolmos\b|est[aá] (él )?disponible|estar[aá] disponible|is he available|is (maximiliano|max) available|ist er (verf[uü]gbar|frei)|su (cv|curr[ií]culum|perfil|experiencia)\b|his (cv|resume|experience)|sein (lebenslauf|profil)", re.I)
GOALS = {"employer": ["business", "location", "workers", "timeline"],
         "worker": ["w_experience", "location", "w_availability", "w_housing"],
         "marketing_client": ["business", "m_goal", "location"],
         "personal_inquiry": []}
GOAL_TEXT = {"business": "qué tipo de negocio tiene", "location": "en qué zona está", "workers": "qué puestos y cuántas personas necesita", "timeline": "para cuándo",
             "w_experience": "en qué tiene experiencia", "w_availability": "cuándo podría empezar", "w_housing": "si tiene alojamiento por la zona", "m_goal": "qué quiere conseguir (más clientes, web, redes…)"}
ROLE_LABEL = {"employer": "negocio que busca personal", "worker": "persona que busca trabajo", "marketing_client": "negocio interesado en marketing",
              "personal_inquiry": "consulta profesional sobre una persona concreta (reclutador/empresa)", "unknown": "aún no se sabe"}


SELF_ID = re.compile(r"\b(soy|me llamo|mi nombre es|puedes llamarme|ll[aá]mame|soy yo|my name is|i am|i'm|ich bin|ich hei[sß]e)\s*(yo)?,?\s*(el |la )?(maximiliano|max)(\s+olmos(\s+s[aá]nchez)?)?\b|\bmaximiliano( olmos( s[aá]nchez)?)?,?\s*(encantado|s[ií]|mucho gusto)\b", re.I)
HANGUP = re.compile(r"\b(cuelga|corta(r|s)?( tú)?( la)? llamada|cortes tú la llamada|colgar|termina(r)? la llamada|hasta luego|adi[oó]s|nada m[aá]s,? gracias|eso es todo|bye|goodbye|auf wiedersehen|tsch[uü]ss)\b", re.I)


def wants_hangup(text: str) -> bool:
    """El llamante pide colgar o se despide: la llamada debe terminar, no seguir preguntando."""
    return bool(HANGUP.search(text or ""))


def infer_role(s: Dict[str, Any], t: str) -> str:
    """Rol conversacional del llamante. Orienta el diálogo; NUNCA cambia identidad, permisos ni conocimiento accesible."""
    if PERSONAL.search(SELF_ID.sub(" ", t)) or s.get("role") == "personal_inquiry" and not SELF_ID.search(t):
        return "personal_inquiry"
    topic = s.get("topic")
    if topic == "job_seeker":
        return "worker"
    if topic == "recruitment":
        return "employer"
    if topic == "web" and (re.search(r"(saber|conocer|ver|cu[aá]l|d[oó]nde|direcci[oó]n|enlace|visitar|entrar)\b.{0,30}\b(web|p[aá]gina)", t, re.I) or not re.search(r"(necesito|quiero|queremos|busco|hacer|crear|tener|dise[ñn]ar|renovar|presupuesto|precio|cu[aá]nto)\b.{0,40}\b(web|p[aá]gina|tienda online)|(need|want|build|create) .{0,30}(website|web)", t, re.I)):
        return s.get("role") or "unknown"  # «la página web» de Island Crew como consulta de información NO convierte al llamante en cliente de marketing
    if topic in ("marketing", "web", "centralita"):
        return "marketing_client"
    if s["workers"]:
        return "employer"
    return s.get("role") or "unknown"


def _track_goals(s: Dict[str, Any], t: str) -> None:
    sl = s["slots"]
    if re.search(r"experiencia|he trabajado|trabaj[eé] (de|en)|hosteler[ií]a|camarer[oa] (desde|durante)|experience|erfahrung", t):
        sl.setdefault("w_experience", "dicha")
    if re.search(r"disponibilidad|disponible|puedo empezar|podr[ií]a empezar|empezar (ya|ahora|ma[ñn]ana)|inmediat|start (tomorrow|now|immediately)|sofort", t):
        sl.setdefault("w_availability", "dicha")
    if re.search(r"alojamiento|vivienda|donde (vivir|dormir)|accommodation|unterkunft", t):
        sl.setdefault("w_housing", "mencionado")
    if re.search(r"m[aá]s clientes|visibilidad|redes sociales|publicidad|posicionamiento|more customers|social media|mehr kunden", t):
        sl.setdefault("m_goal", "dicho")


def missing_goal(s: Dict[str, Any]) -> Optional[str]:
    role = s.get("role")
    hits = s.setdefault("goal_hits", {})
    for g in GOALS.get(role, []):
        if g == "workers" and (s["workers"] or s["slots"].get("workers")):
            continue
        if g not in s["slots"] and hits.get(g, 0) < 2:  # si ya se pidió dos veces y no responde, no se insiste: se pasa al siguiente dato
            return g
    return None


_update0 = update


def update(state: Optional[Dict[str, Any]], user_text: str, last_agent_text: str = "") -> Dict[str, Any]:  # noqa: F811
    s = _update0(state, user_text, last_agent_text)
    t = (user_text or "").lower()
    _track_goals(s, t)
    prev = s.get("role")
    s["role"] = infer_role(s, t)
    if prev and prev != s["role"]:
        s.setdefault("changes", []).append(f"rol {prev}→{s['role']}")  # cambio de tema: se conserva todo lo dicho
    s["next_goal"] = missing_goal(s)
    if s["next_goal"]:
        s["goal_hits"][s["next_goal"]] = s["goal_hits"].get(s["next_goal"], 0) + 1
    return s


_block0 = state_block


def state_block(s: Dict[str, Any], user_text: str) -> str:  # noqa: F811
    base = _block0(s, user_text)
    role = s.get("role") or "unknown"
    extra = []
    if role != "unknown":
        extra.append(f"Rol del llamante (inferido de la conversación; no cambia tus permisos): {ROLE_LABEL[role]}.")
    if role == "personal_inquiry":
        extra.append("Esta consulta es sobre una persona concreta. NO tienes acceso a su perfil profesional, disponibilidad ni datos personales: no confirmes ni niegues experiencia, "
                     "disponibilidad ni interés. Di con naturalidad que tomas nota y que le avisarás para que responda; pregunta, de UNA en UNA, empresa, puesto y cómo contactar. "
                     "Si te preguntan si eres una IA, dilo con naturalidad.")
    elif s.get("next_goal"):
        extra.append(f"Primero responde a lo que el cliente acaba de decir o preguntar. Solo si encaja, añade UNA pregunta sobre este dato que falta: {GOAL_TEXT[s['next_goal']]}.")
    return (base + "\n" + "\n".join(extra)).strip() if extra else base


def keeps_conversation(s: Optional[Dict[str, Any]], department: str, explicit_request: bool) -> bool:
    """¿Debe seguir hablando el mismo agente (sin transferir) aunque el modelo proponga pasar la llamada?
    Trabajadores y empresas que buscan personal los atiende Recepción/Ventas directamente; solo se transfiere si el cliente lo pide."""
    return bool(s) and not explicit_request and department in ("RECEPTION", "SALES") and s.get("role") in ("worker", "employer", "personal_inquiry")


VACANCY = re.compile(r"(tenemos|hay|existen|disponemos de|we have|there are|wir haben|es gibt)\s+(ya\s+)?(algunas?|varias?|muchas?|bastantes?|some|several|many|einige|viele)?\s*(ofertas?|oportunidades|vacantes?|puestos|openings|vacancies|jobs|stellen)", re.I)
NO_VACANCY = {"es": "Ahora mismo no puedo asegurarte ofertas concretas. Lo mejor es completar tu perfil en la app y el equipo te avisa cuando encaje algo. ¿Quieres que lo anote?",
              "en": "I can't promise specific openings right now. The best step is to complete your profile in the app and the team will let you know when something fits. Shall I note that down?",
              "de": "Konkrete Stellen kann ich dir im Moment nicht zusichern. Am besten vervollständigst du dein Profil in der App, und das Team meldet sich, wenn etwas passt. Soll ich das notieren?"}
_guard0 = guard


def guard(reply: str, s: Optional[Dict[str, Any]], user_text: str, lang: Optional[str] = None) -> str:  # noqa: F811
    r = _guard0(reply, s, user_text, lang)
    if s and s.get("role") == "worker" and VACANCY.search(r):
        return NO_VACANCY[lang if lang in NO_VACANCY else "es"]  # nunca se inventan ofertas ni vacantes
    return r


# ---- Fase 3.2: respuestas cortas ligadas a la pregunta activa, correcciones de turno, rol declarado ----
SCHED = re.compile(r"\b(por la |en la |de |turno de |de la )?(ma[ñn]ana|tarde|noche)\b|morning|afternoon|evening|night shift|vormittag|nachmittag|abend", re.I)
SCHED_WORD = re.compile(r"(?:por la |en la |de la |turno de |de )(ma[ñn]ana|tarde|noche)|\b(tarde|noche|morning|afternoon|evening)\b|(vormittag|nachmittag|abend)", re.I)
OWNER = re.compile(r"\bsoy (el |la )?(director|directora|gerente|due[ñn][oa]|propietari[oa]|responsable|jefe|jefa|encargad[oa]) (de|del)\b|i('m| am) (a |the )?(hotel |restaurant )?(manager|owner)|ich bin (der |die )?(leiter|inhaber|besitzer|manager)", re.I)
YES = re.compile(r"^\s*(s[ií]|claro|por supuesto|yes|yeah|ja)\b", re.I)
NO = re.compile(r"^\s*(no|nope|nein)\b", re.I)
UNSURE = re.compile(r"no (estoy )?(seguro|segura)|not sure|no s[eé]|nicht sicher|puede ser|quiz[aá]s?", re.I)
_update1 = update


def update(state: Optional[Dict[str, Any]], user_text: str, last_agent_text: str = "") -> Dict[str, Any]:  # noqa: F811
    s = _update1(state, user_text, last_agent_text)
    t = (user_text or "").lower()
    ask = s.get("last_ask")
    q = (last_agent_text or "").lower()
    # «Tres» tras «¿Cuántos camareros…?» es tres camareros, no «trabajador»
    if "trabajador" in s["workers"] and len(s["workers"]) >= 1:
        for role, rx in ROLES.items():
            if re.search(rx, q):
                s["workers"][role] = s["workers"].pop("trabajador"); s["active_role"] = role; break
    m = SCHED_WORD.search(t)
    if m and (ask in ("timeline", "schedule") or "turno" in t or "horario" in t or re.search(r"por la|de la|turno", t)):
        val = next(g for g in m.groups() if g).lower().replace("ñ", "n")
        old = s["slots"].get("schedule")
        s["slots"]["schedule"] = {"manana": "mañana"}.get(val, val)
        if old and old != s["slots"]["schedule"]:
            s.setdefault("changes", []).append(f"horario {old}→{s['slots']['schedule']}")
        if s["slots"].get("timeline") in ("mañana", "manana"):
            s["slots"].pop("timeline", None)  # «por la mañana» respondía al horario, no a «mañana = día siguiente»
    if ask == "experience" or re.search(r"experiencia", q):
        if UNSURE.search(t): s["slots"]["experience"] = "no seguro"
        elif YES.search(t): s["slots"]["experience"] = "sí"
        elif NO.search(t): s["slots"]["experience"] = "no"
    mo = OWNER.search(t)
    if mo:
        s["role"] = "employer"
        for name, rx in BUSINESS.items():
            if re.search(rx, t): s["slots"]["business"] = name
    return s

# ---- Fase 3.2: cargo y años de experiencia ligados a la pregunta activa ----
CARGO = re.compile(r"\b(director|directora|gerente|due[ñn][oa]|propietari[oa]|responsable|jefe|jefa|encargad[oa]|manager|owner)\b", re.I)
YEARS = re.compile(r"\b(\d+|" + "|".join(sorted((k for k in NUMW if k.isalpha()), key=len, reverse=True)) + r")\s+a[ñn]os?\b|\b(\d+)\s+years?\b", re.I)
_update2 = update


def update(state: Optional[Dict[str, Any]], user_text: str, last_agent_text: str = "") -> Dict[str, Any]:  # noqa: F811
    snap = dict(state["workers"]) if state and state.get("workers") else {}
    s = _update2(state, user_text, last_agent_text)
    t, q = (user_text or "").lower(), (last_agent_text or "").lower()
    bn = re.fullmatch(r"\s*(?:\w+ )?(\d+|[a-zñáéíóúü\-]+)\s*[.!]?\s*", t)
    if bn and _num(bn.group(1)) is not None:  # número suelto: va al puesto de la pregunta, sin tocar los demás
        for role, rx in ROLES.items():
            if re.search(rx, q):
                s["workers"] = {**snap, role: _num(bn.group(1))}; s["active_role"] = role; break
    my = YEARS.search(t)
    if my and ("experiencia" in q or s.get("last_ask") == "experience" or "experiencia" in t):
        s["slots"]["experience"] = f"{_num(my.group(1) or my.group(2)) or (my.group(1) or my.group(2))} años"
    if re.search(r"cargo|puesto tienes|a qu[eé] te dedicas|qu[eé] haces", q) or OWNER.search(t):
        mc = CARGO.search(t)
        if mc:
            s["slots"]["cargo"] = mc.group(1) + (" de " + s["slots"]["business"] if s["slots"].get("business") else "")
            if s["slots"].get("business") or "hotel" in s["slots"].get("cargo", ""):
                s["role"] = "employer"
    return s

# ---- Maya: captación de trabajadores (menos preguntas, un solo siguiente paso: registrarse y completar CV en la web) ----
WEB = "islandcrew.es"  # dominio verificado por el propietario; la ruta exacta del registro NO está verificada → no se inventa
GOALS["worker"] = []  # el CV y los datos se rellenan en la web, no por teléfono
TOPICS["job_seeker"] = TOPICS["job_seeker"] + r"|trabajo de |necesito (un )?trabajo|trabajar de|busco (un )?empleo|curr[ií]culum|\bcv\b|apuntarme|registrarme|looking for work|suche arbeit"
WORKER_RULES = (
    "LLAMADA DE TRABAJADOR (reglas de Maya): NO es una entrevista. Responde primero a lo que pregunta, en 1-2 frases. "
    f"Qué es Island Crew: plataforma que conecta a trabajadores de hostelería con negocios que buscan personal; el trabajador crea su perfil y su currículum en la web ({WEB}) y los negocios pueden conocerlo. "
    "Es gratis para el trabajador. Único siguiente paso: registrarse en la web y completar perfil y currículum desde allí (no por teléfono). "
    "NO preguntes experiencia, años, zona, disponibilidad, alojamiento, edad ni datos del currículum: los rellena en la web. Como mucho UNA pregunta y solo si es imprescindible. "
    "NO inventes vacantes, empresas, sueldos ni promesas de contratación; nunca digas «necesitamos» ni «hay ofertas de» un puesto concreto: di que prefieres no asegurar una vacante sin comprobarla y que lo mejor es tener el perfil completo. "
    "Si ya quiere registrarse, deja de vender y guíalo. Si no tiene tiempo o internet, dile que puede hacerlo después desde la web. No repitas la invitación más de dos veces. No transfieras la llamada.")
_block_maya = state_block


def state_block(s: Dict[str, Any], user_text: str) -> str:  # noqa: F811
    base = _block_maya(s, user_text)
    # reglas fijas PRIMERO: así Ollama reutiliza ese tramo entre turnos y solo relee lo que cambia (estado, historia)
    return (WORKER_RULES + "\n" + base).strip() if s.get("role") == "worker" else base


VACANCY = re.compile(r"(necesitamos|buscamos|se necesitan?|hay demanda de|contratamos|tenemos|hay|existen|disponemos de|we have|there are|wir haben|es gibt)\s+(ya\s+)?(algunas?|varias?|muchas?|bastantes?|some|several|many|einige|viele)?\s*"
                     r"(ofertas?|oportunidades|vacantes?|puestos|openings|vacancies|jobs|stellen|camareros|cocineros|recepcionistas|ayudantes|barmans|chefs)", re.I)
NO_VACANCY = {"es": f"No quiero asegurarte una vacante concreta sin comprobarla. Lo mejor es que te registres en {WEB} y completes tu perfil y tu currículum, así las empresas pueden conocerte.",
              "en": f"I'd rather not promise a specific opening without checking it. The best step is to register at {WEB} and complete your profile and CV so businesses can find you.",
              "de": f"Ich möchte keine konkrete Stelle zusichern, ohne sie zu prüfen. Am besten registrierst du dich auf {WEB} und vervollständigst dein Profil und deinen Lebenslauf."}
TOPICS["job_seeker"] += r"|hay (trabajo|ofertas|vacantes|curro)|c[oó]mo me registro|crear (mi )?(perfil|cv)|es gratis|tengo que pagar|no tengo (cv|curr[ií]culum)|are there (any )?jobs|gibt es (jobs|arbeit)"

# ---- Maya: pulido determinista de la respuesta a trabajadores ----
CTA = {"es": f"Lo mejor es que te registres en {WEB} y completes tu perfil y tu currículum; así las empresas pueden conocerte.",
       "en": f"The best step is to register at {WEB} and complete your profile and CV so businesses can find you.",
       "de": f"Am besten registrierst du dich auf {WEB} und vervollständigst dein Profil und deinen Lebenslauf."}
LATER = {"es": f"Sin problema: cuando te venga bien, entra en {WEB} y completa tu perfil y tu currículum.",
         "en": f"No problem: whenever it suits you, go to {WEB} and complete your profile and CV.",
         "de": f"Kein Problem: wenn es dir passt, geh auf {WEB} und vervollständige dein Profil und deinen Lebenslauf."}
FILLER_OPEN = re.compile(r"^\s*(genial|perfecto|claro|entendido|great|sure)?[,!. ]*(ya tenemos eso|ya lo tengo|ya tenemos tu[^.!?]*)[.!]\s*", re.I)
FILLER_Q = re.compile(r"[^.!?¿]*¿\s*(necesitas ayuda con algo m[aá]s|ya est[aá]s en buenas manos|algo m[aá]s|puedo ayudarte en algo m[aá]s|anything else)[^?]*\?", re.I)
ASK_INFO = re.compile(r"cu[eé]ntame|cu[eé]ntanos|podr[ií]as (contarme|decirme)|puedes (contarme|decirme)|tu experiencia|tus preferencias|tell me (about|more)", re.I)
UNSUPPORTED = re.compile(r"no tenemos alojamiento|tenemos alojamiento|notificaci[oó]n|te avisamos cuando|te avis(o|aremos) cuando|te aseguro que (encontrar|conseguir)", re.I)
_guard_maya = guard


def guard(reply: str, s: Optional[Dict[str, Any]], user_text: str, lang: Optional[str] = None) -> str:  # noqa: F811
    r = _guard_maya(reply, s, user_text, lang)
    if not s or s.get("role") != "worker":
        return r
    L = lang if lang in CTA else "es"
    t = (user_text or "").lower()
    r = FILLER_OPEN.sub("", r)
    r = FILLER_Q.sub("", r).strip()
    if UNSUPPORTED.search(r) and not re.search(r"alojamiento", t):
        r = CTA[L]
    elif UNSUPPORTED.search(r):
        r = ("Sobre alojamiento no te puedo asegurar nada ahora mismo. " if L == "es" else "I can't promise anything about accommodation right now. " if L == "en" else "Zur Unterkunft kann ich dir im Moment nichts zusichern. ") + CTA[L]
    if ASK_INFO.search(r):
        r = CTA[L]
    r = re.sub(r"\b(nuestra web|la web|nuestra p[aá]gina web|nuestra plataforma|our website|our web ?site|unsere (webseite|website|plattform))\b", WEB, r, count=1, flags=re.I) if WEB not in r else r
    if re.search(r"no tengo (tiempo|internet)|sin (tiempo|internet)|no time|no internet|keine zeit|kein internet", t) and WEB not in r:
        r = LATER[L]
    elif WEB not in r and re.search(r"registr|perfil|curr[ií]culum|profile|CV|profil", r, re.I):
        r = r.rstrip() + f" ({WEB})" if r.endswith("?") else r.rstrip() + f" Entra en {WEB}." if L == "es" else r
    qs = [m.start() for m in re.finditer(r"\?", r)]
    if len(qs) > 1:  # una sola pregunta: la última frase interrogativa
        parts = re.split(r"(?<=[.!?])\s+", r)
        keep = [p for p in parts if "?" not in p] + [p for p in parts if "?" in p][-1:]
        r = " ".join(keep)
    return r.strip() or CTA[L]

# ---- Maya: respuestas verificadas a las dudas típicas de trabajadores (español); sustituyen al texto libre del modelo ----
INTENTS = [
    (re.compile(r"no tengo (tiempo|internet|datos|conexi[oó]n)|sin (tiempo|internet)|ahora no puedo", re.I), lambda L: LATER[L]),
    (re.compile(r"ya tengo (trabajo|curro|empleo)|estoy trabajando", re.I), lambda L: f"¡Perfecto! Si quieres, deja tu perfil preparado en {WEB} por si más adelante surge algo que te interese."),
    (re.compile(r"no tengo (cv|curr[ií]culum|curriculum)|no s[eé] hacer (un )?(cv|curr[ií]culum)", re.I), lambda L: f"Sin problema: puedes prepararlo directamente en {WEB} completando tu perfil y tu experiencia."),
    (re.compile(r"\b(gratis|gratuito|pagar|cu[aá]nto cuesta|precio)\b", re.I), lambda L: f"Sí, es gratis para ti. Lo único es registrarte en {WEB} y completar tu perfil y currículum."),
    (re.compile(r"c[oó]mo (me )?(registro|apunto)|quiero (apuntarme|registrarme)|d[oó]nde (me )?(registro|apunto)", re.I), lambda L: f"Entra en {WEB}, crea tu cuenta de trabajador y completa tu perfil y tu currículum desde ahí."),
    (re.compile(r"qu[eé] es island ?crew|c[oó]mo funciona", re.I), lambda L: f"Island Crew conecta a trabajadores de hostelería con negocios que buscan personal: creas tu perfil y tu currículum en {WEB} y las empresas pueden conocerte."),
    (re.compile(r"\bhay (trabajo|ofertas|vacantes|curro)", re.I), lambda L: NO_VACANCY[L]),
]
_guard_int = guard


def guard(reply: str, s: Optional[Dict[str, Any]], user_text: str, lang: Optional[str] = None) -> str:  # noqa: F811
    r = _guard_int(reply, s, user_text, lang)
    if s and s.get("role") == "worker" and (lang in (None, "es")):
        for rx, fn in INTENTS:
            if rx.search(user_text or ""):
                return fn("es")
    return r


# ---- Consulta sobre una persona concreta (p. ej. una empresa que busca a Maximiliano): registro de lo ya dicho ----
PI_POS = re.compile(r"\b(?:puesto|plaza|vacante|oferta|posici[oó]n|trabajo|cargo)\s+(?:de|como)\s+([a-záéíóúñ ]{3,40}?)(?=\s+(?:en|para|con|y|que|por)\b|[,.;!?]|$)", re.I)
PI_PLACE = re.compile(r"\ben\s+([A-ZÁÉÍÓÚ][\wáéíóúñ]+(?:\s+(?:de\s+|del\s+|la\s+)?[A-ZÁÉÍÓÚ][\wáéíóúñ]+){0,2})")
PI_COMPANY = re.compile(r"(?i:empresa|hotel|restaurante|grupo|cadena|llamo de|soy de|somos de|llamamos de)\s+(?i:la |el |los )?([A-ZÁÉÍÓÚ][\wáéíóúñ&.\-]+(?:\s+[A-ZÁÉÍÓÚ][\wáéíóúñ&.\-]+){0,3})")
PI_CALLBACK = re.compile(r"\b(que (me |nos )?llame|llamarle|que me contacte|contacte conmigo|ll[aá]mame|ponerse en contacto)\b", re.I)
PI_LABEL = {"company": "empresa", "position": "puesto", "location": "lugar", "contact": "contacto"}
_update_pi = update


def update(state: Optional[Dict[str, Any]], user_text: str, last_agent_text: str = "") -> Dict[str, Any]:  # noqa: F811
    s = _update_pi(state, user_text, last_agent_text)
    if s.get("role") != "personal_inquiry":
        return s
    t = user_text or ""
    sl = s.setdefault("slots", {})
    m = PI_POS.search(t)
    if m and not sl.get("pi_position"):
        sl["pi_position"] = m.group(1).strip()
    m = PI_PLACE.search(t)
    if m and not sl.get("pi_location") and not re.match(r"(Maximiliano|Island)", m.group(1)):
        sl["pi_location"] = m.group(1).strip()
    m = PI_COMPANY.search(t)
    if m and not sl.get("pi_company") and not re.match(r"(Maximiliano|Island)", m.group(1)):
        sl["pi_company"] = m.group(1).strip()
    if PI_CALLBACK.search(t):
        sl["pi_contact"] = "pide que le devuelvan la llamada"
    return s


_block_pi = state_block


def state_block(s: Dict[str, Any], user_text: str) -> str:  # noqa: F811
    base = _block_pi(s, user_text)
    if s.get("role") != "personal_inquiry":
        return base
    sl = s.get("slots", {})
    if re.search(r"privad|confidencial|no (te |se )?(lo )?(puedo|voy a|quiero|pienso) (decir|dar|compartir|revelar)|prefiero no|no te (lo )?(digo|doy)|no es de tu incumbencia|eso no", user_text or "", re.I):
        for k in ("company", "contact"):  # rechazó dar un dato: se acepta y NO se vuelve a pedir
            if not sl.get(f"pi_{k}"):
                sl[f"pi_{k}"] = "prefiere no darlo"
                break
    known = {k: sl[f"pi_{k}"] for k in PI_LABEL if sl.get(f"pi_{k}")}
    missing = [PI_LABEL[k] for k in ("company", "contact") if k not in known][:1]
    txt = ("LO QUE YA TE HAN DICHO EN ESTA LLAMADA (no lo vuelvas a preguntar): " + "; ".join(f"{PI_LABEL[k]}: {v}" for k, v in known.items()) + "." if known else "")
    txt += (f" Falta: {missing[0]}. Pregunta SOLO eso, en una frase corta con una única pregunta." if missing else
            " Ya tienes todo lo necesario: no hagas más preguntas; resume en una frase y despídete con naturalidad.")
    txt += (" PENSAMIENTO CRÍTICO: escucha lo que dice AHORA y respóndele a eso primero. Si se niega a dar un dato, acéptalo con naturalidad («sin problema») y no lo vuelvas a pedir ni lo reformules. "
            "Nunca repitas una pregunta que ya hiciste. Si pregunta algo (qué es Island Crew, quién es Maximiliano, cómo contactar), contéstalo antes de pedir nada. "
            "Island Crew es la plataforma que conecta empleo y empresas en Canarias; para contactar con Maximiliano: hola@islandcrew.es o la web islandcrew.es, y tú lo dejas anotado. "
            "El llamante es quien ofrece el puesto; Maximiliano es el candidato. No digas que la empresa te llame a ti. "
            "Si dice gracias o adiós, despídete en una frase corta sin preguntar nada más.")
    return (base + "\n" + txt).strip()


# ---- Consulta sobre una persona: no prometer avisos/envíos que el sistema no confirma ----
PI_PROMISE = re.compile(r"(?:¡)?\b(?:le |se lo |te )?(?:avisar[ée]|avisaremos|le dir[ée]|se lo har[ée] saber|le har[ée] llegar|le pasar[ée])\b[^.!?]*", re.I)
_guard_pi = guard


def guard(reply: str, s: Optional[Dict[str, Any]], user_text: str, lang: Optional[str] = None) -> str:  # noqa: F811
    r = _guard_pi(reply, s, user_text, lang)
    if s and s.get("role") == "personal_inquiry" and (lang in (None, "es")) and PI_PROMISE.search(r):
        r = PI_PROMISE.sub("Lo dejo anotado para Maximiliano", r, count=1).replace("!", ".")
    return r


# ---- Correo dictado por teléfono: se recoge UNA vez (aunque llegue en trozos) y no se vuelve a pedir ----
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.I)
_update_mail = update
_block_mail = state_block


def update(state: Optional[Dict[str, Any]], user_text: str, last_agent_text: str = "") -> Dict[str, Any]:  # noqa: F811
    s = _update_mail(state, user_text, last_agent_text)
    sl = s.setdefault("slots", {})
    t = (user_text or "").strip()
    m = EMAIL_RE.search(t)
    if not m and sl.get("email_frag") and re.match(r"^\W*(?:g?mail|hotmail|outlook|yahoo|icloud)?\W*\.?\W*(?:com|es|net|org)\b", t, re.I):
        m = EMAIL_RE.search(sl["email_frag"].strip() + t.lstrip(" ."))
    if m:
        sl["email"] = m.group(0).lower()
        sl.pop("email_frag", None)
    elif "@" in t:
        sl["email_frag"] = t
    return s


def state_block(s: Dict[str, Any], user_text: str) -> str:  # noqa: F811
    base = _block_mail(s, user_text)
    sl = s.get("slots", {})
    if sl.get("email"):
        return (base + f"\nEMAIL DEL CLIENTE YA RECIBIDO: {sl['email']}. No se lo vuelvas a pedir ni digas que falta el @; si hace falta, léelo UNA vez para confirmar y sigue adelante.").strip()
    if sl.get("email_frag"):
        return (base + "\nEl cliente está dictando su correo en trozos: espera a que termine, no repitas la pregunta; si acaba de decir @ y falta el dominio, pide solo «¿y después de la arroba?».").strip()
    return base
