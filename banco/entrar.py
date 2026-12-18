"""Entrar a jugar después de dibujar o de una pregunta: ¿el mouse sigue frenando, y no se frena solo? Con un Claude de mentira."""
import contextlib, io
from comun import *
import paracaidas.juego as J, paracaidas.piloto as Pi
from paracaidas.piloto import Piloto
class Falso:
    guion = []
    def __init__(self, *_): pass
    def turno(self, *_):
        time.sleep(.3)
        for l in (Falso.guion.pop(0) if Falso.guion else ["fin listo"]): yield "texto", l + "\n"
        yield "fin", {"error": None, "total": .3, "primer_token": .3, "salida": 1, "cache": 1, "nuevo": 1}
    def interrumpir(self): pass
    def cerrar(self): pass
J.Cerebro = Pi.Cerebro = Falso; J.REVISAR = (9999, 9999); N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
COD = "EN_VIVO=True\nimport random\ndef jugar(img): return random.choice([['h left 80'],['h right 60'],['c 600 500']])"
m = persona(); s = portal(m); o = Ojo(s); h = hoja(); ev = []
def responder(q):  # contesta con clic y aparta la mano, como una persona
    m.mover(499, 400); time.sleep(.03)  # GNOME ve el clic antes que la interfaz; sin esto la prueba inventaba frenos
    threading.Thread(target=lambda: [(time.sleep(.01), m.mover(500 + i, 400)) for i in range(40)], daemon=True).start(); return "Sí"
P = Piloto(s, o, avisar=lambda t, d: ev.append((time.monotonic(), t, d)), preguntar=responder); real = J.Juego.correr
def correr(self): self.codigo = COD; self.jaula = J.Jaula(COD, [], None); return real(self)
J.Juego.correr = correr; DIB = "box 100 300 300 400 mira"; PLAY = "play 0 70 1280 800 jugar"
def ronda(guion, mover):
    ev.clear(); Falso.guion = [list(g) for g in guion]; fin = {}
    def ir():
        with contextlib.redirect_stdout(io.StringIO()): fin["r"] = P.hacer("x")
    t = threading.Thread(target=ir); t.start(); time.sleep(4.5); solo = any(e[1] == "freno" for e in ev); dt = None
    if mover and not solo:
        a = time.monotonic()
        for k in range(60):
            m.mover(600 + k * 3, 400)
            if any(e[1] == "freno" for e in ev): dt = (time.monotonic() - a) * 1000; break
            time.sleep(.008)
    activo = P.activo; P.frenar("fin"); t.join(8); time.sleep(.4); return solo, dt
for n, g in (("directo", [[PLAY], ["sigue"]]), ("después de dibujar", [[DIB, PLAY], ["sigue"]]), ("después de una pregunta en el juego", [[PLAY], ["ask ¿sigo?"], ["sigue"]])):
    R = [ronda(g, True) for _ in range(N)]; solos = sum(a for a, _ in R); v = [d for _, d in R if d]
    print("BIEN" if not solos and len(v) == N else "MAL ", f"{n}: tu mouse frenó {len(v)}/{N} (máx {max(v or [0]):.0f} ms), se frenó solo {solos}/{N}", flush=True)
print("trabadas", trabadas(), flush=True); h.kill(); os._exit(0)
