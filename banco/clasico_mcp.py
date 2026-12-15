"""Rival: computer use clásico. Herramientas MCP que devuelven una captura tras cada acción.
Es una versión generosa: sin pausas fijas (la implementación de referencia espera 2 s)."""
import base64, json, os, sys, time
import cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from paracaidas.escritorio import SesionMutter
from paracaidas.manos import Manos
from paracaidas.ojo import Ojo
s = SesionMutter(); ojo = Ojo(s); m = Manos(s, ojo); log = open(os.environ["CLASICO_LOG"], "a", buffering=1)
XY = {"x": {"type": "number"}, "y": {"type": "number"}}
def T(n, d, p): return {"name": n, "description": d, "inputSchema": {"type": "object", "properties": p, "required": list(p)}}
TOOLS = [T("screenshot", "Take a screenshot of the desktop", {}), T("left_click", "Click at x,y. Returns a new screenshot", XY),
         T("type_text", "Type text into the focused field. Returns a new screenshot", {"text": {"type": "string"}}),
         T("key", "Press a key or combo, e.g. Tab, ctrl+a. Returns a new screenshot", {"combo": {"type": "string"}})]
def foto():
    b = cv2.imencode(".jpg", ojo.actual.bgr, [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tobytes()
    return [{"type": "image", "data": base64.b64encode(b).decode(), "mimeType": "image/jpeg"}]
def usar(n, a):
    log.write(json.dumps({"t": time.monotonic(), "n": n, "a": a}) + "\n")
    if n == "left_click": m.clic(a["x"], a["y"])
    elif n == "type_text": m.escribir(a["text"])
    elif n == "key": m.combo(a["combo"])
    if n != "screenshot": ojo.asentar(m.t_accion)
    log.write(json.dumps({"t": time.monotonic(), "n": "captura"}) + "\n"); return foto()
for l in sys.stdin:
    d = json.loads(l); i = d.get("id"); me = d.get("method")
    if i is None: continue
    if me == "initialize": r = {"protocolVersion": d["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "pc", "version": "1"}}
    elif me == "tools/list": r = {"tools": TOOLS}
    elif me == "tools/call":
        try: r = {"content": usar(d["params"]["name"], d["params"].get("arguments") or {})}
        except Exception as e: r = {"content": [{"type": "text", "text": f"error: {e}"}], "isError": True}
    else: r = {}
    print(json.dumps({"jsonrpc": "2.0", "id": i, "result": r}), flush=True)
