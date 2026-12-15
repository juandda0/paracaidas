"""¿Salen bien las mayúsculas y símbolos desde la primera tecla de una sesión nueva?"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from paracaidas.escritorio import SesionMutter
from paracaidas.manos import Manos
from paracaidas.ojo import Ojo
import re; src = open(os.path.join(os.path.dirname(__file__), "pegado.py")).read(); app = re.search(r'app = r"""(.*?)"""', src, re.S)[1]
s0 = SesionMutter(); o0 = Ojo(s0); Manos(s0, o0).combo("esc"); time.sleep(.8); sal = os.environ["HOME"] + "/o.txt"; mal = {}; T = []; N = int(sys.argv[1]); Nueva = SesionMutter
if len(sys.argv) > 2:  # por el permiso oficial
    import threading
    from paracaidas.escritorio import SesionPortal as Nueva
    c = {}; h = threading.Thread(target=lambda: c.update(s=Nueva())); h.start(); time.sleep(5)
    for x, y in ((890, 323), (927, 189)): s0.mover(x, y); s0.boton("izq", True); s0.boton("izq", False); time.sleep(.8)
    h.join(10); c["s"].cerrar()
for i in range(N):
    p = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", "-c", app, sal]); time.sleep(1.3); s = Nueva(); o = Ojo(s); m = Manos(s, o)
    q = ["Ana", "Hola Mundo ABC", "a@B.co (X) #1", "AbCdEfGhIjKlMnOp"]; t = time.monotonic(); m.escribir("\t".join(q)); T.append(time.monotonic() - t); time.sleep(.3); h = open(sal).read().split("\n")
    for k, (a, b) in enumerate(zip(q, h)):
        if a != b: mal.setdefault(k, []).append(b)
    p.kill(); o.cerrar(); s.cerrar(); time.sleep(.2); os.path.exists(sal) and os.remove(sal)
print(f"{N} sesiones nuevas | fallos por campo:", mal or "ninguno", f"| {sum(T)/len(T)/47*1000:.1f} ms por letra")
