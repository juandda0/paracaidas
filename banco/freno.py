"""¿Distingue tu mouse del suyo por el permiso oficial, incluso mientras actúa sin parar?"""
from comun import *
import numpy as np
from gi.repository import Gio, GLib
m = persona(); s = portal(m); bus = Gio.bus_get_sync(Gio.BusType.SESSION)
def ultima():
    a = time.monotonic(); r = bus.call_sync("org.gnome.Mutter.IdleMonitor", "/org/gnome/Mutter/IdleMonitor/Core", "org.gnome.Mutter.IdleMonitor", "GetIdletime", None, GLib.VariantType("(t)"), 0, 500, None).unpack()[0]
    return time.monotonic() - r / 1000, a
alto = threading.Event()
def actuar():
    i = 0
    while not alto.is_set():
        i += 1; s.mover(100 + i % 500, 200)
        if i % 3 == 0: s.boton("izq", True); s.boton("izq", False)
        if i % 5 == 0: s.tecla(0x61, True); s.tecla(0x61, False)
        time.sleep([0, .004, .03, .09][i % 4])
h = threading.Thread(target=actuar); h.start(); d = []; fin = time.monotonic() + 12
while time.monotonic() < fin:
    u, _ = ultima(); d.append((u - s.ultima_entrada) * 1000); time.sleep(.003)
alto.set(); h.join(); d = np.array(d); print(f"propio: n={len(d)} p50 {np.median(d):.1f} p99.9 {np.percentile(d,99.9):.1f} max {d.max():.1f} ms", flush=True)

from paracaidas.manos import Frenado
from paracaidas.piloto import Piloto
import random
N = int(sys.argv[1]) if len(sys.argv) > 1 else 25
o = Ojo(s); P = Piloto(s, o); H = P.manos; random.seed(4)
def trabajar(r):
    try:
        while time.monotonic() < r["fin"]: random.choice([lambda: H.clic(640, 700), lambda: H.escribir("hola mundo 123"), lambda: time.sleep(.2), lambda: H.arrastrar([(300, 300), (700, 400)])])()
    except Frenado: pass
def ronda(toque):
    H.alto_total.clear(); s.ultima_entrada = time.monotonic(); P.activo = True; r = {"fin": time.monotonic() + 2.5}; h = threading.Thread(target=trabajar, args=(r,)); h.start(); time.sleep(random.uniform(.2, .9))
    falso = H.alto_total.is_set(); t = time.monotonic(); toque(); ok = H.alto_total.wait(1); dt = (time.monotonic() - t) * 1000; h.join(); P.activo = False; return falso, dt if ok else None
def mover(n=20):
    for i in range(n):
        m.mover(600 + i * 3, 400)
        if H.alto_total.is_set(): return
        time.sleep(.008)
def una(): m.tecla(0xFF1B, True); time.sleep(.07); m.tecla(0xFF1B, False)  # lo que dura una pulsación humana
def clicar(): m.boton("der", True); time.sleep(.08); m.boton("der", False)
for n, f in (("mover el mouse 0,16 s", mover), ("mover el mouse 0,5 s", lambda: mover(62)), ("una pulsación de Esc", una), ("un clic", clicar)):
    R = [ronda(f) for _ in range(N)]; v = [b for _, b in R if b is not None]; print(f"{n}: frenó {len(v)}/{N}, p50 {np.median(v):.0f} ms, max {max(v):.0f} ms, frenos falsos {sum(a for a, _ in R)}", flush=True)
P.activo = True; H.alto_total.clear(); s.ultima_entrada = time.monotonic(); trabajar({"fin": time.monotonic() + 20}); print("20 s trabajando sin tocar nada, ¿freno falso?:", H.alto_total.is_set(), "| trabadas", trabadas(), flush=True); os._exit(0)
