"""Nombre y tipo de la ventana antes y después de una tarea, y si sale en Alt+Tab. Usa Claude (una orden). Con X11=" " y FOTOS."""
from comun import *
import cv2
from paracaidas.manos import Manos
F = os.environ["FOTOS"]; m = persona(); om = Ojo(m); H = Manos(m, om); portal(m).cerrar(); time.sleep(.5)
a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/formulario.py", os.environ["HOME"] + "/r.json"], stderr=subprocess.DEVNULL); time.sleep(2)
p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "paracaidas"], cwd=AQ + "/..", env={**os.environ, "PARACAIDAS_PORTAL": "1", "PARACAIDAS_MASCOTA": "publica"}); time.sleep(9)
def x(*q): return subprocess.run(q, capture_output=True, text=True).stdout
def ver(cuando):
    ids = re.findall(r"^\s+(0x\w+) \"Paraca", x("xwininfo", "-root", "-tree"), re.M); mal = 0
    for i in ids:
        d = x("xprop", "-id", i, "_NET_WM_WINDOW_TYPE", "WM_CLASS"); ok = "DOCK" in d and '"paracaidas"' in d; mal += not ok; print("BIEN" if ok else "MAL ", cuando, " ".join(d.split()), flush=True)
    m.tecla(0xFFE9, True); m.tecla(0xFF09, True); m.tecla(0xFF09, False); time.sleep(.6); cv2.imwrite(f"{F}/ventana_{cuando}.png", om.actual.bgr); m.tecla(0xFF1B, True); m.tecla(0xFF1B, False); m.tecla(0xFFE9, False); time.sleep(.5); return mal + (not ids)
mal = ver("antes"); H.clic(640, 100); time.sleep(.6); H.escribir("Solo respóndeme hola, no toques nada"); H.combo("enter"); time.sleep(12); mal += ver("después")
p.send_signal(15); p.wait(10); print("fallos", mal, "| trabadas", trabadas(), flush=True); a.kill(); os._exit(mal > 0)
