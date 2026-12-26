"""Una orden entera, por el permiso oficial, con un modelo que no es Claude: un servidor de mentira con el protocolo de OpenAI.
¿Le llega la pantalla, se ejecutan sus líneas y se renueva la sesión? No gasta nada. banco/correr.sh ajeno.py"""
import base64, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from comun import *
import cv2, numpy as np
from paracaidas import modelos
from paracaidas.piloto import Piloto
import paracaidas.piloto as P
vistos = []; GUION = ["c 640 200\nt hola desde otro modelo\nti Prueba\n", "fin listo\n"]
class S(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); vistos.append(b); n = sum(m["role"] == "assistant" for m in b["messages"])
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        for t in GUION[min(n, 1)].splitlines(True): self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": {"content": t}}]}).encode() + b"\n\n"); self.wfile.flush()
        self.wfile.write(b"data: " + json.dumps({"choices": [], "usage": {"prompt_tokens": 5000 * (n + 1), "completion_tokens": 9}}).encode() + b"\n\ndata: [DONE]\n\n")
srv = ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=srv.serve_forever, daemon=True).start()
modelos.PROPIOS.parent.mkdir(parents=True, exist_ok=True); modelos.PROPIOS.write_text(f'[mentira]\nurl = "http://127.0.0.1:{srv.server_address[1]}/v1"\nmodelo = "m"\n')
m = persona(); s = portal(m); o = Ojo(s); h = hoja(); mal = 0
def ver(que, ok, hay=""):
    global mal; mal += not ok; print(f"{que:52s} {'BIEN' if ok else 'MAL '} {hay}", flush=True)
p = Piloto(s, o, "mentira"); p._vigilar_usuario = False; r = p.hacer("Escribe un saludo"); time.sleep(.4)
ver("ejecutó lo que dijo el modelo y terminó", r == "listo" and leer()[1] == "hola desde otro modelo", (r, leer()[1]))
u = vistos[0]["messages"][1]["content"]; f = cv2.imdecode(np.frombuffer(base64.b64decode(u[0]["image_url"]["url"].split(",")[1]), np.uint8), 1)
ver("recibió la pantalla y las reglas de seguridad", f.shape[:2] == (800, 1280) and "ALWAYS `ask`" in vistos[0]["messages"][0]["content"], f.shape)
ver("el segundo turno lleva la conversación", [x["role"] for x in vistos[1]["messages"]] == ["system", "user", "assistant", "user"])
P.LIMITE_CONTEXTO = 1; v = p.cerebro; p.hacer("Otra"); ver("renueva la sesión según los tokens del servidor", v is not p.cerebro and len(vistos[-2]["messages"]) == 2, len(vistos[-2]["messages"]))
ver("el consumo se anota con su nombre", open(P.REGISTRO).read().splitlines()[-1].split(",")[1] == "mentira")
p.cerrar(); print("fallos", mal, "| trabadas", trabadas(), flush=True); h.kill(); os._exit(mal > 0)
