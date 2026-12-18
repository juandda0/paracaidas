"""Modo de juego sin Claude: teclas sostenidas con frenos al azar, y freno con el mouse mientras un jugador actúa sin parar."""
import random
from comun import *
import numpy as np
import paracaidas.juego as J
from paracaidas.manos import Frenado
from paracaidas.piloto import Piloto
J.REVISAR = (9999, 9999); N = int(sys.argv[1]) if len(sys.argv) > 1 else 30
m = persona(); s = portal(m); o = Ojo(s); h = hoja(); P = Piloto(s, o); P.cerebro.cerrar(); H = P.manos; random.seed(2); o.reanudar(); H.clic(640, 200)
# 1. vence sola aunque nadie la suelte, y renovarla no la suelta
g = J.Juego(P, (0, 70, 1280, 800), "x"); eventos = []; real = s._cambiar
def espia(q, a): eventos.append((time.monotonic(), q, a)); real(q, a)
s._cambiar = espia
for _ in range(10): g._sostener(0x61, .15); time.sleep(.05)
time.sleep(.4); dur = eventos[-1][0] - eventos[0][0]; hueco = (eventos[2][0] - eventos[1][0]) * 1000 if len(eventos) == 4 else 0; print("BIEN" if len(eventos) == 4 and .5 < dur < .75 and not eventos[-1][2] else "MAL ", f"renovada 10 veces: hundida {dur:.2f} s, con un retoque de {hueco:.1f} ms", flush=True)
# 2. frenos en cualquier instante
alto = False; frenos = 0
def frenador():
    global frenos
    while not alto: time.sleep(random.uniform(.01, .15)); H.alto_total.set(); s.soltar_todo(); frenos += 1; time.sleep(.01); H.alto_total.clear()
t = threading.Thread(target=frenador); t.start(); f = time.monotonic() + 15; n = 0
while time.monotonic() < f:
    try: random.choice([lambda: g._actuar(f"h {random.choice('asdf')} {random.randint(20, 300)}", True), lambda: g._actuar("k b", True), lambda: g._actuar("h left 90"), lambda: g._actuar("c 600 500", True)])(); n += 1
    except Frenado: pass
alto = True; t.join(); g._soltar(); time.sleep(.4); ok, d = teclado_sano(m); print("BIEN" if ok and not trabadas() and not s._abajo else "MAL ", f"{n} acciones, {frenos} frenos | avisos de GNOME {trabadas()} | otro teclado {d}", flush=True); g.cerrar()
# 3. mover el mouse con un jugador en tiempo real andando
COD = "import random\nEN_VIVO=True\ndef jugar(img):\n return random.choice([['h left 80'],['h right 60','k a'],['c 600 500'],['h up 120'],['h up 900'],['d 300 300 700 400'],[]])"
R = []; falsos = despues = 0
for i in range(N):
    H.alto_total.clear(); s.ultima_entrada = time.monotonic(); P.activo = True; g = J.Juego(P, (0, 70, 1280, 800), "x"); g.jaula = J.Jaula(COD, [], None); g.codigo = COD
    def correr():
        try: g._vigilar()
        except Frenado: pass
    t = threading.Thread(target=correr); t.start(); time.sleep(random.uniform(.5, 1.5)); falsos += H.alto_total.is_set(); a = time.monotonic()
    for k in range(60):
        m.mover(600 + k * 3, 400)
        if H.alto_total.is_set(): break
        time.sleep(.008)
    R.append((time.monotonic() - a) * 1000 if H.alto_total.wait(.6) else None); b = time.monotonic(); t.join(5); time.sleep(.1); despues += sum(x > b + .02 and ab for x, _, ab in eventos); eventos.clear(); P.activo = False; g.cerrar()
v = [x for x in R if x]; print("BIEN" if len(v) == N and not falsos and not despues else "MAL ", f"frenó {len(v)}/{N}, p50 {np.median(v):.0f} ms, máx {max(v):.0f} ms | frenos falsos {falsos} | pulsaciones después del freno {despues} | trabadas {trabadas()}", flush=True)
h.kill(); os._exit(0)
