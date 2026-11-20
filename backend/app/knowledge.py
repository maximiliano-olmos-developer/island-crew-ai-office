"""Centro de conocimiento (documentos + búsqueda) y memoria corporativa."""
import io
import math
import re
import time
import unicodedata
import zipfile
from typing import Any, Dict, List, Optional, Tuple

import httpx

from . import config, db, events

CHUNK = 900
EMBED_MODEL = "nomic-embed-text"


# ---------------- Extracción de texto ----------------
def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith((".txt", ".md", ".markdown", ".csv", ".json")):
        return data.decode("utf-8", errors="replace")
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n\n".join((p.extract_text() or "") for p in reader.pages)
    if name.endswith(".docx"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="replace")
        xml = re.sub(r"</w:p>", "\n", xml)
        return re.sub(r"<[^>]+>", "", xml)
    raise ValueError("Formato no admitido. Usa PDF, TXT, Markdown o DOCX.")


def _chunks(text: str) -> List[str]:
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    paras = text.split("\n\n")
    out, cur = [], ""
    for p in paras:
        if len(cur) + len(p) > CHUNK and cur:
            out.append(cur.strip())
            cur = ""
        while len(p) > CHUNK:
            out.append(p[:CHUNK])
            p = p[CHUNK:]
        cur += p + "\n\n"
    if cur.strip():
        out.append(cur.strip())
    return out


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


# ---------------- Embeddings opcionales (semántica real si el modelo está) ----------------
def _embed(texts: List[str]) -> Optional[List[List[float]]]:
    try:
        r = httpx.post(f"{config.OLLAMA_URL}/api/embed", json={"model": EMBED_MODEL, "input": texts}, timeout=60)
        if r.status_code != 200:
            return None
        return r.json().get("embeddings")
    except Exception:
        return None


def _ensure_vec_table() -> None:
    db.execute("CREATE TABLE IF NOT EXISTS chunk_vectors (doc_id INTEGER, chunk_no INTEGER, vec TEXT, PRIMARY KEY(doc_id, chunk_no))")


def _cos(a: List[float], b: List[float]) -> float:
    num = sum(x * y for x, y in zip(a, b))
    den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return num / den if den else 0.0


# ---------------- Documentos ----------------
def index_document(doc_id: int, text: str) -> int:
    db.execute("DELETE FROM doc_chunks WHERE doc_id=?", (doc_id,))
    _ensure_vec_table()
    db.execute("DELETE FROM chunk_vectors WHERE doc_id=?", (doc_id,))
    chunks = _chunks(text)
    for i, ch in enumerate(chunks):
        db.execute("INSERT INTO doc_chunks(doc_id, chunk_no, text) VALUES(?,?,?)", (doc_id, i, ch))
    vecs = _embed(chunks) if chunks else None
    if vecs:
        for i, v in enumerate(vecs):
            db.execute("INSERT OR REPLACE INTO chunk_vectors VALUES(?,?,?)", (doc_id, i, db.jdump(v)))
    (config.KNOWLEDGE_DIR / f"{doc_id}.txt").write_text(text, encoding="utf-8")
    db.execute("UPDATE documents SET chars=?, updated_at=? WHERE id=?", (len(text), time.time(), doc_id))
    return len(chunks)


def add_document(title: str, filename: str, text: str, department: str = "ALL", category: str = "",
                 tags: Optional[List[str]] = None) -> Dict[str, Any]:
    if not text.strip():
        raise ValueError("El documento no contiene texto legible.")
    now = time.time()
    existing = db.one("SELECT * FROM documents WHERE title=? AND department=?", (title, department))
    if existing:
        db.execute("UPDATE documents SET version=version+1, filename=?, category=?, tags=?, updated_at=? WHERE id=?",
                   (filename, category, db.jdump(tags or []), now, existing["id"]))
        doc_id = existing["id"]
    else:
        cur = db.execute("INSERT INTO documents(title,filename,department,category,tags,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                         (title, filename, department, category, db.jdump(tags or []), now, now))
        doc_id = cur.lastrowid
    n = index_document(doc_id, text)
    events.emit("knowledge.indexed", actor="owner", details={"doc_id": doc_id, "title": title, "chunks": n})
    return get_document(doc_id)


def get_document(doc_id: int) -> Dict[str, Any]:
    d = db.one("SELECT * FROM documents WHERE id=?", (doc_id,))
    if not d:
        raise KeyError("Documento no encontrado")
    d["tags"] = db.jload(d["tags"], [])
    d["chunks"] = db.scalar("SELECT COUNT(*) FROM doc_chunks WHERE doc_id=?", (doc_id,))
    return d


def document_text(doc_id: int) -> str:
    p = config.KNOWLEDGE_DIR / f"{doc_id}.txt"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def delete_document(doc_id: int) -> None:
    db.execute("DELETE FROM doc_chunks WHERE doc_id=?", (doc_id,))
    _ensure_vec_table()
    db.execute("DELETE FROM chunk_vectors WHERE doc_id=?", (doc_id,))
    db.execute("DELETE FROM documents WHERE id=?", (doc_id,))
    p = config.KNOWLEDGE_DIR / f"{doc_id}.txt"
    if p.exists():
        p.unlink()
    events.emit("knowledge.deleted", actor="owner", details={"doc_id": doc_id})


def reindex_all() -> int:
    n = 0
    for d in db.query("SELECT id FROM documents"):
        txt = document_text(d["id"])
        if txt:
            index_document(d["id"], txt)
            n += 1
    return n


def search(q: str, department: Optional[str] = None, limit: int = 5) -> List[Dict[str, Any]]:
    """Búsqueda híbrida: FTS5 (BM25, sin tildes) + similitud semántica si hay embeddings."""
    words = [w for w in re.findall(r"\w+", _norm(q)) if len(w) > 2][:12]
    results: Dict[Tuple[int, int], Dict[str, Any]] = {}
    dep_sql, dep_params = "", []
    if department:
        dep_sql = " AND (d.department='ALL' OR d.department=?)"
        dep_params = [department]
    if words:
        match = " OR ".join(f'"{w}"*' for w in words)
        rows = db.query(
            "SELECT c.doc_id, c.chunk_no, c.text, bm25(doc_chunks) AS score, d.title, d.department "
            "FROM doc_chunks c JOIN documents d ON d.id=c.doc_id WHERE doc_chunks MATCH ?" + dep_sql +
            " ORDER BY score LIMIT ?", [match] + dep_params + [limit * 3])
        for r in rows:
            results[(r["doc_id"], r["chunk_no"])] = {**r, "rank": -float(r["score"])}
    qv = _embed([q])
    if qv:
        _ensure_vec_table()
        rows = db.query("SELECT v.doc_id, v.chunk_no, v.vec, d.title, d.department FROM chunk_vectors v JOIN documents d ON d.id=v.doc_id WHERE 1=1" + dep_sql, dep_params)
        for r in rows:
            sim = _cos(qv[0], db.jload(r["vec"], []))
            key = (r["doc_id"], r["chunk_no"])
            if sim > 0.45:
                text = db.scalar("SELECT text FROM doc_chunks WHERE doc_id=? AND chunk_no=?", key) or ""
                prev = results.get(key, {"rank": 0})
                results[key] = {"doc_id": r["doc_id"], "chunk_no": r["chunk_no"], "text": text, "title": r["title"],
                                "department": r["department"], "rank": prev["rank"] + sim * 10}
    out = sorted(results.values(), key=lambda x: x["rank"], reverse=True)[:limit]
    for o in out:
        o.pop("score", None)
        o.pop("vec", None)
    return out


# ---------------- Memoria ----------------
SCOPES = ("company", "department", "agent", "client", "project", "task")


def _tokens(s: str) -> set:
    return {w for w in re.findall(r"\w+", _norm(s)) if len(w) > 3 or w.isdigit()}


def add_memory(scope: str, scope_ref: Optional[str], content: str, source: str = "owner",
               ttl_days: Optional[float] = None) -> Dict[str, Any]:
    if scope not in SCOPES:
        raise ValueError("Ámbito de memoria no válido")
    content = content.strip()
    if len(content) < 5:
        raise ValueError("La memoria está vacía")
    now = time.time()
    # Detección de conflictos/duplicados: mismo ámbito y contenido muy parecido
    conflict = None
    tk = _tokens(content)
    for m in db.query("SELECT * FROM memories WHERE scope=? AND IFNULL(scope_ref,'')=IFNULL(?, '') AND superseded_by IS NULL", (scope, scope_ref)):
        other = _tokens(m["content"])
        if tk and other:
            jac = len(tk & other) / len(tk | other)
            if jac >= 0.9:
                return {**m, "duplicate": True}
            if jac >= 0.5:
                conflict = m
    exp = now + ttl_days * 86400 if ttl_days else None
    cur = db.execute("INSERT INTO memories(scope,scope_ref,content,source,created_at,updated_at,expires_at) VALUES(?,?,?,?,?,?,?)",
                     (scope, scope_ref, content, source, now, now, exp))
    mid = cur.lastrowid
    if conflict:
        db.execute("UPDATE memories SET superseded_by=? WHERE id=?", (mid, conflict["id"]))
    events.emit("memory.stored", actor=source, details={"scope": scope, "ref": scope_ref, "id": mid,
                                                        "superseded": conflict["id"] if conflict else None})
    m = db.one("SELECT * FROM memories WHERE id=?", (mid,))
    m["conflict_with"] = conflict["id"] if conflict else None
    return m


def update_memory(mid: int, content: str) -> Dict[str, Any]:
    db.execute("UPDATE memories SET content=?, updated_at=? WHERE id=?", (content.strip(), time.time(), mid))
    events.emit("memory.updated", actor="owner", details={"id": mid})
    return db.one("SELECT * FROM memories WHERE id=?", (mid,))


def delete_memory(mid: int) -> None:
    db.execute("DELETE FROM memories WHERE id=?", (mid,))
    events.emit("memory.deleted", actor="owner", details={"id": mid})


def purge_expired() -> int:
    cur = db.execute("DELETE FROM memories WHERE expires_at IS NOT NULL AND expires_at < ?", (time.time(),))
    return cur.rowcount


def memories_for_agent(agent: Dict[str, Any], project_id: Optional[str] = None, limit: int = 8) -> List[Dict[str, Any]]:
    access = db.jload(agent.get("memory_access"), [])
    clauses, params = [], []
    if "company" in access:
        clauses.append("scope='company'")
    if "department" in access:
        clauses.append("(scope='department' AND scope_ref=?)")
        params.append(agent["department"])
    if "agent" in access:
        clauses.append("(scope='agent' AND scope_ref=?)")
        params.append(agent["id"])
    if "project" in access and project_id:
        clauses.append("(scope='project' AND scope_ref=?)")
        params.append(project_id)
    if "client" in access:
        clauses.append("scope='client'")
    if not clauses:
        return []
    return db.query("SELECT * FROM memories WHERE superseded_by IS NULL AND (" + " OR ".join(clauses) +
                    ") ORDER BY updated_at DESC LIMIT ?", params + [limit])
