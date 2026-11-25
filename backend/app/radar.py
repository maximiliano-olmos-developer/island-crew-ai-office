"""OPPORTUNITY RADAR (fase 1+3): importación manual, normalización determinista, duplicados y match EXPLICABLE.
Vive en career.db (aislado del negocio). No hay conectores en vivo: solo importación manual (texto/JSON), que es lo único probado.
La descripción de la oferta es DATO NO CONFIABLE: nunca se interpreta como instrucciones."""
import hashlib, json, re, time
from typing import Any, Dict, List, Optional

from . import career

WEIGHTS = {"experience": 25, "skills": 20, "responsibilities": 15, "qualifications": 15, "language": 10, "location": 5, "preferences": 5, "other": 5}
BANDS = [(90, "Coincidencia excepcional"), (80, "Coincidencia fuerte"), (70, "Buena coincidencia"), (60, "Coincidencia posible"), (45, "Oportunidad de esfuerzo"), (0, "Compatibilidad actual baja")]
SOURCES = [{"name": "Importación manual (texto/JSON/URL pegada)", "status": "ACTIVE", "tested": True, "cost": "gratis", "note": "único método probado"},
           {"name": "Portales públicos / APIs / páginas de empresa", "status": "NEEDS CONFIGURATION", "tested": False, "cost": "por definir",
            "note": "sin conector implementado; hay que revisar términos, límites y acceso de cada fuente antes de activarlo"}]
EU = {"spain", "españa", "germany", "alemania", "netherlands", "países bajos", "austria", "denmark", "dinamarca", "sweden", "suecia", "finland", "finlandia", "france", "francia", "italy", "italia", "belgium", "bélgica", "greece", "grecia"}
LANG_NAMES = {"english": "en", "inglés": "en", "ingles": "en", "german": "de", "deutsch": "de", "alemán": "de", "aleman": "de", "norwegian": "no", "norsk": "no", "noruego": "no",
              "spanish": "es", "español": "es", "french": "fr", "francés": "fr", "dutch": "nl", "italian": "it"}
LVL = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6, "NATIVE": 7}
CERT_RE = re.compile(r"(level\s*(?:ii|2|iii|3)|nivel\s*(?:ii|2|iii|3)|iso\s*9712|en\s*4179|asnt[\w\- ]*|nadcap|iso\s*9001\s*(?:lead\s*)?auditor|cswip|cwi)", re.I)
SOFT_RE = re.compile(r"(preferred|desirable|a plus|nice to have|wünschenswert|deseable|se valorará|bonus|advantage)", re.I)
SKILLS = {"IT": ["python", "javascript", "typescript", "swift", "ios", "android", "kotlin", "react", "api", "sql", "git", "docker", "linux", "web", "testing", "automation", "ai", "security", "support", "troubleshooting"],
          "NDT": ["mt", "pt", "ut", "rt", "vt", "radiograph", "penetrant", "magnetic", "ultrasonic", "weld", "iso 9001", "qa", "qc", "audit", "traceability", "reports", "aerospace", "aviation", "capa", "api"]}
NDT_HINT = {"ndt", "inspector", "radiograph", "weld", "qa/qc", "quality", "inspection", "ensayos", "penetrant", "magnetic", "ultrasonic", "aircraft", "calidad"}
IT_HINT = {"software", "developer", "python", "javascript", "ios", "android", "web", "programmer", "engineer", "it support", "devops", "desarrollador"}
NDT_EXPERIENCE_YEARS = 19  # desde ENOD SRL 12.2006 según CV NDT (con discrepancias de fechas sin resolver; FROM_CV)
IT_COMMERCIAL_YEARS = 0    # los CV solo documentan desarrollo independiente


def _c():
    career.init()
    c = career._c()
    c.execute("CREATE TABLE IF NOT EXISTS opportunities (id INTEGER PRIMARY KEY AUTOINCREMENT, fingerprint TEXT, title TEXT, employer TEXT, country TEXT, city TEXT, remote TEXT, "
              "url TEXT, urls TEXT, source TEXT, profile TEXT, data TEXT, raw TEXT, imported REAL, verified REAL, status TEXT DEFAULT 'DISCOVERED')")
    c.execute("CREATE TABLE IF NOT EXISTS app_events (id INTEGER PRIMARY KEY AUTOINCREMENT, oid INTEGER, ts REAL, status TEXT, note TEXT)")
    c.execute("CREATE INDEX IF NOT EXISTS ix_opp_fp ON opportunities(fingerprint)")
    return c


def _n(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def fingerprint(employer: str, title: str, country: str, city: str) -> str:
    return hashlib.sha1("|".join(_n(x) for x in (employer, title, country, city)).encode()).hexdigest()[:16]


def normalize(raw: str, title: str = "", employer: str = "", country: str = "", city: str = "", url: str = "", source: str = "manual") -> Dict[str, Any]:
    """Extrae requisitos con reglas deterministas. Conserva el texto original íntegro en `raw`."""
    t = raw or ""
    low = _n(t)
    sents = [s.strip() for s in re.split(r"[.\n;•\-–]\s*", t) if s.strip()]
    certs, minyears, langs, degree, license_, clearance, auth = [], None, {}, False, False, False, False
    for s in sents:
        mand = not SOFT_RE.search(s)
        for m in CERT_RE.finditer(s):
            certs.append({"name": m.group(0).strip(), "mandatory": mand})
        my = re.search(r"(\d+)\s*\+?\s*(?:years|year|años|jahre)", s, re.I)
        if my and re.search(r"experience|experiencia|erfahrung", s, re.I):
            minyears = max(minyears or 0, int(my.group(1)))
        for name, code in LANG_NAMES.items():
            if re.search(r"\b" + name + r"\b", s, re.I):
                lv = re.search(r"\b(A1|A2|B1|B2|C1|C2|native|fluent|muttersprach\w*)\b", s, re.I)
                level = lv.group(1).upper() if lv else ""
                level = {"FLUENT": "C1"}.get(level, "NATIVE" if level.startswith("MUTTER") else level)
                langs[code] = {"level": level, "mandatory": mand}
        degree = degree or bool(re.search(r"\b(bachelor|master|degree|ingenier[ií]a|ingenieur|diplom)\b", s, re.I) and mand)
        license_ = license_ or bool(re.search(r"driving licen[cs]e|carnet de conducir|führerschein", s, re.I))
        clearance = clearance or bool(re.search(r"security clearance|sicherheitsüberprüfung", s, re.I))
        auth = auth or bool(re.search(r"work permit|work authori[sz]ation|right to work|arbeitserlaubnis|permiso de trabajo", s, re.I))
    ndt = sum(h in low for h in NDT_HINT)
    it = sum(h in low for h in IT_HINT)
    profile = "HYBRID" if ndt and it and abs(ndt - it) <= 1 else ("NDT" if ndt > it else "IT" if it > ndt else "UNKNOWN")
    sal = re.search(r"(\d[\d.,]*)\s*(?:-|–|to|bis)?\s*(\d[\d.,]*)?\s*(chf|eur|€|nok|sek|dkk|gbp|usd|£)", low)
    remote = "remote" if re.search(r"\bremote|homeoffice|home office|teletrabajo\b", low) else "hybrid" if "hybrid" in low or "híbrido" in low else "on-site"
    data = {"requirements": {"certifications": certs, "min_years": minyears, "languages": langs, "degree": degree, "driving_license": license_, "clearance": clearance, "work_permit_mentioned": auth},
            "salary_text": sal.group(0) if sal else None, "skills": {k: [x for x in v if re.search(r"(?<![a-z])" + re.escape(x) + r"(?![a-z])", low)] for k, v in SKILLS.items()}}
    return {"title": title.strip() or (sents[0][:80] if sents else ""), "employer": employer.strip(), "country": country.strip(), "city": city.strip(), "remote": remote,
            "url": url.strip(), "source": source, "profile": profile, "data": data, "raw": t,
            "fingerprint": fingerprint(employer, title, country, city), "confidence": round(0.4 + 0.1 * sum(bool(x) for x in (title, employer, country, url, sal)), 2)}


def import_job(sid: str, raw: str, **meta) -> Dict[str, Any]:
    career._guard(sid)
    if not (raw or "").strip():
        raise ValueError("la oferta está vacía")
    o = normalize(raw, **meta)
    with _c() as c:
        dup = c.execute("SELECT * FROM opportunities WHERE fingerprint=? AND employer<>'' AND title<>''", (o["fingerprint"],)).fetchone()
        if not dup and o["url"]:
            dup = c.execute("SELECT * FROM opportunities WHERE url=? OR urls LIKE ?", (o["url"], f"%{o['url']}%")).fetchone()
        now = time.time()
        if dup:
            urls = json.loads(dup["urls"] or "[]")
            if o["url"] and o["url"] not in urls:
                urls.append(o["url"])
            c.execute("UPDATE opportunities SET urls=?, verified=? WHERE id=?", (json.dumps(urls), now, dup["id"]))
            dres = {"id": dup["id"], "duplicate": True, "sources": len(urls)}
            dup = dict(dup)
        else:
            dres = None
        if dres:
            pass
        else:
          cur = c.execute("INSERT INTO opportunities(fingerprint,title,employer,country,city,remote,url,urls,source,profile,data,raw,imported,verified) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (o["fingerprint"], o["title"], o["employer"], o["country"], o["city"], o["remote"], o["url"], json.dumps([o["url"]] if o["url"] else []), o["source"],
                         o["profile"], json.dumps(o["data"]), o["raw"], now, now))
          c.execute("INSERT INTO app_events(oid,ts,status,note) VALUES(?,?,?,?)", (cur.lastrowid, now, "DISCOVERED", "importada manualmente"))
    if dres:
        career._audit("radar.duplicate", str(dres["id"]))
        return dres
    career._audit("radar.import", f"{cur.lastrowid} {o['title'][:60]}")
    return {"id": cur.lastrowid, "duplicate": False, "profile": o["profile"]}


def _facts(sid: str, profile: str) -> List[Dict[str, Any]]:
    ns = {"IT": ["IT", "SHARED"], "NDT": ["NDT", "SHARED"]}.get(profile, ["IT", "NDT", "SHARED"])
    return [f for f in career.list_facts(sid) if f["profile"] in ns and f["status"] != "REJECTED"]


def _lang_level(sid: str, code: str) -> Dict[str, Any]:
    """Nivel declarado. Si hay resolución del usuario manda; si solo hay CV con discrepancia se usa el más bajo (conservador)."""
    for cf in career.conflicts(sid):
        if cf["tema"] in ("Inglés", "Alemán") and ((cf["tema"] == "Inglés") == (code == "en")) and code in ("en", "de"):
            if cf["resolucion"]:
                m = re.search(r"\b(A1|A2|B1|B2|C1|C2)\b", cf["resolucion"].upper())
                if m:
                    return {"level": m.group(1), "source": "resolución del usuario"}
            return {"level": "B2" if code == "en" else "A1", "source": "CV (discrepancia sin resolver; se usa el valor más bajo)"}
    if code == "es":
        return {"level": "NATIVE", "source": "CV"}
    return {"level": None, "source": "sin datos"}


def analyze(sid: str, oid: int, profile: Optional[str] = None, weights: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
    career._guard(sid)
    with _c() as c:
        r = c.execute("SELECT * FROM opportunities WHERE id=?", (oid,)).fetchone()
    if not r:
        raise ValueError("oportunidad inexistente")
    d, prof = json.loads(r["data"]), profile or (r["profile"] if r["profile"] in ("IT", "NDT") else "NDT")
    w = {**WEIGHTS, **(weights or {})}
    req = d["requirements"]
    facts = _facts(sid, prof if prof in ("IT", "NDT") else "HYBRID")
    ftext = _n(" ".join(f["text"] for f in facts))
    confirmed = _n(" ".join(f["text"] for f in facts if f["status"] == "CONFIRMED"))
    crit: List[Dict[str, Any]] = []
    comp: Dict[str, Dict[str, Any]] = {}
    # experiencia
    have = NDT_EXPERIENCE_YEARS if prof == "NDT" else IT_COMMERCIAL_YEARS
    if req["min_years"]:
        ok = have >= req["min_years"]
        comp["experience"] = {"score": 100 if ok else round(100 * have / req["min_years"]), "evidence": f"{have} años documentados en el perfil {prof} (CV, sin confirmar)" + (" — solo desarrollo independiente, no empleo" if prof == "IT" else "")}
        crit.append({"requirement": f"{req['min_years']}+ años de experiencia", "status": "VERIFIED MATCH" if ok else ("PARTIAL MATCH" if have else "DOES NOT MATCH"), "evidence": comp["experience"]["evidence"]})
    else:
        comp["experience"] = {"score": 70 if have else 30, "evidence": "la oferta no fija años; se valora la experiencia documentada"}
    # habilidades
    js = d["skills"].get(prof if prof in SKILLS else "IT", [])
    if js:
        hit = [s for s in js if re.search(r"(?<![a-z])" + re.escape(s) + r"(?![a-z])", ftext)]
        comp["skills"] = {"score": round(100 * len(hit) / len(js)), "evidence": f"{len(hit)}/{len(js)} habilidades de la oferta aparecen en tu vault: {', '.join(hit) or 'ninguna'}", "missing": [s for s in js if s not in hit]}
    else:
        comp["skills"] = {"score": 50, "evidence": "no se detectaron habilidades técnicas reconocibles en la oferta", "missing": []}
    # responsabilidades
    jt = set(re.findall(r"[a-záéíóúñü]{5,}", _n(r["raw"])))
    ft = set(re.findall(r"[a-záéíóúñü]{5,}", ftext))
    ov = len(jt & ft) / max(1, len(jt))
    comp["responsibilities"] = {"score": min(100, round(ov * 300)), "evidence": f"solapamiento léxico {round(ov * 100)}% (indicador aproximado, no semántico)"}
    # cualificaciones
    certs = req["certifications"]
    if certs:
        items = []
        for ce in certs:
            st = "VERIFIED MATCH" if _n(ce["name"]) in confirmed else "NOT VERIFIED"
            items.append(st)
            crit.append({"requirement": f"certificación: {ce['name']}" + ("" if ce["mandatory"] else " (deseable)"), "status": st,
                         "evidence": "tu vault no tiene esta certificación confirmada (organismo, nivel y vigencia sin datos)" if st == "NOT VERIFIED" else "confirmada por ti"})
        comp["qualifications"] = {"score": round(100 * items.count("VERIFIED MATCH") / len(items)), "evidence": f"{items.count('VERIFIED MATCH')}/{len(items)} certificaciones confirmadas"}
    else:
        comp["qualifications"] = {"score": 70, "evidence": "la oferta no exige certificaciones detectables"}
    if req["degree"]:
        crit.append({"requirement": "titulación universitaria obligatoria", "status": "NOT VERIFIED", "evidence": "los CV no muestran un grado universitario (sí formación técnica)"})
    if req["driving_license"]:
        crit.append({"requirement": "carné de conducir", "status": "VERIFIED MATCH" if "carné de conducir b" in ftext else "NOT VERIFIED", "evidence": "CV NDT: carné B"})
    if req["clearance"]:
        crit.append({"requirement": "habilitación de seguridad", "status": "UNKNOWN", "evidence": "sin datos"})
    # idiomas
    lsc = []
    for code, lr in req["languages"].items():
        have_l = _lang_level(sid, code)
        need = LVL.get(lr["level"] or "B2", 4)
        got = LVL.get(have_l["level"] or "", 0)
        st = "UNKNOWN" if not have_l["level"] else "VERIFIED MATCH" if got >= need else "PARTIAL MATCH" if got and got >= need - 1 else "DOES NOT MATCH"
        lsc.append(100 if st == "VERIFIED MATCH" else 60 if st == "PARTIAL MATCH" else 30 if st == "UNKNOWN" else 0)
        if lr["mandatory"]:
            crit.append({"requirement": f"idioma {code.upper()} {lr['level'] or '(nivel no indicado)'}", "status": st, "evidence": f"tu nivel: {have_l['level'] or 'sin datos'} ({have_l['source']})"})
    comp["language"] = {"score": round(sum(lsc) / len(lsc)) if lsc else 70, "evidence": "sin idiomas exigidos detectados" if not lsc else f"{len(lsc)} idioma(s) exigidos"}
    # ubicación / permiso
    c = _n(r["country"])
    comp["location"] = {"score": 80 if c in EU else 50 if c else 40, "evidence": ("país UE: nacionalidad española (CV NDT)" if c in EU else "permiso de trabajo no verificado (p. ej. Suiza/Noruega requieren comprobarse)" if c else "país no indicado") + "; disposición a reubicarse según CV"}
    if req["work_permit_mentioned"] or (c and c not in EU):
        crit.append({"requirement": "permiso/autorización de trabajo", "status": "VERIFIED MATCH" if c in EU else "UNKNOWN", "evidence": "nacionalidad española; UE" if c in EU else "verifica la normativa del país"})
    comp["preferences"] = {"score": 50, "evidence": "sin preferencias guardadas: valor neutro"}
    comp["other"] = {"score": 50, "evidence": "sin otros datos verificados: valor neutro"}
    tot_w = sum(w.values()) or 1
    score = round(sum(comp[k]["score"] * w[k] for k in comp) / tot_w)
    band = next(n for t, n in BANDS if score >= t)
    bad = [x for x in crit if x["status"] == "DOES NOT MATCH"]
    unver = [x for x in crit if x["status"] in ("NOT VERIFIED", "UNKNOWN") and "(deseable)" not in x["requirement"]]
    if bad and score < 45:
        rec = "DO NOT PURSUE"
    elif bad:
        rec = "APPLY WITH A CLEAR GAP" if score >= 60 else "PREPARE FIRST"
    elif unver:
        rec = "PREPARE FIRST" if len(unver) > 1 else "APPLY WITH A CLEAR GAP"
    elif score >= 80:
        rec = "APPLY AFTER CV ADAPTATION"
    elif score >= 60:
        rec = "APPLY WITH A CLEAR GAP"
    else:
        rec = "LOW PRIORITY"
    if score >= 80 and not bad and not unver:
        rec = "APPLY NOW"
    return {"opportunity_id": oid, "profile_used": prof, "score": score, "band": band, "weights": w, "components": comp, "critical": crit,
            "critical_summary": {"does_not_match": len(bad), "unverified": len(unver)}, "recommendation": rec,
            "note": "Puntuación calculada con reglas (no IA) y evidencia de tu vault; los hechos FROM_CV no están confirmados. Una puntuación alta no oculta requisitos críticos."}


def list_opps(sid: str) -> List[Dict[str, Any]]:
    career._guard(sid)
    with _c() as c:
        rows = c.execute("SELECT id,title,employer,country,city,remote,profile,source,status,imported,urls FROM opportunities ORDER BY id DESC LIMIT 200").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        a = analyze(sid, r["id"])
        d.update(score=a["score"], recommendation=a["recommendation"], critical=a["critical_summary"], sources=len(json.loads(r["urls"] or "[]")) or 1)
        out.append(d)
    return out


def set_status(sid: str, oid: int, status: str, note: str = "") -> None:
    career._guard(sid)
    ok = ("DISCOVERED", "ANALYZED", "SAVED", "PREPARING", "CV READY", "APPLIED", "SCREENING", "INTERVIEW", "TECHNICAL TEST", "OFFER", "REJECTED", "WITHDRAWN", "CLOSED", "FOLLOW-UP")
    if status not in ok:
        raise ValueError("estado inválido")
    with _c() as c:
        c.execute("UPDATE opportunities SET status=? WHERE id=?", (status, oid))
        c.execute("INSERT INTO app_events(oid,ts,status,note) VALUES(?,?,?,?)", (oid, time.time(), status, note[:300]))  # historial: nunca se sobrescribe
    career._audit("radar.status", f"{oid} {status}")


def timeline(sid: str, oid: int) -> List[Dict[str, Any]]:
    career._guard(sid)
    with _c() as c:
        return [dict(r) for r in c.execute("SELECT ts,status,note FROM app_events WHERE oid=? ORDER BY id", (oid,))]


def kpis(sid: str) -> Dict[str, Any]:
    """Solo conteos reales de la base."""
    career._guard(sid)
    with _c() as c:
        n = lambda q: c.execute(q).fetchone()[0]
        return {"discovered": n("SELECT COUNT(*) FROM opportunities"), "applied": n("SELECT COUNT(*) FROM opportunities WHERE status='APPLIED'"),
                "interviews": n("SELECT COUNT(*) FROM opportunities WHERE status='INTERVIEW'"), "offers": n("SELECT COUNT(*) FROM opportunities WHERE status='OFFER'"),
                "sources": SOURCES}
