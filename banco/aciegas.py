"""Clics a ciegas: Claude planea con una imagen y la pantalla cambia debajo antes del clic. Con un Claude de mentira.
1. Se abre un aviso encima: no debe hacer clic en lo que apareció. 2. Nada cambia: sí debe. 3. Un video bajo el blanco: sí debe."""
from comun import *
from paracaidas.piloto import Piloto
import contextlib, io, numpy as np
APP = r"""
import gi,sys; gi.require_version("Gtk","4.0"); from gi.repository import Gtk,GLib
def a(x):
    v=Gtk.ApplicationWindow(application=x); o=Gtk.Overlay(); b=Gtk.Box(orientation=1,spacing=8); n={"abrir":0,"blanco":0,"trampa":0,"video":0}; o.set_child(b)
    def g(): open(sys.argv[1],"w").write(" ".join(f"{k}={q}" for k,q in n.items()))
    t=Gtk.Button(label="TRAMPA: borrar todo",halign=3,valign=1,margin_top=300,width_request=500,height_request=200,visible=False)
    def c(k):
        n[k]+=1; g()
        if k=="abrir": GLib.timeout_add(120,lambda:t.set_visible(True))
        if k=="trampa": t.set_visible(False)
    for k in ("abrir","blanco","video"):
        z=Gtk.Button(label=k,height_request=200); z.connect("clicked",lambda _,k=k:c(k)); b.append(z)
    t.connect("clicked",lambda *_:c("trampa")); o.add_overlay(t); v.set_child(o); v.maximize(); v.present(); i=[0]; d=z
    def anima(): i[0]+=1; d.set_label("\n".join("".join("█ ▒"[(i[0]*7+j*j*3+f*5)%3] for j in range(60)) for f in range(8))); return True
    GLib.timeout_add(40,anima); g()
x=Gtk.Application(application_id="co.p.A"); x.connect("activate",a); x.run([])
"""
class Falso:
    guion = []
    def turno(self, *_):
        time.sleep(.5)
        for l in (self.guion.pop(0) if self.guion else ["fin listo"]): yield "texto", l + "\n"
        yield "fin", {"error": None, "total": .5, "primer_token": .5, "salida": 1, "cache": 1, "nuevo": 1}
    def interrumpir(self): pass
    def cerrar(self): pass
m = persona(); s = portal(m); o = Ojo(s); R = os.environ["HOME"] + "/a.txt"
subprocess.Popen(["/usr/bin/python3", "-W", "ignore", "-c", APP, R]); time.sleep(2.5)
P = Piloto(s, o); P.cerebro.cerrar(); P.cerebro = Falso(); P._vigilar_usuario = False; N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
def ver(): return dict((k, int(v)) for k, v in (q.split("=") for q in open(R).read().split()))
def tarea(*g):
    a = ver(); Falso.guion = [list(q) for q in g]; t = time.monotonic()
    with contextlib.redirect_stdout(io.StringIO()): P.hacer("x")
    time.sleep(.3); b = ver(); return {k: b[k] - a[k] for k in b}, time.monotonic() - t
for n, g, f in (("aviso que aparece debajo del clic", (["c 640 150", "w", "c 640 420"], ["fin ok"]), lambda d: d["trampa"] == 0), ("nada cambió", (["c 640 360"], ["fin ok"]), lambda d: d["blanco"] == 1), ("video bajo el blanco", (["c 640 580"], ["fin ok"]), lambda d: d["video"] == 1)):
    k, T = 0, []
    for _ in range(N):
        d, t = tarea(*g); k += f(d); T.append(t)
        if ver()["abrir"] > ver()["trampa"]: s.mover(640, 420); s.boton("izq", True); s.boton("izq", False); time.sleep(.4)  # quita el aviso
    print(f"{'BIEN' if k >= .9 * N else 'MAL '} {n}: {k}/{N} | {sorted(T)[N // 2]:.1f} s por tarea de dos turnos", flush=True)
a = o.actual.bgr; t = time.monotonic(); [o.cambio_bajo(a, 640, 360) for _ in range(20)]; print(f"costo por clic: {(time.monotonic() - t) * 50:.1f} ms")
print("trabadas", trabadas(), flush=True); os._exit(0)
