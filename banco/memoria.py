"""Dos partidas de 2048: ¿la segunda arranca con el programa guardado? Y que no confunda el juego, aunque se mueva. Usa Claude."""
import contextlib, io
from comun import *
import numpy as np
import paracaidas.juego as J, paracaidas.piloto as P
from paracaidas import memoria
m = persona(); s = portal(m); ojo = Ojo(s); t0 = [0]; arranque = []; mal = 0; est = J.Juego._estrenar
def estrenar(self): arranque.append(time.monotonic() - t0[0]); est(self)
J.Juego._estrenar = estrenar; p = P.Piloto(s, ojo, os.environ.get("MODELO", "claude-opus-5-5"), preguntar=lambda q: "Sí"); p._vigilar_usuario = False
def abrir(cual): a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/juegos.py", cual, os.environ["HOME"] + "/j.json", str(int(time.time()))], stderr=subprocess.DEVNULL); time.sleep(2.5); return a
def ver(n, ok, d=""): global mal; mal += not ok; print("BIEN" if ok else "MAL ", n, d, flush=True)
def partida(cual, orden, seg):
    """Segundos hasta que el programa empieza a jugar, y jugadas que alcanzó a hacer."""
    a = abrir(cual); arranque.clear(); p.historial = []; t0[0] = time.monotonic()
    def cortar():
        while not arranque and time.monotonic() - t0[0] < 150: time.sleep(.1)
        time.sleep(seg); p.frenar("fin de la prueba")
    threading.Thread(target=cortar, daemon=True).start()
    with contextlib.redirect_stdout(io.StringIO()): p.hacer(orden)
    time.sleep(.5); import json; d = json.load(open(os.environ["HOME"] + "/j.json")); foto = ojo.actual.bgr.copy(); a.kill(); time.sleep(1); return (arranque or [None])[0], d, foto
O = "Juega 2048 tú solo hasta que yo te diga"; a, d1, f1 = partida("2048", O, 25); g = memoria.todos(); ver("primera partida: se guardó", len(g) == 1, f"arranca a los {a and round(a, 1)} s, {d1}")
if g:
    b, d2, f2 = partida("2048", "Ponte a jugar 2048 solo", 15); ver("segunda partida: reutiliza el programa", b is not None and b < 8 and d2["jugadas"] > 10, f"arranca a los {b and round(b, 1)} s, {d2}"); ver("sigue habiendo uno solo", len(memoria.todos()) == 1)
    g = memoria.todos()[0]; t = time.monotonic(); c = g.ubicar(f2); ver("lo reconoce con otras fichas", c is not None, f"{c} en {(time.monotonic() - t) * 1000:.0f} ms")
    if c:
        grande = np.full((1080, 1920, 3), 90, np.uint8); grande[137:137 + 730, 311:311 + 1280] = f2[70:800]; t = time.monotonic(); q = g.ubicar(grande); ver("lo reconoce movido, al píxel", q is not None and (q[0] - c[0], q[1] - c[1]) == (311, 67), f"{q} en {(time.monotonic() - t) * 1000:.0f} ms")
    ojo.reanudar()  # al terminar una orden el video queda en pausa
    for o in ("solitario", "frutas"): a = abrir(o); ver(f"no lo confunde con {o}", g.ubicar(ojo.actual.bgr) is None); a.kill(); time.sleep(1)
print("fallos", mal, "| trabadas", trabadas(), flush=True); os._exit(mal > 0)
