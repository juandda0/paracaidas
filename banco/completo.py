"""El programa entero, como lo usa una persona: mascota, orden escrita, juego web real y, al final, mover el mouse. Usa Claude e internet.
completo.py URL segundos "orden" """
from comun import *
import cv2
from paracaidas.manos import Manos
URL, SEG, ORDEN = sys.argv[1], int(sys.argv[2]), sys.argv[3]; F = os.environ["FOTOS"]; H_ = os.environ["HOME"]; m = persona(); om = Ojo(m); H = Manos(m, om); portal(m).cerrar(); time.sleep(.5)
a = subprocess.Popen(["brave-browser", f"--user-data-dir={H_}/nav", "--no-first-run", "--password-store=basic", "--ozone-platform=wayland", "--start-maximized", URL], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(14)
p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "paracaidas", *(["--modelo", os.environ["MODELO"]] if os.environ.get("MODELO") else [])], cwd=AQ + "/..", env={**os.environ, "PARACAIDAS_PORTAL": "1"}, stdout=open(f"{F}/completo.txt", "w"), stderr=subprocess.STDOUT); time.sleep(8)
def foto(n): cv2.imwrite(f"{F}/completo_{n}.png", om.actual.bgr)
H.clic(640, 100); time.sleep(.6); H.escribir(ORDEN); H.combo("enter")
for i in range(SEG // 15): time.sleep(15); foto(f"{i:02d}")
t = time.monotonic(); [(m.mover(600 + i * 3, 600), time.sleep(.008)) for i in range(60)]; time.sleep(.5); x = om.actual.bgr[260:590, 470:810].copy()  # sin los anuncios; time.sleep(3); foto("freno")
print("tras mover el mouse, ¿siguió jugando?", "sí" if (cv2.absdiff(x, om.actual.bgr[260:590, 470:810]).max(axis=2) > 40).mean() > .01 else "no", flush=True)
p.send_signal(15); p.wait(10); d = H_ + "/.local/state/paracaidas/juego.log"
if os.path.exists(d): open(f"{F}/completo.diario", "w").write(open(d).read())
from paracaidas.historial import Historial
print(*[(q, x) for _, q, x in Historial().items], sep="\n"); print("salida", p.returncode, "| trabadas", trabadas(), flush=True); a.terminate(); time.sleep(1); os._exit(0)
