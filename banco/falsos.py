"""Frenos que NO deben ocurrir, y uno que sí. Con un Claude de mentira: no gasta cupo."""
from comun import *
from paracaidas.piloto import Piloto
class Falso:
    """Responde siempre el mismo guion; cada respuesta tarda 0,7 s, como el real."""
    guion = []
    def turno(self, *_):
        time.sleep(.7)
        for l in (self.guion.pop(0) if self.guion else ["fin listo"]): yield "texto", l + "\n"
        yield "fin", {"error": None, "total": .7, "primer_token": .7, "salida": 1, "cache": 1, "nuevo": 1}
    def interrumpir(self): pass
    def cerrar(self): pass
import contextlib, io
m = persona(); s = portal(m); o = Ojo(s); p = hoja(); ev = []
P = Piloto(s, o, avisar=lambda t, d: ev.append((time.monotonic(), t, d)), preguntar=lambda q: responder()); P.cerebro.cerrar(); P.cerebro = Falso(); N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
def tarea(*guion, junto=None):
    """Corre una tarea; `junto` es lo que hace la persona a la vez. Devuelve si hubo freno."""
    ev.clear(); Falso.guion = [list(g) for g in guion]
    if junto: h = threading.Thread(target=junto); h.start()
    with contextlib.redirect_stdout(io.StringIO()): P.hacer("x")
    if junto: h.join()
    time.sleep(.3); return any(e[1] == "freno" for e in ev)
def mover(seg, y=400):
    t = time.monotonic(); i = 0
    while time.monotonic() - t < seg: i += 1; m.mover(500 + i % 200, y); time.sleep(.008)
def soltar_enter(): time.sleep(.08); m.tecla(0xFF0D, False)
def responder(): m.mover(499, 400); threading.Thread(target=lambda: (time.sleep(.06), mover(.45)), daemon=True).start(); return "Sí"
def buscador(): r = tarea(["k super", "w", "t brave", "w"], ["fin ok"]); s.combinar([0xFF1B]); time.sleep(.2); s.combinar([0xFF1B]); time.sleep(.5); return r
def enter(): m.tecla(0xFF0D, True); return tarea(["c 640 200", "t hola", "w"], ["fin ok"], junto=soltar_enter)
def pregunta(): return tarea(["c 640 200", "ask ¿sigo?"], ["c 640 200", "t hola"], ["fin ok"])
def insiste():  # quien de verdad no suelta el mouse: debe frenar sin haber actuado
    f = tarea(["c 640 200", "t hola"], ["fin ok"], junto=lambda: mover(2.6)); return f and not P.hechas
for n, f, debe in (("abrir una app desde el buscador", buscador, 0), ("soltar Enter después de mandar la orden", enter, 0), ("responder con clic y quitar la mano", pregunta, 0), ("no soltar nunca el mouse", insiste, 1)):
    k = sum(bool(f()) for _ in range(N)); print(f"\n{'BIEN' if k == debe * N else 'MAL '} {n}: {k}/{N} frenos (debe ser {debe * N})", flush=True)
print("trabadas", trabadas(), flush=True); os._exit(0)
