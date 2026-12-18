"""GNOME se congela un momento mientras el agente escribe y registra tarde esas teclas: ¿se frena solo? ¿Y tu mouse sigue frenando?"""
import random, signal
from comun import *
from gi.repository import Gio, GLib
from paracaidas.manos import Frenado
from paracaidas.piloto import Piloto
assert os.environ["PARACAIDAS_AISLADO"] == "1"
bus = Gio.bus_get_sync(Gio.BusType.SESSION)  # el bus del banco: este pid nunca es el de tu escritorio
GS = bus.call_sync("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "GetConnectionUnixProcessID", GLib.Variant("(s)", ("org.gnome.Shell",)), None, 0, 999, None).unpack()[0]
assert "--headless" in open(f"/proc/{GS}/cmdline").read()
TIRON = float(os.environ.get("TIRON", .035)); N = int(sys.argv[1]) if len(sys.argv) > 1 else 20; random.seed(7)
m = persona(); s = portal(m); o = Ojo(s); h = hoja(); P = Piloto(s, o); H = P.manos; H.clic(640, 200)
def congelar(seg):
    os.kill(GS, signal.SIGSTOP)
    try: time.sleep(seg)
    finally: os.kill(GS, signal.SIGCONT)
def ronda(tocar):
    H.alto_total.clear(); s.ultima_entrada = time.monotonic(); P.activo = True
    def escribir():
        try: H.escribir("hola mundo 123")
        except Frenado: pass
    t = threading.Thread(target=escribir); t.start(); time.sleep(random.uniform(0, .12)); congelar(random.uniform(.1, .35)); dt = None
    if tocar:  # la mano empieza justo al descongelarse, lo más difícil de distinguir
        a = time.monotonic()
        for i in range(60):
            m.mover(400 + i * 3, 300); time.sleep(.008)
            if H.alto_total.is_set(): dt = (time.monotonic() - a) * 1000; break
    t.join(); time.sleep(.35); f = H.alto_total.is_set(); P.activo = False; time.sleep(.3); return f, dt
f = sum(ronda(False)[0] for _ in range(N)); print("BIEN" if not f else "MAL ", f"GNOME congelado mientras escribe: se frenó solo {f}/{N}", flush=True)
R = [d for _, d in (ronda(True) for _ in range(N)) if d]; print("BIEN" if len(R) == N else "MAL ", f"mover el mouse tras el atasco: frenó {len(R)}/{N}, máx {max(R or [0]):.0f} ms", flush=True)
def lento(mano=True):  # GNOME a tirones sin parar: el freno puede tardar más, pero no desaparecer
    H.alto_total.clear(); s.ultima_entrada = time.monotonic(); P.activo = True; fin = time.monotonic() + 4; dt = None
    def escribir():
        try:
            while time.monotonic() < fin: H.escribir("hola mundo 123")
        except Frenado: pass
    def tirones():
        while time.monotonic() < fin and not H.alto_total.is_set(): congelar(TIRON); time.sleep(.006)
    ts = [threading.Thread(target=x) for x in (escribir, tirones)]; [x.start() for x in ts]; time.sleep(.3); a = time.monotonic(); i = 0
    while time.monotonic() < fin:
        i += 1; mano and m.mover(400 + i % 200, 300); time.sleep(.008)
        if H.alto_total.is_set(): dt = (time.monotonic() - a) * 1000; break
    [x.join() for x in ts]; P.activo = False; time.sleep(.3); return dt
L = [d for d in (lento() for _ in range(N)) if d]; print("BIEN" if len(L) == N else "MAL ", f"mover el mouse con GNOME a tirones: frenó {len(L)}/{N}, p50 {sorted(L)[len(L) // 2] if L else 0:.0f}, máx {max(L or [0]):.0f} ms", flush=True)
q = sum(bool(lento(False)) for _ in range(N)); print("BIEN" if not q else "MAL ", f"GNOME a tirones y nadie toca nada: se frenó solo {q}/{N}", flush=True)
print("trabadas", trabadas(), flush=True); h.kill(); os._exit(f + q > 0 or len(R) < N or len(L) < N)
