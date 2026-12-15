"""Diez órdenes seguidas: ¿crece el gasto por paso?"""
from comun import *
from paracaidas.piloto import Piloto
m = persona(); s = portal(m); o = Ojo(s); a = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", f"{AQ}/formulario.py", os.environ["HOME"] + "/r.json"], stderr=subprocess.DEVNULL); time.sleep(2)
P = Piloto(s, o); P._vigilar_usuario = False; L = []
import contextlib, io
for i, q in enumerate(["Escribe Ana en Nombre", "Escribe Cali en Ciudad", "Pon plan Estándar", "Marca la factura por correo", "Cambia Ciudad a Bogotá", "Borra el Nombre y pon Luis", "Escribe 300111 en Teléfono", "Pon plan Premium", "Desmarca la factura", "¿Qué ciudades te pedí escribir, en orden?", "Cambia Nombre a Sara", "Escribe sara@x.co en Correo"] * 2):
    with contextlib.redirect_stdout(io.StringIO()): r = P.hacer(q + ", sin guardar.")
    t = P.total; L.append((t["pasos"], t["nuevo"], t["cache"]))
    if i in (9, 21): print("  memoria tras renovar:", r, flush=True)
d = [(b[0]-a[0], b[1]-a[1], b[2]-a[2]) for a, b in zip([(0,0,0)] + L, L)]; print("caché por paso, orden a orden:", [round(c / max(p, 1) / 1000, 1) for p, n, c in d], "mil"); print("total", L[-1], "| trabadas", trabadas(), flush=True); a.kill(); os._exit(0)
