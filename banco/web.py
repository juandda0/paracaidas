"""Un juego web de verdad, en un navegador con perfil vacío dentro del GNOME aislado. Usa Claude e internet.
web.py URL segundos "orden"      (sin orden: solo abre y toma fotos)"""
from comun import *
import cv2
import paracaidas.piloto as P
from paracaidas.juego import DIARIO
URL, SEG = sys.argv[1], float(sys.argv[2]); ORDEN = sys.argv[3] if len(sys.argv) > 3 else None; F = os.environ["FOTOS"]; H = os.environ["HOME"]
m = persona(); s = portal(m); ojo = Ojo(s); t0 = time.monotonic()
NAV = [os.environ.get("NAVEGADOR", "brave-browser"), f"--user-data-dir={H}/nav", "--no-first-run", "--no-default-browser-check", "--password-store=basic", "--ozone-platform=wayland", "--start-maximized", "--disable-session-crashed-bubble", URL]
a = subprocess.Popen(NAV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
p = P.Piloto(s, ojo, os.environ.get("MODELO", "claude-opus-5-5"), avisar=lambda t, d: t == "fase" or print(f"   {time.monotonic() - t0:6.1f} {t} {str(d)[:170]}", flush=True),
             preguntar=lambda q: (print("   PREGUNTA", q, flush=True), "Reject everything optional, and go on.")[1]); p._vigilar_usuario = False
def mirar():
    for i in range(9999): time.sleep(8); cv2.imwrite(f"{F}/web_{i:02d}.png", ojo.actual.bgr)
time.sleep(12); ojo.reanudar(); time.sleep(.5); cv2.imwrite(f"{F}/web_inicio.png", ojo.actual.bgr)
if ORDEN:
    threading.Thread(target=mirar, daemon=True).start()
    threading.Thread(target=lambda: (time.sleep(SEG), p.activo and p.frenar("fin de la prueba")), daemon=True).start()
    try: r = p.hacer(ORDEN)
    except Exception as e: r = f"ERROR {type(e).__name__}: {e}"
    print("RES", round(time.monotonic() - t0, 1), "s |", r, "|", p.total, "| trabadas", trabadas(), flush=True); ojo.reanudar(); time.sleep(.3); cv2.imwrite(f"{F}/web_final.png", ojo.actual.bgr)
    if DIARIO.exists(): open(f"{F}/web.diario", "w").write(DIARIO.read_text())
else: time.sleep(SEG); cv2.imwrite(f"{F}/web_inicio.png", ojo.actual.bgr)
a.terminate(); time.sleep(1); os._exit(0)
