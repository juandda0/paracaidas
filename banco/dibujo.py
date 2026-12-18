"""El dibujo en la ventana real: quieto no gasta, no frena al agente, deja pasar los clics. No usa Claude."""
from comun import *
import cv2
VENTANA = r"""
import sys, threading; sys.path.insert(0, sys.argv[1])
from paracaidas.panel import ENCIMA, QApplication
from paracaidas.lienzo import Lienzo
from PyQt6.QtCore import QObject, pyqtSignal
class S(QObject): l = pyqtSignal(str)
a = QApplication([]); w = Lienzo(ENCIMA, lambda: print(w.cajas, flush=True)); s = S(); s.l.connect(w.agregar)
threading.Thread(target=lambda: [s.l.emit(l.strip()) for l in sys.stdin], daemon=True).start(); print("listo", flush=True); a.exec()
"""
m = persona(); m.ancho, m.alto = map(int, os.environ.get("TAM", "1280x800").split("x")); o = Ojo(m); h = hoja(); F = os.environ.get("FOTOS"); mal = 0
p = subprocess.Popen([sys.executable, "-W", "ignore", "-c", VENTANA, AQ + "/.."], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1); p.stdout.readline()
def oir():
    for l in p.stdout: o.ignorar = eval(l)
threading.Thread(target=oir, daemon=True).start()
def di(*ls): [p.stdin.write(l + "\n") for l in ls]
def cpu(): q = open(f"/proc/{p.pid}/stat").read().rsplit(")", 1)[1].split(); return (int(q[11]) + int(q[12])) / os.sysconf("SC_CLK_TCK")
def ver(n, ok, d): global mal; mal += not ok; print("BIEN" if ok else "MAL ", n, d, flush=True)
def asentar(*ls):
    """Cuánto hace esperar al agente un dibujo que sale justo después de su última acción."""
    di("clear"); time.sleep(.8); t = time.monotonic(); di(*ls); time.sleep(.05); r = o.asentar(t); return round(time.monotonic() - t, 2), r
def gasto(seg=4): n, t, c = o.actual.n, time.monotonic(), cpu(); time.sleep(seg); d = time.monotonic() - t; return round((cpu() - c) / d * 100, 1), round((o.actual.n - n) / d, 1)
t0 = time.monotonic()  # el escritorio recién abierto se mueve solo: medir cuando pare
while time.monotonic() - t0 < 40 and gasto(2)[1] > 2: pass
SEÑAL = ["step 1 100 200 300 240 Nombre", "arrow 700 500 520 300 Aquí", "circle 600 600 760 640", "note 900 300 Léelo primero"]
t, r = asentar(*SEÑAL); ver("señales quietas, espera del agente", t < .5 and not r, f"{t} s"); time.sleep(.5)
if F: cv2.imwrite(F + "/dibujo_quieto.png", o.actual.bgr)
c, f = gasto(); ver("señales quietas, gasto", c < 2 and f < 2, f"{c} % de un núcleo, {f} cuadros/s")
t, r = asentar("box 100 200 300 240 ~pulse", "arrow 700 500 520 300 ~flow"); ver("animadas, espera del agente", t < .5 and not r, f"{t} s"); time.sleep(1.5); c, f = gasto(); ver("animadas, gasto", c < 30, f"{c} % de un núcleo, {f} cuadros/s")
gato = [l for l in open(AQ + "/gato.txt").read().splitlines() if l]; di("clear", *gato); time.sleep(.2); c, f = gasto(6); ver("trazando una ilustración", c < 60 and f > 20, f"{c} % de un núcleo, {f} cuadros/s"); time.sleep(6)
if F: cv2.imwrite(F + "/dibujo_gato.png", o.actual.bgr)
c, f = gasto(); ver("ilustración terminada, gasto", c < 2 and f < 2, f"{c} % de un núcleo, {f} cuadros/s")
di("clear", f"spot 500 {m.alto-140} 800 {m.alto-40}", f"step 1 500 {m.alto-140} 800 {m.alto-40} Aquí"); time.sleep(1); n0 = leer()[0]; t = time.monotonic(); m.mover(640, m.alto - 80); time.sleep(.1); m.boton("izq", True); m.boton("izq", False); time.sleep(.4)
ver("clic a través del dibujo", leer()[0] == n0 + 1, ""); ver("y el agente ve la reacción debajo", bool(o.cambios_desde(t)), "")
di("clear", "shape rojo 3 M0 0 L99999999 1 Z", "box 1 2", "box nan 1 2 3", "hoja 0 0 99999 -5", "pen azul 900 M0 0", "shade rojo M0 0 L9 9 L0 9 Z", "txt 5 5 0 x", *["step 1 0 0 1 1 " + "m" * 300] * 5); time.sleep(1); di("clear", "box 300 300 500 400 Sigo"); time.sleep(.6)
ver("líneas malas no lo tumban", p.poll() is None and bool(o.ignorar is not None), "")
di("clear"); time.sleep(.5); p.terminate(); h.kill(); print("fallos", mal, flush=True); os._exit(mal > 0)
