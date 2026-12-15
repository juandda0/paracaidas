"""Se cae el servicio de permisos de GNOME a mitad de uso: ¿reabre con la siguiente orden?"""
from comun import *
import paracaidas.__main__ as M
from paracaidas.piloto import Piloto
os.environ["PARACAIDAS_PORTAL"] = "1"; m = persona(); portal(m).cerrar(); time.sleep(.5); s, o = M.abrir(); p = hoja()
P = Piloto(s, o, reabrir=M.abrir); P._vigilar_usuario = False
print("1:", P.hacer("Escribe Montería y Bogotá en el área de texto."), "|", repr(leer()[1]), flush=True)
casa = f"HOME={os.environ['HOME']}".encode()
for d in os.listdir("/proc"):  # solo el portal del GNOME aislado, nunca el tuyo
    try:
        if d.isdigit() and b"xdg-desktop-portal-gnome" in open(f"/proc/{d}/cmdline", "rb").read() and casa in open(f"/proc/{d}/environ", "rb").read().split(b"\0"): os.kill(int(d), 9); print("portal aislado derribado", flush=True)
    except OSError: pass
time.sleep(1); t = time.monotonic(); print("2:", P.hacer("Borra todo el texto y escribe Cúcuta."), "|", repr(leer()[1]), f"| {time.monotonic()-t:.1f} s | avisos {trabadas()}", flush=True); print("3:", P.hacer("Borra todo el texto y escribe Cúcuta."), "|", repr(leer()[1]), flush=True); p.kill(); os._exit(0)
