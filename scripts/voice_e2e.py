"""Fase 3.2 — validación de voz de extremo a extremo por AudioSocket REAL (VAD → faster-whisper → Ollama → TTS Kokoro).
El llamante es VOZ SINTÉTICA de macOS (`say`), enviada en tiempo real en tramas de 20 ms: NO es una voz humana ni una llamada SIP/Asterisk.
BD temporal y puerto propio (19092): no toca tu app ni tus datos. Guarda cada llamada en estéreo (izq=llamante, der=agente) para escucharla.
Uso: .venv/bin/python -u scripts/voice_e2e.py [A|E|F|G|fallos ...]"""
import collections, difflib, json, os, socket, struct, subprocess, sys, tempfile, threading, time, uuid, wave
os.environ["ICO_DATA_DIR"] = tempfile.mkdtemp(prefix="ico_voice_")
os.environ["ICO_NO_WORKERS"] = "1"; os.environ["ICO_AUDIOSOCKET_PORT"] = "19092"; os.environ.pop("ICO_NO_AUDIOSOCKET", None)
ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "backend"))
import numpy as np
from fastapi.testclient import TestClient
from app import main, phone, db, llm, audiosocket, voice, config

FB, SR = 320, 8000
OUTDIR = os.path.join(ROOT, "docs", "UNIFIED-PLATFORM", "voice_qa"); os.makedirs(OUTDIR, exist_ok=True)
AUD = 200.0  # umbral de "audible" (rms de una trama de 20 ms)
RES = {}


def rms(b):
    a = np.frombuffer(b, dtype="<i2").astype("float32"); return float(np.sqrt(np.mean(a * a))) if a.size else 0.0


def say_pcm(text, voice_="Paulina", rate=175):
    f = tempfile.mktemp(suffix=".wav")
    subprocess.run(["say", "-v", voice_, "-r", str(rate), "-o", f, "--file-format=WAVE", "--data-format=LEI16@8000", text], check=True)
    w = wave.open(f); pcm = w.readframes(w.getnframes()); w.close(); os.remove(f); return pcm


class Caller:
    def __init__(self, uid):
        self.uid = uid; self.s = socket.create_connection(("127.0.0.1", config.AUDIOSOCKET_PORT), timeout=5)
        self.s.sendall(struct.pack(">BH", 1, 16) + uuid.UUID(uid).bytes)
        self.q = collections.deque(); self.stop = False; self.hangup_t = None
        self.tx, self.rx = [], []; self.t0 = time.monotonic()
        threading.Thread(target=self._rx, daemon=True).start(); threading.Thread(target=self._tx, daemon=True).start()

    def _tx(self):
        nxt = time.monotonic()
        while not self.stop:
            nxt += 0.02
            try: fr, v = self.q.popleft(), True
            except IndexError: fr, v = bytes(FB), False
            try: self.s.sendall(struct.pack(">BH", 0x10, FB) + fr)
            except OSError: break
            self.tx.append((time.monotonic(), fr, v))
            d = nxt - time.monotonic()
            if d > 0: time.sleep(d)
            else: nxt = time.monotonic()

    def _rx(self):
        buf = b""
        try:
            while True:
                d = self.s.recv(4096)
                if not d: break
                buf += d
                while len(buf) >= 3:
                    k, n = struct.unpack(">BH", buf[:3])
                    if len(buf) < 3 + n: break
                    p, buf = buf[3:3 + n], buf[3 + n:]
                    if k == 0x10: self.rx.append((time.monotonic(), p))
                    elif k == 0x00: self.hangup_t = time.monotonic(); return
        except OSError:
            pass

    def utter(self, text, voice_="Paulina"):
        pcm = say_pcm(text, voice_); n0 = len(self.tx)
        self.q.extend(pcm[i:i + FB].ljust(FB, b"\0") for i in range(0, len(pcm), FB))
        start = None
        while self.q: time.sleep(0.005)
        time.sleep(0.05)
        voiced = [t for t, fr, v in self.tx[n0:] if v and rms(fr) > AUD]
        return {"t_start": voiced[0] if voiced else None, "t_end": voiced[-1] if voiced else None, "dur_s": round(len(pcm) / SR / 2, 2)}

    def ai_runs(self, t_from=0.0, merge=0.25):
        """Tramos de voz del agente: [(inicio, fin)] (huecos < merge s se unen)."""
        runs = []
        for t, p in self.rx:
            if t < t_from or rms(p) <= AUD: continue
            if runs and t - runs[-1][1] <= merge: runs[-1][1] = t
            else: runs.append([t, t])
        return runs

    def wait_reply(self, t_after, quiet=2.2, timeout=70):
        t_end = time.monotonic() + timeout
        while time.monotonic() < t_end:
            r = self.ai_runs(t_after)
            if r and time.monotonic() - r[-1][1] > quiet: return r
            if self.hangup_t and self.hangup_t > t_after and time.monotonic() - self.hangup_t > 0.5: return r
            time.sleep(0.05)
        return self.ai_runs(t_after)

    def ai_pcm(self, a, b):
        return b"".join(p for t, p in self.rx if a - 0.05 <= t <= b + 0.05)

    def save(self, name):
        t0 = self.t0; end = (self.tx[-1][0] if self.tx else t0) - t0 + 1; n = int(end * SR)
        L = np.zeros(n, dtype="int16"); R = np.zeros(n, dtype="int16")
        for t, fr, v in self.tx:
            if v:
                i = int((t - t0) * SR); a = np.frombuffer(fr, dtype="<i2"); L[i:i + a.size] = a[: max(0, min(a.size, n - i))]
        for t, p in self.rx:
            i = int((t - t0) * SR); a = np.frombuffer(p, dtype="<i2"); R[i:i + a.size] = a[: max(0, min(a.size, n - i))]
        fn = os.path.join(OUTDIR, f"{name}.wav")
        with wave.open(fn, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.stack([L, R], 1).astype("<i2").tobytes())
        return os.path.basename(fn)

    def close(self):
        self.stop = True
        try: self.s.close()
        except OSError: pass


def register(client, ext="100"):
    uid = str(uuid.uuid4()); t = time.monotonic()
    phone.sip_register(uid, ext, "1001", "Prueba")  # el mismo código que ejecuta /api/pbx/register (ese endpoint exige token)
    return uid, Caller(uid), t


def call_row(uid): return db.one("SELECT * FROM calls WHERE uuid=?", (uid,))
def last_of(uid, who_caller):
    tr = db.jload(call_row(uid)["transcript"], []) or []
    xs = [x for x in tr if (x["who"] == "caller") == who_caller and x["who"] != "system"]
    return xs[-1]["text"] if xs else ""
def metric(uid, k):
    m = db.jload(call_row(uid)["metrics"], {}) or {}; return m.get(k)
def sim(a, b):
    n = lambda s: " ".join("".join(c for c in s.lower() if c.isalnum() or c == " ").split())
    return round(difflib.SequenceMatcher(None, n(a), n(b)).ratio(), 2)


def turn(c, uid, text, voice_="Paulina", lang="es"):
    n_tr, n_m = len(llm.TRACE), {k: len(metric(uid, k) or []) if isinstance(metric(uid, k), list) else 0 for k in ("stt_ms", "tts_ms", "llm_ms", "turn_ms")}
    u = c.utter(text, voice_)
    runs = c.wait_reply(u["t_end"])
    tr = list(llm.TRACE)[n_tr:]
    after = lambda k: (metric(uid, k) or [])[n_m[k]:] if isinstance(metric(uid, k), list) else []
    out = {"dicho": text, "stt": last_of(uid, True), "agente": last_of(uid, False), "voz_llamante_s": u["dur_s"],
           "fin_habla_a_primer_audio_s": round(runs[0][0] - u["t_end"], 2) if runs else None,
           "tramos_voz_agente_s": [(round(a - u["t_end"], 2), round(b - u["t_end"], 2)) for a, b in runs],
           "huecos_entre_tramos_s": [round(runs[i + 1][0] - runs[i][1], 2) for i in range(len(runs) - 1)],
           "stt_ms": after("stt_ms"), "tts_ms": after("tts_ms"), "llm_ms": after("llm_ms"), "turno_servidor_ms": after("turn_ms"),
           "primera_frase_ms": metric(uid, "first_audio_ms"), "llamadas_modelo": len(tr),
           "recargas_modelo": [t["load_ms"] for t in tr if t["load_ms"] > 1000], "traza": [(t["kind"], t["wall_ms"], t["load_ms"], t["prompt_tokens"], t["prompt_ms"], t["gen_ms"]) for t in tr]}
    if runs:  # fidelidad del TTS: se vuelve a reconocer lo que el agente dijo
        try:
            w = voice.transcribe_pcm(c.ai_pcm(runs[0][0], runs[-1][1]), lang)["text"]; out["audio_reconocido"] = w; out["fidelidad_tts"] = sim(w, out["agente"])
        except Exception as e:  # noqa: BLE001
            out["audio_reconocido"] = f"error: {e}"
    out["_estado"] = (metric(uid, "convo") or {}).get("workers"), (metric(uid, "convo") or {}).get("role")
    print(f"  [{out['fin_habla_a_primer_audio_s']} s] «{text}» → STT «{out['stt']}» → «{out['agente']}»", flush=True)
    return out


def run_call(client, name, steps, ext="100", lang="es", voice_="Paulina"):
    uid, c, t_reg = register(client, ext)
    t_end_greet_wait = time.monotonic() + 40
    while not c.rx and time.monotonic() < t_end_greet_wait: time.sleep(0.02)
    greet = c.wait_reply(t_reg - 1, quiet=1.5, timeout=40)
    rec = {"saludo": {"inicio_llamada_a_primer_audio_s": round(greet[0][0] - t_reg, 2) if greet else None,
                      "duracion_voz_s": round(greet[-1][1] - greet[0][0], 2) if greet else None}, "turnos": []}
    print(f"== {name}: saludo en {rec['saludo']['inicio_llamada_a_primer_audio_s']} s", flush=True)
    for s in steps:
        if isinstance(s, str): rec["turnos"].append(turn(c, uid, s, voice_, lang))
        elif s[0] == "barge": rec["turnos"].append(barge(c, uid, s[1], s[2], s[3], voice_, lang))
        elif s[0] == "pause": time.sleep(s[1])
    time.sleep(1.0)
    row = call_row(uid)
    rec["estado_final"] = {"convo": (db.jload(row["metrics"], {}) or {}).get("convo"), "estado": row["status"]}
    rec["audio"] = c.save(name); c.close()
    try: phone.end_by_uuid(uid, "fin de la prueba")
    except Exception: pass
    RES[name] = rec; return rec


def barge(c, uid, first, interrupt, after_s, voice_, lang):
    n_tr = len(llm.TRACE)
    u1 = c.utter(first, voice_)
    t_wait = time.monotonic() + 60
    while time.monotonic() < t_wait and not c.ai_runs(u1["t_end"]): time.sleep(0.02)
    r0 = c.ai_runs(u1["t_end"])
    if not r0: return {"error": "el agente no respondió a la primera frase", "dicho": first}
    t_first_audio = r0[0][0]
    time.sleep(after_s)
    q = threading.Thread(target=lambda: None)
    n_before = len(c.tx)
    u2 = c.utter(interrupt, voice_)   # empieza a hablar encima mientras el agente habla
    t_int = u2["t_start"]
    runs = c.wait_reply(u2["t_end"] - 0.01)
    allruns = c.ai_runs(u1["t_end"], merge=0.25)
    # tramo del agente que estaba sonando cuando empezó la interrupción
    cur = next((r for r in allruns if r[0] <= t_int <= r[1] + 0.05), None)
    stop_s = round(cur[1] - t_int, 2) if cur else None
    # ¿se oyó más de la respuesta antigua tras la interrupción? (tramos entre la interrupción y el fin de la nueva frase)
    stale = [(round(a - t_int, 2), round(b - t_int, 2)) for a, b in allruns if a > (cur[1] if cur else t_int) and a < u2["t_end"] + 0.5]
    res = {"dicho_1": first, "interrupcion": interrupt, "interrumpe_a_los_s": after_s, "agente_calla_tras_s": stop_s,
           "tramos_agente_tras_interrumpir_hasta_fin_de_mi_frase": stale,
           "agente_audio_mientras_hablo_encima_s": round(sum(min(b, u2["t_end"]) - max(a, t_int) for a, b in allruns if b > t_int and a < u2["t_end"]), 2),
           "stt_de_la_interrupcion": last_of(uid, True), "respuesta_final": last_of(uid, False),
           "fin_habla_a_primer_audio_nuevo_s": round(runs[0][0] - u2["t_end"], 2) if runs and runs[0][0] > u2["t_end"] else None,
           "llamadas_modelo": len(llm.TRACE) - n_tr}
    print(f"  [barge] calla a los {stop_s} s; tramos viejos tras interrumpir: {stale}; respuesta: «{res['respuesta_final']}»", flush=True)
    return res


def main_():
    which = sys.argv[1:] or ["A", "E", "F", "G"]
    with TestClient(main.app) as client:
        for _ in range(60):
            if audiosocket._server is not None: break
            time.sleep(0.2)
        if "A" in which:  # A+C+B+D en una sola llamada natural
            run_call(client, "A_hotel_precio_tema_referencias", [
                "Hola, necesitamos personal para nuestro hotel.", "Cuatro personas.", "Dos cocineros y dos camareros.", "Mejor, que sean tres camareros.",
                "¿Cuánto costaría eso?", "Por cierto, también quiero más clientes, ¿qué hacéis de marketing?", "¿Y cuánto cuesta eso?",
                "Volvamos a lo de los camareros.", "¿Y esos cuántos serían en total?", "Vale, olvida eso por ahora."])
        if "E" in which:
            run_call(client, "E_interrupciones", [
                ("barge", "Hola, quiero saber qué servicios ofrecéis.", "Perdona, dime solo cuánto cuesta contratar a cuatro camareros.", 1.2),
                ("barge", "Cuéntame un poco más sobre cómo funciona el servicio de personal.", "No, espera, mejor dime si trabajáis en Fuerteventura.", 1.5)])
        if "F" in which:
            run_call(client, "F_reclutador_personal", [
                "Hola, llamo de una empresa por una vacante de técnico de inspección, ¿está disponible el señor Olmos?",
                "¿Qué experiencia tiene en ensayos no destructivos?", "¿Podría hacer una entrevista el jueves por la tarde?",
                "Soy Carla de Aeroinspec, mi número es seis cero cero, uno uno uno, dos dos dos."])
        if "G" in which:
            run_call(client, "G_ingles", ["Hi, I run a hotel and I need three waiters.", "How much would that cost?", "Thanks, I'll think about it."], lang="en", voice_="Samantha")
    fn = os.path.join(OUTDIR, "resultados_" + "_".join(which) + ".json")
    json.dump(RES, open(fn, "w"), ensure_ascii=False, indent=1, default=str); print("Guardado", fn)


if __name__ == "__main__":
    main_()
