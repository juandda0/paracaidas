"""Sostener una tecla más de medio segundo hace que GNOME la repita. ¿Lo toma el vigilante por una persona? Sin Claude."""
from comun import *
import paracaidas.juego as J
from paracaidas.manos import Frenado
from paracaidas.piloto import Piloto
m = persona(); s = portal(m); o = Ojo(s); h = hoja(); P = Piloto(s, o); P.cerebro.cerrar(); H = P.manos; o.reanudar(); H.clic(640, 200); N = int(sys.argv[1]) if len(sys.argv) > 1 else 10; mal = 0
def ronda(f):
    H.alto_total.clear(); s.ultima_entrada = time.monotonic(); P.activo = True
    try: f()
    except Frenado: pass
    r = H.alto_total.is_set(); P.activo = False; s.soltar_todo(); time.sleep(.3); return r
def viva():
    g = J.Juego(P, (0, 70, 1280, 800), "x"); t = time.monotonic()
    try:
        while time.monotonic() - t < 2.5: g._sostener(0xFF51, .14); time.sleep(.03)
    finally: g._soltar(); time.sleep(.1); g.cerrar()
for n, f in (("sostener 2 s de una vez", lambda: H.pulsar(0xFF51, 2.0)), ("renovarla 2,5 s en tiempo real", viva)):
    k = sum(ronda(f) for _ in range(N)); mal += k; print("MAL " if k else "BIEN", f"{n}: {k}/{N} frenos falsos", flush=True)
# y con la tecla sostenida, tu mouse sí debe frenar
R = []
for _ in range(N):
    H.alto_total.clear(); s.ultima_entrada = time.monotonic(); P.activo = True; t = threading.Thread(target=lambda: ronda_(), daemon=True)
    def ronda_():
        try: H.pulsar(0xFF51, 3.0)
        except Frenado: pass
    t.start(); time.sleep(1.2); falso = H.alto_total.is_set(); a = time.monotonic()
    for k in range(60):
        m.mover(600 + k * 3, 400)
        if H.alto_total.is_set(): break
        time.sleep(.008)
    R.append(None if falso or not H.alto_total.wait(.5) else (time.monotonic() - a) * 1000); t.join(); P.activo = False; time.sleep(.2)
v = [r for r in R if r]; print("BIEN" if len(v) == N else "MAL ", f"frenar con una tecla sostenida: {len(v)}/{N}, máx {max(v or [0]):.0f} ms | trabadas {trabadas()}", flush=True); h.kill(); os._exit(0)
