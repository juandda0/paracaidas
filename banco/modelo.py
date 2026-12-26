"""Elegir el modelo en el menú, como una persona: se aplica a la próxima orden y se recuerda al reabrir. Usa Claude."""
from comun import *
import cv2
from paracaidas import modelos
from paracaidas.manos import Manos
F = os.environ["FOTOS"]; m = persona(); om = Ojo(m); H = Manos(m, om); portal(m).cerrar(); time.sleep(.5); n = [0]; mal = [0]
def foto(): n[0] += 1; cv2.imwrite(f"{F}/modelo_{n[0]}.png", om.actual.bgr)
def abrir(*a): p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "paracaidas", *a], cwd=AQ + "/..", env={**os.environ, "PARACAIDAS_PORTAL": "1", "PARACAIDAS_MASCOTA": "publica"}); time.sleep(8); return p
def cerrar(p): p.send_signal(15); p.wait(10); time.sleep(1)
def usa(p):  # lo que de verdad recibió el CLI, no lo que dice la interfaz
    q = subprocess.run(["ps", "--ppid", str(p.pid), "-ww", "-o", "args="], capture_output=True, text=True).stdout
    return re.findall(r"--model (\S+)", q)
def ver(que, hay, espero): b = hay == espero; mal[0] += not b; print(f"{que:44s} {'BIEN' if b else 'MAL'}  {hay}", flush=True)
def elegir(pos):  # clic derecho; «Modelo» es la quinta fila desde abajo: Salir, Olvidar, Palabras, Tamaño, Modelo
    H.clic(640, 100, "der"); time.sleep(.6); [H.combo("up") for _ in range(5)]; time.sleep(.2); H.combo("right"); time.sleep(.5); foto()
    H.combo("home"); [H.combo("down") for _ in range(pos)]; time.sleep(.2); foto(); H.combo("enter"); time.sleep(.6); foto()
def orden(t): H.clic(640, 100); time.sleep(.6); H.escribir(t); H.combo("enter"); time.sleep(7)
a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/formulario.py", os.environ["HOME"] + "/r.json"], stderr=subprocess.DEVNULL); time.sleep(2)
p = abrir(); ver("de fábrica", usa(p), ["claude-opus-5-5"])
elegir(3); ver("guardado al elegir", modelos.leer(), "claude-haiku-5-5")
orden("¿Qué dice el título de la ventana? Solo respóndeme"); foto(); ver("la orden siguiente", usa(p), ["claude-haiku-5-5"]); cerrar(p)
p = abrir(); ver("al reabrir", usa(p), ["claude-haiku-5-5"]); cerrar(p)
p = abrir("--modelo", "sonnet"); ver("--modelo sonnet", usa(p), ["claude-sonnet-5-5"]); ver("--modelo no cambia lo guardado", modelos.leer(), "claude-haiku-5-5"); cerrar(p)
modelos.ELEGIDO.write_text("basura\n"); ver("archivo dañado", modelos.leer(), "claude-opus-5-5")
print("fallos", mal[0], "| trabadas", trabadas(), flush=True); a.kill(); os._exit(mal[0] > 0)
