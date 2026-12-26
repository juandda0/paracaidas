"""Las vías que no son Claude, contra un servidor y un agente de mentira: ¿llegan las imágenes y la conversación, se corta al frenar,
se entiende cada fallo? Sin escritorio, sin red y sin gastar nada: python3 banco/vias.py. No mide si un modelo real sirve: eso es punteria.py y envios.py."""
import json, os, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQ, ".."))
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(); os.environ["CLAVE_DE_PRUEBA"] = "secreta"
from paracaidas import modelos
from paracaidas.cerebro import Cerebro
mal = [0]; vistos = []; VIEJO = [False]
def ver(que, ok, hay=""): mal[0] += not ok; print(f"{que:58s} {'BIEN' if ok else 'MAL '} {hay}", flush=True)
class S(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); vistos.append((self.path, dict(self.headers), b))
        u = b["messages"][-1]["content"][-1]["text"]
        if VIEJO[0] and "stream_options" in b or "falla" in u:
            self.send_response(400 if VIEJO[0] else 500); self.end_headers(); self.wfile.write(b'{"error":"no"}'); return
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        def manda(t=None, **k): self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": {"content": t}}] if t is not None else [], **k}).encode() + b"\n\n"); self.wfile.flush()
        try:
            for t in ("<thi", "nk>voy a\nc 9 9\n</th", "ink>\n\nc 1 2\n") if "piensa" in u else ("c 10 ", "20\nfin ", "ok\n"): manda(t)
            if "lento" in u: time.sleep(20)
            if "stream_options" in b: manda(usage={"prompt_tokens": 900, "completion_tokens": 7, "prompt_tokens_details": {"cached_tokens": 600}})
            self.wfile.write(b"data: [DONE]\n\n")
        except OSError: vistos.append("cortado")
srv = ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=srv.serve_forever, daemon=True).start(); P = srv.server_address[1]
modelos.PROPIOS.parent.mkdir(parents=True); LOG = os.environ["ACP_LOG"] = tempfile.mktemp()
modelos.PROPIOS.write_text(f'''[local]\nnombre = "De mentira"\nurl = "http://127.0.0.1:{P}/v1"\nmodelo = "m1"\nclave = "CLAVE_DE_PRUEBA"\nfotos = 1\nextra = {{ reasoning_effort = "low" }}
[muerto]\nurl = "http://127.0.0.1:1/v1"\nmodelo = "m"\n[agente]\nnombre = "Agente"\ncomando = ["{sys.executable}", "{AQ}/agente_falso.py"]\nmodelo = "x"\n[roto]\nurl = "http://x"\n''')
def turno(c, t, n=1, tras=None):
    out, fin, t0 = "", None, time.monotonic()
    if tras: threading.Timer(tras, c.interrumpir).start()
    for k, v in c.turno(t, [b"JPG"] * n):
        if k == "texto": out += v
        else: fin = v
    return out, fin, time.monotonic() - t0
JPG = "data:image/jpeg;base64,SlBH"
# -- protocolo de OpenAI
ver("menú: los propios, con su nombre", modelos.menu().get("local") == "De mentira" and "agente" in modelos.menu() and "roto" not in modelos.menu(), list(modelos.menu().values())[-3:])
c = Cerebro("SIS", "local"); o, f, _ = turno(c, "hola", 2); ruta, cab, b = vistos[-1]
ver("api: texto en trozos, entero", o == "c 10 20\nfin ok\n" and not f["error"], repr(o))
ver("api: ruta, modelo, clave por variable, extra", ruta == "/v1/chat/completions" and b["model"] == "m1" and cab.get("Authorization") == "Bearer secreta" and b["reasoning_effort"] == "low" and b["stream"])
ver("api: sistema e imágenes antes del texto", b["messages"][0] == {"role": "system", "content": "SIS"} and [p["type"] for p in b["messages"][1]["content"]] == ["image_url", "image_url", "text"] and b["messages"][1]["content"][0]["image_url"]["url"] == JPG)
ver("api: tokens que informa el servidor", (f["nuevo"], f["cache"], f["salida"]) == (300, 600, 7), f)
o, f, _ = turno(c, "piensa"); b = vistos[-1][2]
ver("api: lo que piensa en <think> no llega a las manos", o == "c 1 2\n", repr(o))
ver("api: la conversación va entera y en orden", [m["role"] for m in b["messages"]] == ["system", "user", "assistant", "user"] and b["messages"][2]["content"] == "c 10 20\nfin ok\n")
ver("api: fotos = 1 quita las imágenes viejas", [p["type"] for p in b["messages"][1]["content"]] == ["text", "text"] and b["messages"][3]["content"][0]["type"] == "image_url")
o, f, dt = turno(c, "lento", tras=.4); time.sleep(.3)
ver("api: frenar corta en menos de 0,2 s, sin error", dt < .6 and not f["error"] and o == "c 10 20\nfin ok\n", f"{dt:.2f} s")
o, f, _ = turno(c, "hola"); ver("api: tras el freno sigue, con lo dicho guardado", o and vistos[-1][2]["messages"][-2] == {"role": "assistant", "content": "c 10 20\nfin ok\n"})
n = len(c.msgs); o, f, _ = turno(c, "falla"); ver("api: un 500 se explica y no ensucia la conversación", "500" in (f["error"] or "") and len(c.msgs) == n, f["error"])
VIEJO[0] = True; c = Cerebro("SIS", "local"); o, f, _ = turno(c, "hola"); VIEJO[0] = False
ver("api: servidor sin stream_options: reintenta y estima", o == "c 10 20\nfin ok\n" and f["nuevo"] > 1000 and not f["cache"], f)
o, f, _ = turno(Cerebro("SIS", "muerto"), "hola"); ver("api: servidor apagado se explica", "No pude hablar con" in (f["error"] or ""), f["error"])
ver("una puerta conocida sin archivo", modelos.ficha("ollama:qwen2.5vl:7b")["url"] == "http://localhost:11434/v1" and modelos.falta("openrouter:x") and not modelos.falta("ollama:x"), modelos.falta("openrouter:x"))
try: modelos.ficha("roto"); ver("bloque incompleto se explica", False)
except ValueError as e: ver("bloque incompleto se explica", "le falta" in str(e), e)
# -- ACP
def log(): return [json.loads(l) for l in open(LOG)]
c = Cerebro("SIS", "agente"); o, f, _ = turno(c, "hola", 2); L = log()
ver("acp: texto en trozos; lo que piensa no se ve", o == "c 10 20\nfin ok\n" and not f["error"], repr(o))
ver("acp: no ofrece archivos ni terminal", L[0]["init"]["clientCapabilities"] == {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False} and L[0]["init"]["protocolVersion"] == 1)
ver("acp: carpeta vacía, sin MCP, y el modelo pedido", L[1]["new"]["mcpServers"] == [] and os.path.isdir(L[1]["new"]["cwd"]) and not os.listdir(L[1]["new"]["cwd"]) and L[2]["config"] == {"sessionId": "s1", "configId": "modelo", "value": "x"})
ver("acp: imágenes y, la primera vez, las instrucciones", L[3] == {"prompt": ["image", "image", "text"], "sistema": True, "mime": ["image/jpeg"] * 2}, L[3])
ver("acp: contexto que informa el agente", f["nuevo"] == 4321, f)
o, f, _ = turno(c, "permiso"); ver("acp: niega el permiso que pida", o == "di permiso=no\n" and log()[-1]["sistema"] is False, repr(o))
o, f, dt = turno(c, "lento", tras=.4); ver("acp: frenar corta, sin error", dt < .7 and not f["error"] and o == "c 1 1\n", f"{dt:.2f} s")
o, f, _ = turno(c, "hola"); ver("acp: tras el freno sigue", o == "c 10 20\nfin ok\n"); d = c.dir; c.cerrar(); ver("acp: al cerrar no deja proceso ni carpeta", c.p.poll() is not None and not os.path.exists(d))
os.environ["SIN_IMG"] = "1"; o, f, _ = turno(Cerebro("SIS", "agente"), "hola"); del os.environ["SIN_IMG"]; ver("acp: agente sin imágenes se explica", "no acepta imágenes" in (f["error"] or ""), f["error"])
os.environ["SIN_SESION"] = "1"; o, f, _ = turno(Cerebro("SIS", "agente"), "hola"); del os.environ["SIN_SESION"]; ver("acp: sin sesión iniciada se explica", "Inicia sesión" in (f["error"] or ""), f["error"])
ver("acp: CLI que no está instalado", "No encuentro `gemini`" in (modelos.falta("gemini-cli") or ""), modelos.falta("gemini-cli"))
ver("claude sigue igual", modelos.ficha("opus") == {"via": "claude", "nombre": "Opus 5.5", "modelo": "claude-opus-5-5"} and modelos.resolver("haiku") == "claude-haiku-5-5")
print("fallos", mal[0], flush=True); os._exit(mal[0] > 0)
