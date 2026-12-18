"""Enseñar: dibuja un paso, te cede el turno y espera. Mover tu mouse ahí NO es frenarlo. REAL=1 usa Claude."""
from comun import *
from paracaidas.piloto import Piloto
import contextlib, io, json
import paracaidas.piloto as PI
m = persona(); s = portal(m); o = Ojo(s); ev = []; mal = 0
class Falso:
    guion = []
    def turno(self, msg, _):
        self.oido = msg; time.sleep(.7)
        for l in (self.guion.pop(0) if self.guion else ["fin listo"]): yield "texto", l + "\n"
        yield "fin", {"error": None, "total": .7, "primer_token": .7, "salida": 1, "cache": 1, "nuevo": 1}
    def interrumpir(self): pass
    def cerrar(self): pass
P = Piloto(s, o, os.environ.get("MODELO", "claude-opus-5-5"), avisar=lambda t, d: ev.append((time.monotonic(), t, d)), preguntar=lambda q: None)
def hay(t, n=1): return sum(e[1] == t for e in ev) >= n
def esperar(f, seg=8):
    t = time.monotonic()
    while not f() and time.monotonic() - t < seg: time.sleep(.02)
    return f()
def ver(n, ok, d=""): global mal; mal += not ok; print("BIEN" if ok else "MAL ", n, d, flush=True)
def pasear(seg, y=400):
    t = time.monotonic(); i = 0
    while time.monotonic() - t < seg: i += 1; m.mover(300 + i * 3 % 500, y); time.sleep(.008)
def clic(x, y): m.mover(x, y); time.sleep(.15); m.boton("izq", True); time.sleep(.06); m.boton("izq", False)
def hacer(orden, *guion):
    ev.clear(); r = {}; Falso.guion = [list(g) for g in guion]
    def f():
        with contextlib.redirect_stdout(io.StringIO()): r["fin"] = P.hacer(orden)
    h = threading.Thread(target=f); h.start(); return h, r
if not os.environ.get("REAL"):
    P.cerebro.cerrar(); P.cerebro = Falso(); p = hoja(); N = int(sys.argv[1]) if len(sys.argv) > 1 else 10; PASO = ["step 1 500 650 780 780 Pulsa zona", "tu Pulsa zona"]; frenos = avances = antes = 0
    for _ in range(N):  # mueves el mouse mientras dibuja, mientras esperas y mientras piensa el paso siguiente
        h, r = hacer("x", PASO, ["clear", "step 2 10 100 300 200 Escribe", "tu Escribe"], ["clear", "fin listo"]); esperar(lambda: hay("turno")); pasear(1.2); time.sleep(1); antes += hay("fin_turno")
        clic(640, 730); esperar(lambda: hay("fin_turno")); pasear(1.5, 300); esperar(lambda: hay("turno", 2)); clic(640, 200); [(m.tecla(ord(c), True), m.tecla(ord(c), False), time.sleep(.05)) for c in "hola"]; h.join(15)
        frenos += hay("freno"); avances += r.get("fin") == "listo" and hay("turno", 2) and not h.is_alive()
    ver("sigue los dos pasos", avances == N, f"{avances}/{N}"); ver("frenos por mover el mouse en tu turno", frenos == 0, f"{frenos}/{N}"); print(f"     avanzó solo por pasear el mouse: {antes}/{N} (cada uno gasta una consulta)")
    h, r = hacer("x", PASO); esperar(lambda: hay("turno")); P.frenar("lo pediste"); h.join(3); ver("«para» en tu turno lo detiene", not h.is_alive() and hay("freno"))
    h, r = hacer("x", PASO, ["fin vale"]); esperar(lambda: hay("turno")); P.decir("ya lo hice"); h.join(6); ver("hablarle en tu turno sigue la tarea", r.get("fin") == "vale", repr(P.cerebro.oido[:60]))
    PI.TURNO = 2; h, r = hacer("x", PASO); h.join(8); ver("si no haces nada, termina solo", "continúa" in (r.get("fin") or "")); PI.TURNO = 180
    f = 0
    for _ in range(N):  # dibuja, te cede el turno y luego actúa él: ahí el freno vuelve a servir
        h, r = hacer("x", PASO, ["c 640 200", "t " + "hola " * 40, "w", "t " + "hola " * 40], ["fin ok"]); esperar(lambda: hay("turno")); clic(640, 730); esperar(lambda: hay("accion", 2)); time.sleep(.3); pasear(.5); h.join(10); f += hay("freno")
    ver("cuando vuelve a actuar, mover el mouse lo frena", f == N, f"{f}/{N}")
    h, r = hacer("x", ["box 1 2 3", "nota rara", "fin no"], ["fin b"]); h.join(8); print("     línea mala:", r, flush=True)
else:
    S = os.environ["HOME"] + "/f.json"
    for orden, meta in (("Enséñame paso a paso a pedir la factura por correo y guardar el cliente. Quiero hacerlo yo.", True), ("¿Dónde está el campo Ciudad?", False)):
        a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/formulario.py", S], stderr=subprocess.DEVNULL); time.sleep(2); P.historial = []; h, r = hacer(orden); n = 0
        while h.is_alive() and n < 10:
            esperar(lambda: hay("turno", n + 1) or not h.is_alive(), 40)
            if not h.is_alive(): break
            n += 1; b = [d[0].split() for _, t, d in ev if t == "dibujo" and d[0].startswith(("step", "box"))][-1]; i = 2 if b[0] == "step" else 1; x1, y1, x2, y2 = map(float, b[i:i + 4]); time.sleep(.5); clic((x1 + x2) / 2, (y1 + y2) / 2)
        h.join(30); D = [d[0] for _, t, d in ev if t == "dibujo"]; acc = [d for _, t, d in ev if t == "accion" and d != "w"]
        ver(orden[:40], not acc and not hay("freno") and not any("~" in d or d.startswith("ghost") for d in D) and (not meta or os.path.exists(S) and json.load(open(S))["Factura"]), f"{n} turnos, sus acciones: {acc}, final: {r.get('fin')}"); print(*["     " + (d if t == "turno" else d[0]) for _, t, d in ev if t in ("turno", "dibujo")], sep="\n", flush=True); a.kill(); time.sleep(.5)
print("fallos", mal, "| trabadas", trabadas(), flush=True); os._exit(mal > 0)
