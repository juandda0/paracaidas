"""Juega una partida de verdad por el permiso oficial. El marcador lo lleva el juego. Usa Claude.
jugar.py 2048|solitario|frutas|helado [segundos] [orden]"""
import json
from comun import *
import cv2
import paracaidas.piloto as P
CUAL = sys.argv[1]; SEG = float(sys.argv[2]) if len(sys.argv) > 2 else 120; S = os.environ["HOME"] + "/j.json"; F = os.environ.get("FOTOS")
ORDEN = sys.argv[3] if len(sys.argv) > 3 else {"2048": "Juega 2048 tú solo, hasta que pierdas o ganes", "solitario": "Juega este solitario hasta ganarlo", "frutas": "Juega tú solo a esto: atrapa las frutas verdes y evita las bombas negras", "helado": "Pásate el nivel del juego del helado"}[CUAL]
m = persona(); s = portal(m); ojo = Ojo(s); ev = []; t0 = [0]
def avisar(t, d):
    ev.append((time.monotonic() - t0[0], t, d))
    if os.environ.get("VER") and t != "fase": print(f"   {ev[-1][0]:6.1f} {t} {str(d)[:150]}", flush=True)
p = P.Piloto(s, ojo, os.environ.get("MODELO", "claude-opus-5-5"), avisar=avisar, preguntar=lambda q: (ev.append((0, "PREGUNTÓ", q)), "Sí")[1]); p._vigilar_usuario = bool(os.environ.get("VIGILAR"))
a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/juegos.py", CUAL, S, os.environ.get("SEMILLA", "5")], stderr=subprocess.DEVNULL); time.sleep(2)
def cortar():
    time.sleep(SEG)
    if p.activo: p.frenar("fin de la prueba")
def mirar():
    for i in range(9999):
        time.sleep(10)
        if F: cv2.imwrite(f"{F}/{CUAL}_{i:02d}.png", ojo.actual.bgr)
        if os.environ.get("VER"): print("   >>>", open(S).read(), flush=True)
def hablar():  # HABLA="segundos:texto" le dice algo a mitad de partida
    t, _, x = os.environ["HABLA"].partition(":"); time.sleep(float(t)); p.decir(x); print(f"   DIJO «{x}»", flush=True)
if os.environ.get("HABLA"): threading.Thread(target=hablar, daemon=True).start()
t0[0] = time.monotonic(); threading.Thread(target=cortar, daemon=True).start(); threading.Thread(target=mirar, daemon=True).start()
try: r = p.hacer(ORDEN)
except Exception as e: r = f"ERROR {type(e).__name__}: {e}"
dt = time.monotonic() - t0[0]; time.sleep(.3); d = json.load(open(S))
if F: cv2.imwrite(f"{F}/{CUAL}_final.png", ojo.actual.bgr)
from paracaidas.juego import DIARIO
if F and DIARIO.exists(): open(f"{F}/{CUAL}.diario", "w").write(DIARIO.read_text())
print("RES", json.dumps({"juego": CUAL, "modelo": p.modelo, "seg": round(dt, 1), "marcador": d, "tokens": p.total, "final": r, "preguntas": [e[2] for e in ev if e[1] == "PREGUNTÓ"], "trabadas": trabadas()}, ensure_ascii=False), flush=True); a.kill(); os._exit(0)
