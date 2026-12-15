"""El programa muere con teclas y el mouse pulsados. ¿Queda sano el teclado del usuario?"""
import signal
from comun import *
HIJO = r"""
import sys,time,signal,threading; sys.path.insert(0,sys.argv[1])
from comun import *
s=SesionPortal(); o=Ojo(s); s.mover(640,200); modo=sys.argv[2]
for k in (0xFFE1,0x61,0x73,0xFFE3): s.tecla(k,True)
s.boton("izq",True); print("pulsado",flush=True)
if modo=="excepcion": raise RuntimeError("fallo a propósito")
time.sleep(60)
"""
m = persona(); portal(m).cerrar(); p = hoja(); ok, d = teclado_sano(m); print("antes:", "SANO" if ok else "MAL", d, flush=True)
for modo in ("SIGKILL", "SIGTERM", "SIGINT", "excepcion"):
    h = subprocess.Popen([sys.executable, "-W", "ignore", "-c", HIJO, AQ, modo], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); h.stdout.readline(); time.sleep(.4)
    if modo != "excepcion": h.send_signal(getattr(signal, modo))
    h.wait(10); p.kill(); time.sleep(.6); p = hoja(); ok, d = teclado_sano(m); print(f"{modo:9s} | después: {'SANO' if ok else 'MAL'} ({d})", flush=True)
p.kill(); os._exit(0)
