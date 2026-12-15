"""El historial, usado como lo haría una persona, por el permiso oficial."""
import json
from comun import *
import cv2
from paracaidas.manos import Manos
F = os.environ["FOTOS"]; m = persona(); om = Ojo(m); H = Manos(m, om); portal(m).cerrar(); time.sleep(.5)
from paracaidas.historial import ARCHIVO, Historial
h = Historial(); ayer = time.time() - 86400
h.items += [(ayer, "tu", "Abre Brave"), (ayer + 5, "yo", "Abrí Brave; quedó en la página de inicio.")]; h._reescribir()
a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/formulario.py", os.environ["HOME"] + "/r.json"], stderr=subprocess.DEVNULL); time.sleep(2)
p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "paracaidas"], cwd=AQ + "/..", env={**os.environ, "PARACAIDAS_PORTAL": "1"}); time.sleep(7)
n = [0]
def foto(): n[0] += 1; cv2.imwrite(f"{F}/chat_{n[0]}.png", om.actual.bgr)
def orden(t): H.escribir(t); H.combo("enter")
H.clic(640, 100); time.sleep(.5); orden("abre el historial"); time.sleep(.8); foto()
orden("Escribe Laura en Nombre y Montería en Ciudad, sin guardar"); time.sleep(1.2); foto(); time.sleep(9); foto()
orden("¿Qué dice el campo Ciudad?"); time.sleep(6); foto()
orden("cierra el historial"); time.sleep(.8); foto()
p.send_signal(15); p.wait(10); print("salida", p.returncode, "| avisos GNOME", trabadas()); print(*[(q, x) for _, q, x in Historial().items], sep="\n"); print(oct(ARCHIVO.stat().st_mode)[-3:]); sys.stdout.flush(); a.kill(); os._exit(0)
