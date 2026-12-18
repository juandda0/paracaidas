"""Mismo modelo, mismas tareas, dos formas: 'vivo' (Paracaídas) y 'clasico' (captura por acción)."""
import json, os, subprocess, sys, time
import numpy as np, cv2
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQ, ".."))
MOD = os.environ.get("MODELO", "claude-opus-5-5"); modo, tarea = sys.argv[1:3]; H = os.environ["HOME"]; SAL = H + "/r.json"; N = 12
app = {"blanco": ["blanco.py", str(N), SAL], "formulario": ["formulario.py", SAL]}[tarea]
TXT = {"blanco": "A red circle jumps to a new place every time you click it. Keep clicking it until the window closes.",
       "formulario": "Registra en la ventana abierta a este cliente: Nombre Laura Pérez, Correo laura@ejemplo.co, Ciudad Montería, Teléfono 3001234567, Plan Premium, con factura por correo. Guarda y confirma: ya te autorizo a registrarlo."}[tarea]
if os.environ.get("SIN_REFLEJOS"): TXT += " Do not use reflexes (r)."
def esc(s): s.tecla(0xFF1B, True); s.tecla(0xFF1B, False); time.sleep(.8)
def lanzar(): return subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/{app[0]}", *app[1:]], stderr=subprocess.DEVNULL)
res = {"modo": modo, "tarea": tarea, "modelo": MOD}
if modo == "vivo":
    from paracaidas.escritorio import SesionMutter; from paracaidas.ojo import Ojo; from paracaidas.piloto import Piloto
    s = SesionMutter(); ojo = Ojo(s); esc(s); acc = []
    if os.environ.get("PORTAL"):  # la misma vía que el escritorio real
        import threading; from paracaidas.escritorio import SesionPortal
        c = {}; h = threading.Thread(target=lambda: c.update(s=SesionPortal())); h.start(); time.sleep(5)
        for x, y in ((890, 323), (927, 189)): s.mover(x, y); s.boton("izq", True); s.boton("izq", False); time.sleep(.8)
        h.join(10); s = c["s"]; ojo = Ojo(s)
    p = Piloto(s, ojo, MOD, avisar=lambda t, d: acc.append((t, d)), preguntar=lambda q: "sí"); p._vigilar_usuario = False
    a = lanzar(); time.sleep(2.0); t0 = time.monotonic(); fin = p.hacer(TXT, 40); res["total"] = time.monotonic() - t0
    r = [m["reaccion"] for m in p.medidas if m["reaccion"]]; res.update(tokens={q: p.total[q] for q in ("nuevo", "cache", "salida")}, turnos=len(p.medidas), reaccion_ms=[round(q*1000) for q in r], acciones=len(acc), final=fin)
    if os.environ.get("VER"): print(*acc, sep="\n")
    cv2.imwrite(os.environ.get("FOTO", H + "/f.png"), ojo.actual.bgr); p.cerrar(); ojo.cerrar()
else:
    from paracaidas.cerebro import Cerebro
    from paracaidas.escritorio import SesionMutter
    s = SesionMutter(); esc(s); log = H + "/log"; os.environ["CLASICO_LOG"] = log
    cfg = {"mcpServers": {"pc": {"command": sys.executable, "args": [f"{AQ}/clasico_mcp.py"], "env": {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}}}}
    c = Cerebro("You control a Linux desktop with the tools. Start with a screenshot. Coordinates are screenshot pixels. Look at each result before the next action. When done reply with one short sentence.", MOD,
                extra=("--tools", "", "--mcp-config", json.dumps(cfg), "--allowedTools", "mcp__pc"))
    a = lanzar(); time.sleep(2.0); t0 = time.monotonic()
    for k, v in c.turno(TXT):
        if k == "fin": res["tokens"] = {q: v.get(q) for q in ("nuevo", "cache", "salida")}
        if k == "fin" and v["error"]: res["error"] = v["error"][:300]
    res["total"] = time.monotonic() - t0; L = [json.loads(q) for q in open(log)]
    r = [b["t"] - q["t"] for q, b in zip(L, L[1:]) if q["n"] == "captura" and b["n"] != "captura"]; res.update(turnos=len(r) + 1, reaccion_ms=[round(q*1000) for q in r]); c.cerrar()
time.sleep(.3); a.kill(); res["app"] = json.load(open(SAL)) if os.path.exists(SAL) else "NO COMPLETADA"
if isinstance(res["app"], dict) and "ms" in res["app"]: ms = res["app"].pop("ms"); res["app"]["clics"] = len(ms); res["app"]["aparece_a_clic_ms_p50"] = round(float(np.median(ms[1:])))
if res["reaccion_ms"]: res["reaccion_p50"] = round(float(np.median(res["reaccion_ms"])))
print("RES " + json.dumps(res, ensure_ascii=False))
