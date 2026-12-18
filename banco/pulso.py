"""¿Le llegan los clics y las teclas a un juego que no atiende eventos, sino que mira cada cuadro qué está hundido?
Sin Claude. CERO=1 usa pulsos de 0 ms, como antes: debe FALLAR."""
import json
from comun import *
from paracaidas.manos import Manos
m = persona(); s = portal(m); o = Ojo(s); H = Manos(s, o); S = os.environ["HOME"] + "/j.json"; N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
if os.environ.get("CERO"): H.PULSO = H.APUNTA = 0
def est(): return json.load(open(S))
ok = 0
for i in range(N):
    a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/juegos.py", "helado", S], stderr=subprocess.DEVNULL); time.sleep(1.5); H.clic(100, 200); time.sleep(.3 + i % 7 * .011)
    H.clic(640, 495); time.sleep(.4); ok += est()["estado"] != "menu"; a.kill(); a.wait(); time.sleep(.2)
print(f"clic en el menú del juego: {ok}/{N}", flush=True)
a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/juegos.py", "frutas", S], stderr=subprocess.DEVNULL); time.sleep(1.5); t = []
for _ in range(N):
    t0 = time.monotonic(); H.clic(640, 300); t.append(time.monotonic() - t0)
print(f"un clic dura {sorted(t)[N // 2] * 1000:.0f} ms | trabadas {trabadas()}", flush=True); a.kill(); os._exit(ok != N)
