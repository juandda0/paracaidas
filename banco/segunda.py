"""La misma tarea dos veces: ¿la segunda es más rápida por lo aprendido? Con control: otra vez sin memoria. Usa Claude. segunda.py [repeticiones]"""
import json
from comun import *
import paracaidas.piloto as P
from paracaidas.recetas import ARCHIVO
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3; m = persona(); s = portal(m); ojo = Ojo(s); P.LIMITE_CONTEXTO = 0  # sesión limpia en cada orden: solo cuenta lo aprendido
p = P.Piloto(s, ojo, os.environ.get("MODELO", "claude-opus-5-5"), preguntar=lambda q: "Sí"); p._vigilar_usuario = False
def cerrar():  # solo procesos del escritorio aislado: se reconocen por su XDG_RUNTIME_DIR
    yo = os.environ["XDG_RUNTIME_DIR"]
    for q in os.listdir("/proc"):
        try:
            if q.isdigit() and f"XDG_RUNTIME_DIR={yo}".encode() in open(f"/proc/{q}/environ", "rb").read().split(b"\0") and re.search(rb"gnome-(control-center|text-editor|calculator)", open(f"/proc/{q}/cmdline", "rb").read()) and b"search-provider" not in open(f"/proc/{q}/cmdline", "rb").read(): os.kill(int(q), 9)
        except OSError: pass
    import shutil; shutil.rmtree(os.environ["XDG_DATA_HOME"] + "/org.gnome.TextEditor", ignore_errors=True); time.sleep(1.2)
def una(orden):
    s.combinar([0xFF1B]); cerrar()
    p.historial = []; a = p.total["pasos"]; t = time.monotonic(); r = p.hacer(orden, 20); dt = time.monotonic() - t
    ruta = " | ".join(p.hechas); return dt, p.total["pasos"] - a, r, ruta
import contextlib, io
for primera, otra in (("Abre los ajustes y entra en la sección Mouse y touchpad", "¿Puedes abrir por favor Mouse y touchpad en los ajustes?"), ("Abre el editor de texto y escribe hola mundo", "Por favor, abre el editor de texto y escribe buenas noches"),
                      ("Abre los ajustes y muéstrame la versión del sistema", "muéstrame la versión del sistema en los ajustes")):
    R = {"primera": [], "repetida": [], "sin memoria": []}
    for _ in range(N):
        p.recetas.borrar()
        for k, o in (("sin memoria", otra), ("primera", primera), ("repetida", otra)):
            if k == "primera": p.recetas.borrar()
            with contextlib.redirect_stdout(io.StringIO()): r = una(o)
            R[k].append(r)
            if k == "primera": print("   aprendió:", " | ".join(p.recetas.items[0]["pasos"]) if p.recetas.items else f"nada {r}", flush=True)
    print(primera, flush=True)
    for k, v in R.items(): print(f"   {k:12s} {sorted(x[0] for x in v)[N // 2]:5.1f} s (todas {[round(x[0], 1) for x in v]}), consultas {[x[1] for x in v]} | {v[-1][2]} | {v[-1][3][:140]}", flush=True)
print("trabadas", trabadas(), flush=True); os._exit(0)
