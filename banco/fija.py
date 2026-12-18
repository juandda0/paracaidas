"""La interfaz queda fija, y se despierta al oír «Claude». Audio sintético, nunca el micrófono."""
from comun import *
import cv2, numpy as np
from paracaidas.manos import Manos
from paracaidas.mascota import PIEL
F = os.environ["FOTOS"]; m = persona(); om = Ojo(m); H = Manos(m, om); portal(m).cerrar(); time.sleep(.5)
guion = os.environ["HOME"] + "/guion.txt"
open(guion, "w").write("""14|es-419|La reunión es mañana a las diez de la mañana
3|es-419|Abre el historial
3|en-us|Claude
2.5|es-419|Abre el historial
3|es-419|Cierra el historial
16|es-419|Abre el historial
3|en-us|Claude, open the history
""")
env = {**os.environ, "PARACAIDAS_PORTAL": "1", "PARACAIDAS_MASCOTA": "publica", "HF_HOME": os.environ["REAL_HOME"] + "/.cache/huggingface", "PARACAIDAS_MIC": f"{sys.executable}|{AQ}/mic_falso.py|{guion}"}
a = [subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/formulario.py", os.environ["HOME"] + "/r.json"], stderr=subprocess.DEVNULL)]; time.sleep(2)
def abrir(**mas): return subprocess.Popen([sys.executable, "-W", "ignore", "-m", "paracaidas"], cwd=AQ + "/..", env={**env, **mas})
def microfono(): return subprocess.run(["pgrep", "-P", str(p.pid), "-f", "mic_falso"], capture_output=True).returncode == 0
# 1. De fábrica: micrófono cerrado hasta pulsar el botón, y cerrado otra vez al pulsarlo de nuevo.
p = abrir(); time.sleep(9); r = [microfono()]; foto = om.actual.bgr[30:140, 500:780].copy()
def hasta(v, seg):
    t = time.monotonic()
    while microfono() != v and time.monotonic() - t < seg: time.sleep(.1)
    return microfono(), round(time.monotonic() - t, 1)
def boton():  # el círculo negro de la pastilla, donde esté
    z = om.actual.bgr[132:160, 560:760]; ys, xs = np.nonzero((z < 80).all(2) & (z.max(2) - z.min(2) < 10)); k = xs > np.percentile(xs, 60); xs, ys = xs[k], ys[k]; cv2.imwrite(F + "/fija_boton.png", om.actual.bgr[30:180, 480:800]); return 560 + float(np.percentile(xs, 90)) - 8, 132 + float(np.median(ys))
H.clic(*boton()); a1 = hasta(True, 40); r.append(a1[0]); time.sleep(1); H.clic(*boton()); a2 = hasta(False, 5); r.append(a2[0]); print("tiempos:", a1, a2, flush=True)
time.sleep(.5); print("micrófono de fábrica / con el botón / al apagarlo:", r, "BIEN" if r == [False, True, False] else "MAL", flush=True); cv2.imwrite(F + "/fija_fabrica.png", foto); p.send_signal(15); p.wait(10); time.sleep(1)
# 2. Con la opción encendida.
p = abrir(PARACAIDAS_ESPERA="1")
def ver(x=640, y=100):
    z = om.actual.bgr[y - 70:y + 60, x - 60:x + 60]; return int((np.abs(z.astype(int) - PIEL[::-1]).max(2) < 12).sum()) > 400
def chat(): z = om.actual.bgr[150:540, 450:830]; return bool((np.abs(z.astype(int) - 243).max(2) < 4).mean() > .5)
def fila(n, x=640, y=100): time.sleep(.9); print(f"{n:38s} {'VISIBLE' if ver(x, y) else 'NO SE VE'}", flush=True)
time.sleep(6); fila("con una ventana maximizada")
H.combo("super+d"); fila("Super+D (mostrar escritorio)"); H.combo("super+d"); time.sleep(.5)
H.combo("super+h"); fila("ventana minimizada"); H.combo("super+pagedown"); fila("otro espacio de trabajo"); H.combo("super+pageup"); time.sleep(.6)
t0 = time.monotonic(); antes = None
while time.monotonic() - t0 < float(os.environ.get("SEG", 58)):
    c = chat()
    if c != antes: print(f"  {time.monotonic()-t0:5.1f} s  historial {'ABIERTO' if c else 'cerrado'}", flush=True); cv2.imwrite(f"{F}/fija_{int(c)}.png", om.actual.bgr); antes = c
    time.sleep(.1)
if chat(): H.clic(640, 100); time.sleep(.6)  # un clic cierra el historial; otro abre el campo
H.clic(640, 100); time.sleep(.6); H.escribir("abre el historial"); time.sleep(.3); cv2.imwrite(F + "/fija_2.png", om.actual.bgr); H.combo("enter"); time.sleep(1); print("teclado en la ventana fija:", "bien" if chat() else "NO RECIBE", flush=True)
H.combo("esc"); H.arrastrar([(640, 100), (500, 160), (300, 300)]); fila("arrastrada a otro sitio", 300, 300); cv2.imwrite(F + "/fija_3.png", om.actual.bgr)
p.send_signal(15); p.wait(10); print("trabadas", trabadas(), flush=True); os._exit(0)
