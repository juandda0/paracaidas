"""¿Acierta a botones pequeños y juntos en una pantalla de 1920x1080, según el ancho de imagen que recibe? Usa Claude.
punteria.py modelo ancho [ancho…]"""
import io, os, random, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from paracaidas.cerebro import Cerebro
SIS = "You operate a desktop. For each frame reply with exactly one line: `c X Y`, in pixels of the image. Nothing else."
NOM = "Andrea Andrés Adriana Camila Camilo Carlos Carla Daniel Daniela Diego Elena Felipe Gabriel Gabriela Juana Juan Laura Lucas Lucía Luis Luisa Mario María Mariana Mateo Paula Pablo Pedro Sara Sergio".split()
ACC = ["editar", "copiar", "mover", "borrar"]
F = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n)
def pantalla(r):
    """Lista densa: filas de 26 px, cuatro iconos de 16 px por fila, como en un gestor de archivos o una barra de herramientas."""
    im = Image.new("RGB", (1920, 1080), "#fafafa"); d = ImageDraw.Draw(im); q = []
    for c in range(2):
        for i, n in enumerate(r.sample(NOM, 30)):
            x, y = 60 + c * 930, 120 + i * 30; d.rectangle([x, y, x + 860, y + 26], outline="#d4d4d8"); d.text((x + 10, y + 5), n, fill="#222", font=F(13))
            for j, a in enumerate(ACC):
                a1, b1 = x + 700 + j * 24, y + 5; m = (a1 + 8, b1 + 8)
                if a == "editar": d.line([a1 + 2, b1 + 14, a1 + 13, b1 + 2], fill="#333", width=3)
                elif a == "copiar": d.rectangle([a1 + 1, b1 + 1, a1 + 10, b1 + 10], outline="#333"); d.rectangle([a1 + 5, b1 + 5, a1 + 14, b1 + 14], outline="#333", fill="#fafafa")
                elif a == "mover": d.line([a1 + 1, b1 + 8, a1 + 14, b1 + 8], fill="#333", width=2); d.polygon([(a1 + 15, b1 + 8), (a1 + 9, b1 + 3), (a1 + 9, b1 + 13)], fill="#333")
                else: d.line([a1 + 2, b1 + 2, a1 + 13, b1 + 13], fill="#333", width=2); d.line([a1 + 13, b1 + 2, a1 + 2, b1 + 13], fill="#333", width=2)
                q.append((n, "izquierda" if c == 0 else "derecha", a, m))
    return im, r.choice(q)
N = int(os.environ.get("N", 14)); mod = sys.argv[1]
for an in map(int, sys.argv[2:]):
    c = Cerebro(SIS, mod); r = random.Random(7); t, bien, dist, kb = [], 0, [], []
    for i in range(N + 1):
        im, (n, lado, a, (x, y)) = pantalla(r); e = 1920 / an; b = io.BytesIO(); im.resize((an, round(1080 / e)), Image.LANCZOS).save(b, "JPEG", quality=82); buf = ""; kb.append(len(b.getvalue()) / 1024)
        for k, v in c.turno(f"In the {'left' if lado == 'izquierda' else 'right'} column, row «{n}»: click its icon «{a}» (icons: editar = pencil line, copiar = two squares, mover = arrow, borrar = X).", [b.getvalue()]):
            if k == "texto": buf += v
            elif v["error"]: sys.exit(v["error"][:300])
            else: f = v
        if not i: continue  # la primera incluye el arranque
        try: X, Y = (float(q) * e for q in buf.split()[1:3])
        except Exception: X = Y = -999
        t.append(f["total"]); dist.append(np.hypot(X - x, Y - y)); bien += abs(X - x) <= 11 and abs(Y - y) <= 11
    print(f"{mod} ancho {an}: acierta {bien}/{N} | error p50 {np.median(dist):.1f} px, máx {max(dist):.0f} | turno p50 {np.median(t)*1000:.0f} ms | {np.mean(kb):.0f} KB", flush=True); c.cerrar()
