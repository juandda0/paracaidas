"""¿Entran los arrastres? Solitario sin Claude: roba hasta que la carta sirva en una columna y la arrastra desde varios puntos."""
import json, random
from comun import *
from paracaidas.manos import Manos
m = persona(); s = portal(m); o = Ojo(s); H = Manos(s, o); S = os.environ["HOME"] + "/j.json"; ok = tot = 0; random.seed(3); est = lambda: json.load(open(S)); rojo = lambda p: p in (1, 2)
PAUSA = float(os.environ.get("PAUSA", .3))
for sem in range(2, 2 + int(sys.argv[1])):
    a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/juegos.py", "solitario", S, str(sem)], stderr=subprocess.DEVNULL); time.sleep(2)
    X = [(1280 - 764) / 2 + i * 112 for i in range(7)]; Y0 = 71  # borde de arriba de la zona de dibujo
    for _ in range(45):
        e = est(); c = e["des"][0] if e["des"] else None
        j = next((j for j, q in enumerate(e["cols"]) if c and q and q[0][0] == c[0] + 1 and rojo(q[0][1]) != rojo(c[1])), None)
        if j is None: H.clic(X[0] + 40, Y0 + 100); time.sleep(PAUSA); continue
        dx, dy = random.choice([(26, 18), (46, 70), (20, 10)]); n = 0
        while est()["largos"] == e["largos"] and n < 4: n += 1; H.arrastrar([(X[1] + dx, Y0 + 40 + dy), (X[j] + 46, Y0 + 210 + 14 * (e["largos"][j] - 1) + 40)]); time.sleep(PAUSA)
        tot += 1; ok += n == 1 and est()["largos"] != e["largos"]
        if n > 1: print("reparto", sem, "carta", c, "sobre", e["cols"][j], "intentos", n, "largos", e["largos"], "cartas", est()["cartas"], "agarre", (dx, dy), flush=True)
    a.kill(); a.wait(); time.sleep(.2)
print(f"a la primera: {ok}/{tot} | trabadas {trabadas()}", flush=True); os._exit(0)
