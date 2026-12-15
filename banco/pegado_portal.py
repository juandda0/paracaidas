"""Pegar por el permiso oficial, según quién sea el dueño del portapapeles. Un caso por proceso."""
from comun import *
from paracaidas.manos import Manos
caso = sys.argv[1]; m = persona(); s = portal(m); o = Ojo(s); p = hoja(); H = Manos(s, o); H.clic(640, 200); bien = 0; N = int(sys.argv[2]) if len(sys.argv) > 2 else 8; err = ""
if caso == "app": H.escribir("copiado"); H.combo("ctrl+a"); H.combo("ctrl+c"); time.sleep(.3)
if caso == "otra": m._ofrecer("de otra sesión"); time.sleep(.3)
for i in range(N):
    H.clic(640, 200); H.combo("ctrl+a"); H.combo("backspace"); time.sleep(.05); q = f"Montería ñ ¿{i}? 🚀"
    try: H.escribir(q)
    except Exception as e: err = f"{type(e).__name__}: {e}"[:150]; break
    time.sleep(.1); bien += leer()[1] == q
    if i % 2: time.sleep(.8)
time.sleep(.9); extra = ""
if caso == "app" and not s.cerrada: H.combo("ctrl+a"); H.combo("backspace"); H.combo("ctrl+v"); time.sleep(.4); extra = f"| devuelve lo copiado: {leer()[1]!r}"
print(f"{caso:7s} {bien}/{N} bien | sesión cerrada: {s.cerrada} {err} {extra} | avisos {trabadas()}", flush=True); p.kill(); os._exit(0)
