"""Latencia por modelo: imagen nueva -> primera acción completa (sesión ya abierta)."""
import io, os, random, sys, time
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from paracaidas.cerebro import Cerebro
SIS = "You control a computer. For each screenshot reply with exactly one line: `c X Y`, clicking the center of the red circle, in image pixels. Nothing else."
def img(w, h):
    im = Image.new("RGB", (w, h), "#f5f5f5"); d = ImageDraw.Draw(im)
    for i in range(12): d.rectangle([20, 20+i*50, 180, 55+i*50], outline="#888"); d.text((30, 30+i*50), f"Opción {i}", fill="#222")
    x, y = random.randint(240, w-40), random.randint(40, h-40); d.ellipse([x-22, y-22, x+22, y+22], fill="#dc2626")
    b = io.BytesIO(); im.save(b, "JPEG", quality=80); return b.getvalue(), x, y
random.seed(3); W, H = 1280, 720
for mod in sys.argv[1:]:
    c = Cerebro(SIS, mod); t1s, tl, err = [], [], []
    for i in range(9):
        j, x, y = img(W, H); t0 = time.monotonic(); buf = ""; linea = None
        for k, v in c.turno("frame", [j]):
            if k == "texto":
                buf += v
            elif v["error"]: print(mod, "ERROR", v["error"][:300]); sys.exit(1)
            else: f = v
        if i == 0: print(f"{mod}: arranque {f['total']:.1f}s"); continue
        t1s.append(f["primer_token"]); tl.append(f["total"])
        try: _, a, b = buf.split()[:3]; err.append(np.hypot(float(a)-x, float(b)-y))
        except Exception: err.append(999)
    print(f"{mod:34s} 1er token p50 {np.median(t1s)*1000:5.0f}  turno p50 {np.median(tl)*1000:5.0f} max {max(tl)*1000:5.0f} ms | error px p50 {np.median(err):.0f} max {max(err):.0f} | cache {f['cache']} nuevo {f['nuevo']} sal {f['salida']}", flush=True)
    c.cerrar()
