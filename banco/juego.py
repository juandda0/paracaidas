"""¿Le llegan los clics a algo que mira el mouse una vez por fotograma, como un juego?"""
from comun import *
from paracaidas.manos import Manos
APP = r"""
import gi,sys; gi.require_version("Gtk","4.0"); from gi.repository import Gtk
def a(x):
    v=Gtk.ApplicationWindow(application=x); d=Gtk.DrawingArea(hexpand=True,vexpand=True); v.set_child(d); e={"b":0,"antes":0,"vistos":0,"reales":0}
    g=Gtk.GestureClick(); d.add_controller(g)
    def p(*_): e["b"]=1; e["reales"]+=1
    def s(*_): e["b"]=0
    def t(*_):
        if e["b"] and not e["antes"]: e["vistos"]+=1
        e["antes"]=e["b"]; open(sys.argv[1],"w").write(f"{e['vistos']} {e['reales']}"); return True
    g.connect("pressed",p); g.connect("released",s); d.add_tick_callback(t); v.maximize(); v.present()
x=Gtk.Application(application_id="co.p.J"); x.connect("activate",a); x.run([])
"""
m = persona(); s = portal(m); o = Ojo(s); R = os.environ["HOME"] + "/j.txt"; subprocess.Popen(["/usr/bin/python3", "-W", "ignore", "-c", APP, R]); time.sleep(2.5)
H = Manos(s, o); T = []; N = 40
for i in range(N): t = time.monotonic(); H.clic(300 + i * 15, 400); T.append(time.monotonic() - t); time.sleep(.12)
time.sleep(.3); v, r = map(int, open(R).read().split())
print(f"{'BIEN' if v == N else 'MAL '} el juego vio {v}/{N} clics (llegaron {r}) | cada clic ocupa {sorted(T)[N // 2] * 1000:.0f} ms | trabadas {trabadas()}", flush=True); os._exit(0)
