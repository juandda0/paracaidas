"""Voz sin micrófono: frases sintéticas de eSpeak (robóticas, peor caso) en tiempo real."""
import ctypes, os, sys, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from paracaidas.voz import HZ, Voz
L = ctypes.CDLL("libespeak-ng.so.1"); hz = L.espeak_Initialize(2, 500, None, 0); L.espeak_SetParameter(1, 150, 0); S = []
CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p); cb = CB(lambda w, n, e: (S.extend(w[:n]) if w and n else None, 0)[1]); L.espeak_SetSynthCallback(cb)
def decir(t, voz):
    L.espeak_SetVoiceByName(voz); S.clear(); b = t.encode(); L.espeak_Synth(b, len(b) + 1, 0, 0, 0, 1, None, None); L.espeak_Synchronize(); a = np.array(S, np.float32) / 32768
    a = np.interp(np.arange(0, len(a), hz / HZ), np.arange(len(a)), a).astype(np.float32); on = np.nonzero(np.abs(a) > .01)[0]; return a[on[0]:on[-1]]
t = time.monotonic(); v = Voz(None, *sys.argv[1:]); print(f"carga {time.monotonic()-t:.1f} s en {v.donde[:200]}")
import difflib, re
F = [("es-419", x) for x in ("Abre el navegador y busca vuelos a Bogotá", "Haz clic en guardar", "Escribe un correo para Andrea y no lo envíes todavía", "Detente", "Abre Brave y entra a Excalidraw", "Abre Obsidian y crea una nota nueva", "Abre el historial", "Baja un poco y cierra la pestaña")] + \
    [("en-us", x) for x in ("Open the browser and search for flights to Bogota", "Click on save", "Write an email to Andrea but do not send it yet", "Stop", "Open Brave and go to Excalidraw", "Scroll down a bit and close the tab")]
norm = lambda x: re.sub(r"[^a-z0-9áéíóúñ ]", "", x.lower()).split(); tot = err = 0; lat = []
for voz, f in F:
    a = decir(f, voz.encode()); fin = [0]
    def tr():
        x = np.concatenate([np.zeros(HZ // 2, np.float32), a, np.zeros(HZ * 3, np.float32)]) + np.random.default_rng(0).normal(0, .002, len(a) + HZ * 7 // 2).astype(np.float32)
        t0 = time.monotonic(); fin[0] = t0 + .5 + len(a) / HZ
        for i in range(0, len(x), HZ // 10):
            time.sleep(max(0, t0 + (i + HZ // 10) / HZ - time.monotonic())); yield x[i:i + HZ // 10]
    r = next(v.frases(tr()), None) or ""; m = difflib.SequenceMatcher(None, norm(f), norm(r)); bien = sum(x.size for x in m.get_matching_blocks()); tot += len(norm(f)); err += len(norm(f)) - bien; lat.append((time.monotonic()-fin[0])*1000); print(getattr(v, "idioma", "-"), f"{(time.monotonic()-fin[0])*1000:5.0f} ms tras callar | whisper {v.ms[-1]:.0f} ms | {f!r} -> {r!r}")

print(f"TOTAL {100*(tot-err)/tot:.0f}% de palabras bien | p50 {np.median(lat):.0f} ms tras callar")
