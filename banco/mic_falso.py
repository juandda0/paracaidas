"""Micrófono de mentira: dice un guion en tiempo real. Cada línea: segundos de espera|voz|frase"""
import ctypes, sys, time
import numpy as np
L = ctypes.CDLL("libespeak-ng.so.1"); hz = L.espeak_Initialize(2, 500, None, 0); L.espeak_SetParameter(1, 150, 0); S = []
CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p); cb = CB(lambda w, n, e: (S.extend(w[:n]) if w and n else None, 0)[1]); L.espeak_SetSynthCallback(cb)
P = []; R = np.random.default_rng(0)
for l in open(sys.argv[1]):
    s, voz, f = l.rstrip("\n").split("|"); S.clear(); L.espeak_SetVoiceByName(voz.encode()); b = f.encode(); L.espeak_Synth(b, len(b) + 1, 0, 0, 0, 1, None, None); L.espeak_Synchronize()
    a = np.array(S, np.float32); a = np.interp(np.arange(0, len(a), hz / 16000), np.arange(len(a)), a); P += [np.zeros(int(float(s) * 16000)), a]
x = np.concatenate(P + [np.zeros(16000 * 60)]); x = (x + R.normal(0, 60, len(x))).clip(-32768, 32767).astype(np.int16); t0 = time.monotonic()
for i in range(0, len(x), 1600):
    time.sleep(max(0, t0 + i / 16000 - time.monotonic())); sys.stdout.buffer.write(x[i:i + 1600].tobytes()); sys.stdout.buffer.flush()
