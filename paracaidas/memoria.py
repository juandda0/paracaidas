"""Programas de juegos que ya funcionaron, para no reescribirlos en cada partida.

De cada uno se guarda el código, lo que Claude ya leyó (números, cartas) y una foto del recuadro.
El programa usa coordenadas fijas, así que solo sirve si el juego se ve igual y del mismo tamaño:
la foto dice si es así, y en qué punto de la pantalla quedó esta vez.
"""
import base64
import json
import os
import time
from pathlib import Path

import cv2
import numpy as np
from gi.repository import GLib

DIR = Path(GLib.get_user_state_dir()) / "paracaidas" / "juegos"
MAXIMO, VISTAS = 30, 400  # programas que se conservan (se va el que lleva más sin usarse); lecturas de cada uno
B = 16  # px de cada bloque al comparar
PARECIDO = 0.8  # parte de lo fijo (marco, título, botones) que debe verse igual


def _png(img):
    return base64.b64encode(cv2.imencode(".png", img)[1]).decode()


def _img(txt, modo=1):
    return cv2.imdecode(np.frombuffer(base64.b64decode(txt), np.uint8), modo)


def distintos(a, b):
    """Rejilla de bloques: True donde las dos imágenes, del mismo tamaño, no se ven igual."""
    d = cv2.absdiff(a, b).max(axis=2)
    return cv2.resize(d, (max(1, d.shape[1] // B), max(1, d.shape[0] // B)), interpolation=cv2.INTER_AREA) > 5


def _buscar(foto, fijo, donde, k):
    """(x, y) del mejor calce de lo fijo, con las dos imágenes a 1/k de su tamaño."""
    if k > 1:
        foto, donde = (cv2.resize(q, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA) for q in (foto, donde))
    if foto.shape[0] > donde.shape[0] or foto.shape[1] > donde.shape[1]:
        return None
    m = cv2.resize(fijo.astype(np.uint8), (foto.shape[1], foto.shape[0]), interpolation=cv2.INTER_NEAREST)
    r = cv2.matchTemplate(donde, foto, cv2.TM_SQDIFF, mask=m)
    return cv2.minMaxLoc(np.nan_to_num(r, nan=np.inf))[2]


def ubicar(foto, movil, pantalla, antes):
    """(x, y) donde está hoy el juego de la foto, o None. `movil`: bloques que cambian al jugar, no cuentan.
    `antes`: dónde estaba la última vez; casi siempre sigue ahí."""
    h, w = foto.shape[:2]
    H, W = pantalla.shape[:2]
    if h > H or w > W:
        return None
    gris = cv2.cvtColor(foto, cv2.COLOR_BGR2GRAY).astype(np.float32)
    tam = (movil.shape[1], movil.shape[0])
    var = cv2.resize(gris * gris, tam, interpolation=cv2.INTER_AREA) - cv2.resize(gris, tam, interpolation=cv2.INTER_AREA) ** 2
    fijo = ~movil & (var > 16)  # un fondo liso se parece a cualquier cosa: no prueba nada
    if fijo.sum() < 8:
        return None

    def igual(x, y):
        return float((~distintos(foto, pantalla[y:y + h, x:x + w]))[fijo].mean())

    x, y = antes
    if 0 <= x <= W - w and 0 <= y <= H - h and igual(x, y) >= PARECIDO:
        return x, y
    # Movido: primero a un octavo de tamaño, mirando solo lo fijo; después se afina al píxel cerca de ahí.
    todo = cv2.cvtColor(pantalla, cv2.COLOR_BGR2GRAY)
    cerca = _buscar(gris.astype(np.uint8), fijo, todo, 8)
    if cerca is None:
        return None
    a, b = (max(0, v * 8 - 10) for v in cerca)
    fino = _buscar(gris.astype(np.uint8), fijo, todo[b:b + h + 20, a:a + w + 20], 1)
    if fino is None:
        return None
    x, y = a + fino[0], b + fino[1]
    v = igual(x, y)
    return (x, y) if v >= PARECIDO else None


class Guardado:
    def __init__(self, ruta, d):
        self.ruta, self.d = ruta, d
        self.titulo, self.codigo = d["titulo"], d["codigo"]
        self.vistas = [tuple(v) for v in d["vistas"]]
        self.foto, self.movil = _img(d["foto"]), _img(d["movil"], 0) > 0

    def ubicar(self, pantalla):
        """El recuadro (x1, y1, x2, y2) del juego en esta pantalla, o None si no se ve igual."""
        if p := ubicar(self.foto, self.movil, pantalla, self.d["sitio"]):
            return (*p, p[0] + self.foto.shape[1], p[1] + self.foto.shape[0])

    def fallo(self):
        """Dos partidas seguidas sin servir y deja de ofrecerse."""
        self.d["fallas"] = self.d.get("fallas", 0) + 1
        _escribir(self.ruta, self.d)


def _escribir(ruta, d):
    tmp = ruta.with_suffix(".tmp")
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(d, f)
    os.replace(tmp, ruta)


def todos():
    """Los guardados que aún sirven, del usado hace menos al usado hace más."""
    res = []
    for r in sorted(DIR.glob("*.json"), key=lambda r: -r.stat().st_mtime):
        try:
            d = json.loads(r.read_text())
            if d.get("fallas", 0) < 2:
                res.append(Guardado(r, d))
        except (OSError, ValueError, KeyError, TypeError, cv2.error):
            pass  # dañado: es como no tenerlo
    return res


def borrar():
    for r in DIR.glob("*.json"):
        r.unlink(missing_ok=True)


def guardar(titulo, codigo, vistas, foto, movil, sitio, sobre=None):
    """Guarda un programa que funcionó. `sobre`: el guardado del que salió, para reemplazarlo."""
    DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    ruta = sobre.ruta if sobre else DIR / f"{time.time_ns()}.json"
    _escribir(ruta, {"titulo": titulo, "codigo": codigo, "vistas": list(vistas)[-VISTAS:], "foto": _png(foto),
                     "movil": _png(movil.astype(np.uint8) * 255), "sitio": list(sitio), "fallas": 0})
    for r in sorted(DIR.glob("*.json"), key=lambda r: -r.stat().st_mtime)[MAXIMO:]:
        r.unlink(missing_ok=True)
