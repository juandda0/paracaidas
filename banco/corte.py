"""El usuario pulsa el botón naranja de GNOME: ¿se entera, para, y reabre solo con otra orden?"""
import os, subprocess, sys, threading, time
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQ, ".."))
from paracaidas.escritorio import SesionMutter, SesionPortal
from paracaidas.ojo import Ojo
from paracaidas.piloto import Piloto
P = lambda *a: print(*a, flush=True)
m = SesionMutter(); om = Ojo(m); m.tecla(0xFF1B, True); m.tecla(0xFF1B, False); time.sleep(1); c = {}
h = threading.Thread(target=lambda: c.update(s=SesionPortal())); h.start(); time.sleep(5)
clic = lambda x, y: (m.mover(x, y), m.boton("izq", True), m.boton("izq", False), time.sleep(.8))
clic(890, 323); clic(927, 189); h.join(10); s = c["s"]; o = Ojo(s)
def abrir(): s = SesionPortal(); return s, Ojo(s)
a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/formulario.py", os.environ["HOME"] + "/r.json"], stderr=subprocess.DEVNULL); time.sleep(2)
acc = []; p = Piloto(s, o, avisar=lambda t, d: acc.append((time.monotonic(), t, d)), reabrir=abrir); p._vigilar_usuario = False; r = {}
t = threading.Thread(target=lambda: r.update(x=p.hacer("Haz clic en cada campo, uno por uno, mirando entre cada uno, y repite 5 veces."))); t.start()
while not any(e[1] == "accion" for e in acc): time.sleep(.01)
time.sleep(1); t0 = time.monotonic(); clic(*map(float, sys.argv[1].split(","))); t.join(15)
P("cerrada:", s.cerrada, "| respondió:", r.get("x"), f"| {time.monotonic()-t0:.1f} s")
P("otra orden ->", p.hacer("Escribe Ana en Correo, sin guardar."), "| sesión nueva:", p.s is not s); os._exit(0)
