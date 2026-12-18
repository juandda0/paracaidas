"""Corre DENTRO de la jaula (bwrap: sin red, sin tus archivos) el jugador que escribió Claude.

Habla con juego.py por stdin/stdout: entra un fotograma del juego, salen acciones. No puede
tocar el escritorio: cada acción la revisa y la ejecuta juego.py. No importa nada del proyecto.
"""
import base64
import json
import os
import resource
import sys
import traceback

import cv2
import numpy as np

resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
cv2.setNumThreads(1)
ENTRA, SALE = sys.stdin.buffer, os.fdopen(os.dup(1), "w", buffering=1)
os.dup2(2, 1)  # lo que el jugador imprima no puede hacerse pasar por una respuesta
diario, vistas = [], []  # vistas: (imagen, miniatura, qué es), lo que Claude ya leyó
ilegibles = {}
exactas = {}  # los mismos píxeles ya reconocidos: casi siempre basta con esto


class Fin(Exception):
    pass


class Ayuda(Exception):
    pass


def mandar(**d):
    SALE.write(json.dumps(d) + "\n")


def recibir():
    l = ENTRA.readline()
    if not l:
        os._exit(0)
    d = json.loads(l)
    if d.get("ancho"):
        n = d["ancho"] * d["alto"] * 3
        d["img"] = np.frombuffer(ENTRA.read(n), np.uint8).reshape(d["alto"], d["ancho"], 3)
    return d


def log(*a):
    diario.append(" ".join(map(str, a))[:200])
    del diario[:-30]


def fin(txt=""):
    raise Fin(str(txt))


def ayuda(txt=""):
    raise Ayuda(str(txt))


def distancia(a, b):
    """0 = iguales. Es la mayor diferencia local, no el promedio: un 6 y un 8 se parecen en casi
    todo. Se prueba corriendo 2 px a cada lado, porque el juego no siempre dibuja en el mismo punto."""
    if max(abs(a.shape[0] - b.shape[0]), abs(a.shape[1] - b.shape[1])) > 3:
        return 255.0
    if a.shape != b.shape:
        b = cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA)
    h, w = a.shape[:2]
    if h < 8 or w < 8:
        return float(cv2.absdiff(a, b).max())
    m, mejor = a[2:-2, 2:-2], 255.0
    for dy in range(5):
        for dx in range(5):
            d = cv2.absdiff(m, b[dy:dy + h - 4, dx:dx + w - 4]).max(axis=2)
            mejor = min(mejor, float(cv2.blur(d, (5, 5)).max()))
    return mejor


def miniatura(r):
    return cv2.resize(r, (12, 12), interpolation=cv2.INTER_AREA).astype(np.float32)


def recordar(r, txt):
    vistas.append((r, miniatura(r), txt))


def conocida(r):
    """El texto de un recorte ya visto, o None. Lo caro (distancia) solo se prueba con los más parecidos."""
    clave = (r.shape, r.tobytes())
    if clave in exactas:
        return exactas[clave]
    m = miniatura(r)
    cerca = sorted((float(np.abs(m - n).mean()), i) for i, (v, n, _) in enumerate(vistas)
                   if abs(v.shape[0] - r.shape[0]) <= 3 and abs(v.shape[1] - r.shape[1]) <= 3)[:4]
    d, i = min(((distancia(vistas[i][0], r), i) for _, i in cerca), default=(255.0, -1))
    if d >= 40:
        return None
    if len(exactas) > 4000:
        exactas.clear()
    exactas[clave] = vistas[i][2]
    return vistas[i][2]


def leer_varios(img, cajas, hint=""):
    """Qué dice o qué es cada recuadro. Lo que ya se vio se reconoce aquí; lo nuevo lo lee Claude una vez."""
    res, dudas = [None] * len(cajas), []
    for i, (x1, y1, x2, y2) in enumerate(cajas):
        r = img[max(0, int(y1)):int(y2), max(0, int(x1)):int(x2)]
        if not r.size or r.reshape(-1, 3).std(axis=0).max() < 3:
            res[i] = ""
            continue
        res[i] = conocida(r)
        if res[i] is None:
            dudas.append((i, r.copy()))
    if dudas:
        unicas = []  # la misma imagen repetida se pregunta una sola vez
        for i, r in dudas:
            j = next((j for j, (_, u) in enumerate(unicas) if distancia(u, r) < 40), None)
            if j is None:
                unicas.append(([i], r))
            else:
                unicas[j][0].append(i)
        mandar(leer=[base64.b64encode(cv2.imencode(".png", r)[1]).decode() for _, r in unicas], pista=str(hint)[:200])
        for (ii, r), t in zip(unicas, recibir()["leido"]):
            if t.startswith("?"):  # cortado o a medio dibujar: no se memoriza, y si insiste se avisa
                clave = (r.shape, r.tobytes())
                ilegibles[clave] = ilegibles.get(clave, 0) + 1
                if ilegibles[clave] > 1:
                    raise ValueError(f"crop {cajas[ii[0]]} cannot be read with certainty ({t}). Make the crop contain the whole symbol, also the widest one")
                t = "?"
            else:
                recordar(r, t)
            for i in ii:
                res[i] = t
    return res


def olvidar(img, *cajas):
    """El juego no aceptó algo que parecía válido: quizá se leyó mal. La próxima vez se lee de nuevo."""
    for x1, y1, x2, y2 in cajas:
        r = img[max(0, int(y1)):int(y2), max(0, int(x1)):int(x2)]
        t = conocida(r) if r.size else None
        if t is not None:
            vistas[:] = [v for v in vistas if v[2] != t or distancia(v[0], r) >= 40]
            exactas.clear()


def leer(img, x1, y1, x2, y2, hint=""):
    return leer_varios(img, [(x1, y1, x2, y2)], hint)[0]


def main():
    d = recibir()
    for png, t in d["vistas"]:
        recordar(cv2.imdecode(np.frombuffer(base64.b64decode(png), np.uint8), 1), t)
    g = {"__name__": "jugador", "np": np, "cv2": cv2, "leer": leer, "leer_varios": leer_varios, "olvidar": olvidar, "log": log, "print": log,
         "fin": fin, "ayuda": ayuda}
    try:
        exec(compile(d["codigo"], "jugador.py", "exec"), g)
        mandar(listo=True, vivo=bool(g.get("EN_VIVO")), falta="jugar" not in g)
    except BaseException:
        mandar(error=traceback.format_exc(limit=-4)[-1500:])
        return
    while True:
        d = recibir()
        try:
            r = g["jugar"](d["img"])
            r = [r] if isinstance(r, str) else list(r or [])
            mandar(acciones=[str(q) for q in r][:40], log=diario[-8:])
        except Fin as e:
            mandar(fin=str(e), log=diario[-8:])
        except Ayuda as e:
            mandar(ayuda=str(e), log=diario[-8:])
        except Exception:
            mandar(error=traceback.format_exc(limit=-4)[-1500:], log=diario[-8:])


if __name__ == "__main__":
    main()
