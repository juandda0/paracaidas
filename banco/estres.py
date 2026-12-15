"""Miles de teclas y clics por el permiso oficial, con frenos al azar a mitad de acción."""
import random
from comun import *
from paracaidas.manos import Frenado, Manos
m = persona(); s = portal(m); o = Ojo(s); p = hoja(); H = Manos(s, o); random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1); R = int(sys.argv[1])
ABC = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,-+()=?!@#"; mal = []; teclas = clics = frenos = 0; real = s._cambiar
def contar(q, a):
    global teclas, clics
    if a: teclas += q[0] == "k"; clics += q[0] == "b"
    real(q, a)
if os.environ.get("VIEJO"):  # control: el envío sin esperar respuesta, el que trababa teclas
    from gi.repository import GLib
    s._n = lambda me, f, a: s.bus.call(s.P, s.RUTA, s.RD, me, GLib.Variant(f, a), None, 0, -1, None, None)
    from paracaidas.centinela import Centinela
    def cortar(l):
        if not s.cerrada: print("  vigilante: corta al primer aviso", flush=True); H.alto_total.set(); s.cerrar()
    if os.environ["VIEJO"] == "2": C = Centinela(cortar)
s._cambiar = contar; H.clic(640, 200); t0 = time.monotonic()
for i in range(R):  # 1. sin frenos: debe salir exacto
    if s.cerrada: break
    try:
        H.clic(640, 200); H.combo("ctrl+a"); H.combo("backspace"); n0, _ = leer(); time.sleep(.05)
        q = "".join(random.choice(ABC) for _ in range(random.choice([20, 60, 140]))); H.escribir(q); H.clic(640, 730); H.clic(640, 730, veces=2); time.sleep(.15); n, t = leer()
        if t != q or n != n0 + 3: mal.append((q, t, n - n0))
    except Frenado: break
print(f"exactitud: {R - len(mal)}/{R} rondas perfectas", mal[:2], flush=True); alto = False
def frenador():
    global frenos
    while not alto: time.sleep(random.uniform(.01, .12)); H.alto_total.set(); s.soltar_todo(); frenos += 1; time.sleep(.01); H.alto_total.clear()
h = threading.Thread(target=frenador); h.start(); t1 = time.monotonic()
while time.monotonic() - t1 < float(os.environ.get("SEG", 12)) and not s.cerrada:  # 2. con frenos en cualquier instante
    try: random.choice([lambda: H.escribir("AbC deF 123 (X)"), lambda: H.clic(640, 730), lambda: H.combo("ctrl+shift+left"), lambda: H.arrastrar([(300, 200), (700, 300)]), lambda: H.clic(640, 200, veces=2)])()
    except Exception: pass
alto = True; h.join(); s.soltar_todo(); time.sleep(.3)
if os.environ.get("VIEJO") == "2": p.kill(); time.sleep(.5); p = hoja()  # ventana limpia
ok, d = teclado_sano(m)
print(f"{teclas} teclas, {clics} clics, {frenos} frenos, {time.monotonic()-t0:.0f} s | avisos de GNOME: {trabadas()} | otro teclado con Paracaídas abierto: {'SANO' if ok else 'MAL'} ({d})", flush=True)
p.kill(); sys.stdout.flush(); os._exit(0)
