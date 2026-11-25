"""Fase 4 del diagnóstico: ¿el STT copia/sesga hacia el saludo? Voces sintéticas de macOS (NO son tu voz ni tu micro). Solo lectura."""
import os, sys, subprocess, tempfile, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ["ICO_NO_WORKERS"] = "1"
from app import voice

TMP = tempfile.mkdtemp(prefix="stt_echo_")


def tts(text, voicename):
    aiff = os.path.join(TMP, "x.aiff"); wav = os.path.join(TMP, "x.wav")
    subprocess.run(["say", "-v", voicename, "-o", aiff, text], check=True)
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@8000", "-c", "1", aiff, wav], check=True)
    import wave
    with wave.open(wav) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32")


def pcm(a):
    return np.clip(a, -32768, 32767).astype("<i2").tobytes()


def silence(s):
    return np.zeros(int(8000 * s), dtype="float32")


def run(label, a):
    r = voice.transcribe_pcm(pcm(a), None)
    print(f"{label:58s} -> {r['text']!r}")
    return r["text"]


voices = ["Mónica", "Paulina"]
vc = voices[0]
print("voz usada:", vc)
greet = tts("Hola, que tal todo?", vc)
phrase = tts("Hola, me escuchas?", voices[-1] if len(voices) > 1 else vc)
print("RMS saludo", int(np.sqrt((greet ** 2).mean())), "| RMS frase", int(np.sqrt((phrase ** 2).mean())))
orig = voice._STT_KW["initial_prompt"]
for tag, ip in (("CON initial_prompt actual", orig), ("SIN initial_prompt", None)):
    voice._STT_KW["initial_prompt"] = ip
    print("\n=== " + tag)
    run("A frase sola", np.concatenate([silence(.3), phrase, silence(.3)]))
    run("B frase tras 0,5 s de silencio", np.concatenate([silence(.5), phrase, silence(.5)]))
    run("C solo saludo (eco puro, nivel 100%)", np.concatenate([silence(.3), greet, silence(.3)]))
    for att in (0.5, 0.25, 0.1):
        run(f"D solo eco del saludo al {int(att*100)}% y retardo 120 ms", np.concatenate([silence(.42), greet * att, silence(.3)]))
    n = max(len(greet), len(phrase)) + 4000
    mix = np.zeros(n + 4000, dtype="float32")
    mix[1000:1000 + len(phrase)] += phrase
    mix[1000 + 960:1000 + 960 + len(greet)] += greet * 0.3
    run("E frase + eco del saludo al 30% (solapados)", mix)
    # frase hablada mientras suena el saludo atenuado (interrupción real con eco)
    mix2 = np.zeros(len(greet) + len(phrase) + 8000, dtype="float32")
    mix2[2000:2000 + len(greet)] += greet * 0.3
    mix2[2000 + len(greet) // 2:2000 + len(greet) // 2 + len(phrase)] += phrase
    run("F interrupción: frase a mitad de saludo (eco 30%)", mix2)
voice._STT_KW["initial_prompt"] = orig
