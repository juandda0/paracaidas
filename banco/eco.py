"""Transcribir solo tu voz mientras el PC suena. Todo simulado y sin abrir el micrófono: parlante Bluetooth
(códec SBC y distorsión) -> rebotes del cuarto -> micrófono, con voces de eSpeak. Necesita ffmpeg.
eco.py [otro.wav]  usa ese audio como lo que suena en el PC, en vez de una voz sintética."""
import ctypes, difflib, os, re, subprocess, sys, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from paracaidas.eco import HZ, N, Eco
from paracaidas.voz import Voz
L = ctypes.CDLL("libespeak-ng.so.1"); hz = L.espeak_Initialize(2, 500, None, 0); S = []; R = np.random.default_rng(5)
CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p); cb = CB(lambda w, n, e: (S.extend(w[:n]) if w and n else None, 0)[1]); L.espeak_SetSynthCallback(cb)
def decir(t, voz, vel=150):
    S.clear(); L.espeak_SetParameter(1, vel, 0); L.espeak_SetVoiceByName(voz); b = t.encode(); L.espeak_Synth(b, len(b) + 1, 0, 0, 0, 1, None, None); L.espeak_Synchronize(); a = np.array(S, float) / 32768
    a = np.interp(np.arange(0, len(a), hz / HZ), np.arange(len(a)), a); on = np.nonzero(np.abs(a) > .01)[0]; return a[on[0]:on[-1]]
def ff(dato, ent, sal): return subprocess.run(["ffmpeg", "-v", "error", *ent, "-i", "-", *sal, "-"], input=dato, capture_output=True, check=True).stdout
PCM = ["-f", "s16le", "-ar", str(HZ), "-ac", "1"]; num = lambda b: np.frombuffer(b, np.int16) / 32768
def sbc(x): y = num(ff(ff((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes(), PCM, ["-ar", "44100", "-ac", "2", "-c:a", "sbc", "-b:a", "200k", "-f", "sbc"]), ["-f", "sbc"], PCM)); return np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]
nivel = lambda x: np.sqrt((x[np.abs(x) > .01] ** 2).mean())
def cuarto(ms, rt=.4):
    n = int(rt * HZ); t = np.arange(n) / HZ; d = np.zeros(n); d[[0, 64, 144, 272]] = 1, .35, -.25, .2; v = R.normal(0, 1, n) * np.exp(-t * 6.9 / rt) * (t > .003); v *= np.sqrt(.7 * (d ** 2).sum() / (v ** 2).sum())
    h = np.concatenate([np.zeros(int(ms * HZ / 1000)), np.convolve(d + v, [.5, .3, .2])[:n]]); return h / np.sqrt((h ** 2).sum())
FR = [("es-419", x) for x in ("Haz clic en guardar", "Escribe un correo para Andrea y no lo envíes todavía", "Baja un poco y cierra la pestaña", "Crea una nota nueva")] + [("en-us", x) for x in ("Open the browser and search for flights to Bogota", "Write an email to Andrea but do not send it yet", "Scroll down a bit and close the tab")]
P, T, p = [np.zeros(HZ * 6)], [], 6.0
for v, f in FR: a = decir(f, v.encode()); a *= .08 / nivel(a); T.append((p, p + len(a) / HZ, f)); P += [a, np.zeros(int(HZ * 2.2))]; p += len(a) / HZ + 2.2
YO = np.concatenate(P)
VIDEO = num(subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], *PCM, "-"], capture_output=True, check=True).stdout) if len(sys.argv) > 1 else decir("Bienvenidos a un nuevo video. Hoy vamos a hablar de los viajes más baratos de este año y de cómo encontrarlos sin perder horas. Primero, revisa siempre varias fechas. Segundo, no te quedes con la primera página que abras. Y tercero, cuéntanos en los comentarios cuál fue tu mejor viaje, porque la próxima semana vamos a leer algunos.", b"es+m3", 165)
def escena(db, ms):
    r = np.zeros(len(YO)); b = np.resize(VIDEO, len(YO) - HZ); r[HZ:] = b * .12 / nivel(b); e = np.fft.irfft(np.fft.rfft(np.tanh(sbc(r) * 2) / 2, 2 * len(r)) * np.fft.rfft(cuarto(ms), 2 * len(r)))[:len(r)]
    return YO + (0 if db is None else e * .08 * 10 ** (db / 20) / nivel(e)) + R.normal(0, .0015, len(YO)), r
def limpiar(m, r): f = Eco(); return np.concatenate([f.bloque(m[i:i + N], r[i:i + N]) for i in range(0, len(m) // N * N, N)])
v = Voz(None); norm = lambda x: re.sub(r"[^a-z0-9áéíóúñ ]", "", x.lower()).split()
def oir(x):
    t = [0.]
    def tr():
        for i in range(0, len(x), HZ // 10): t[0] = i / HZ; yield x[i:i + HZ // 10].astype(np.float32)
    H = [(t[0], q) for q in v.frases(tr())]; bien = tot = 0; mias = set()
    for a, b, f in T:
        c = [(i, q) for i, (s, q) in enumerate(H) if a + .2 < s < b + 3 and i not in mias]; bien += sum(z.size for z in difflib.SequenceMatcher(None, norm(f), norm(" ".join(q for _, q in c))).get_matching_blocks()); tot += len(norm(f))
        mias |= {i for i, q in c if difflib.SequenceMatcher(None, norm(f), norm(q)).ratio() > .35}
    return 100 * bien / tot, len(H) - len(mias)
print(f"{v.donde[:40]} | palabras bien y frases inventadas", flush=True); malo = 0
for n, db, ms in (("parlante en silencio", None, 220), ("video igual de fuerte que tú, Bluetooth", 0, 220), ("video el doble de fuerte, Bluetooth", 6, 220), ("video igual de fuerte, por cable", 0, 15)):
    m, r = escena(db, ms); r = r * (db is not None); a, t = oir(m), time.monotonic(); y = limpiar(m, r); t = (time.monotonic() - t) / (len(m) / HZ) * 100; b = oir(y); malo += b[0] < 80 or b[1] > 1
    print(f"{'BIEN' if b[0] >= 80 and b[1] <= 1 else 'MAL '} {n:40s} sin quitar el eco {a[0]:3.0f} % y {a[1]} | quitándolo {b[0]:3.0f} % y {b[1]} | {t:.1f} % de un núcleo", flush=True)
sys.exit(malo)
