"""Juegos de prueba: 2048, solitario (Klondike de a una carta) frutas y helado (tiempo real).
Cada uno va escribiendo su estado en un JSON: el resultado lo dice el juego, no Claude."""
import json, math, os, random, sys, time
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk
CUAL, SALIDA = sys.argv[1:3]; random.seed(int(sys.argv[3]) if len(sys.argv) > 3 else 5)
def guardar(d):
    with open(SALIDA + ".t", "w") as f: json.dump(d, f)
    os.replace(SALIDA + ".t", SALIDA)
def hexa(h): return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
def caja(cr, x, y, w, h, c, r=6, borde=None):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -1.5708, 0); cr.arc(x + w - r, y + h - r, r, 0, 1.5708); cr.arc(x + r, y + h - r, r, 1.5708, 3.1416); cr.arc(x + r, y + r, r, 3.1416, 4.7124); cr.close_path()
    cr.set_source_rgb(*hexa(c)); cr.fill_preserve() if borde else cr.fill()
    if borde: cr.set_source_rgb(*hexa(borde)); cr.set_line_width(1.5); cr.stroke()
def texto(cr, t, x, y, px, c, centro=True, negrita=True):
    cr.select_font_face("Sans", 0, int(negrita)); cr.set_font_size(px); e = cr.text_extents(t); cr.set_source_rgb(*hexa(c))
    cr.move_to(x - e.width / 2 - e.x_bearing if centro else x, y - e.height / 2 - e.y_bearing if centro else y); cr.show_text(t)

class D2048:
    C = {0: "cdc1b4", 2: "eee4da", 4: "ede0c8", 8: "f2b179", 16: "f59563", 32: "f67c5f", 64: "f65e3b", 128: "edcf72", 256: "edcc61", 512: "edc850", 1024: "edc53f", 2048: "edc22e"}
    def __init__(s): s.b = [[0] * 4 for _ in range(4)]; s.p = s.n = 0; s.t = None; s.nueva = None; s.fin = False; s.pone(); s.pone(); s.guarda()
    def guarda(s): guardar({"puntos": s.p, "jugadas": s.n, "max": max(map(max, s.b)), "fin": s.fin, "seg": time.monotonic() - s.t if s.t else 0})
    def pone(s):
        v = [(i, j) for i in range(4) for j in range(4) if not s.b[i][j]]; i, j = random.choice(v); s.b[i][j] = 4 if random.random() < .1 else 2; s.nueva = (i, j, time.monotonic())
    def fila(s, f):
        f = [q for q in f if q]; o = []; g = 0
        while f:
            q = f.pop(0)
            if f and f[0] == q: f.pop(0); q *= 2; g += q
            o.append(q)
        return o + [0] * (4 - len(o)), g
    def mover(s, d):
        b = s.b; T = lambda m: [list(q) for q in zip(*m)]; R = lambda m: [q[::-1] for q in m]
        m = T(b) if d in "ud" else b; m = R(m) if d in "dr" else m; L = [s.fila(q) for q in m]; g = sum(q[1] for q in L); m = [q[0] for q in L]; m = R(m) if d in "dr" else m
        return (T(m) if d in "ud" else m), g
    def tecla(s, k):
        d = {"Up": "u", "Down": "d", "Left": "l", "Right": "r"}.get(k)
        if not d or s.fin: return
        s.t = s.t or time.monotonic(); m, g = s.mover(d)
        if m != s.b: s.b = m; s.p += g; s.n += 1; s.pone(); s.fin = all(s.mover(q)[0] == s.b for q in "udlr")
        s.guarda()
    def clic(s, t, x, y, n):
        if t == "baja" and s.fin: s.b = [[0] * 4 for _ in range(4)]; s.p = 0; s.fin = False; s.pone(); s.pone(); s.guarda()
    def dibujar(s, cr, w, h):
        cr.set_source_rgb(*hexa("faf8ef")); cr.paint(); L = 500; X, Y = (w - L) / 2, (h - L) / 2 + 40; texto(cr, "2048", X + 80, Y - 60, 64, "776e65"); caja(cr, X + 360, Y - 90, 140, 60, "bbada0"); texto(cr, "SCORE", X + 430, Y - 76, 13, "eee4da"); texto(cr, str(s.p), X + 430, Y - 50, 24, "ffffff"); caja(cr, X, Y, L, L, "bbada0")
        for i in range(4):
            for j in range(4):
                v = s.b[i][j]; z = 106.0
                if s.nueva and s.nueva[:2] == (i, j): z *= min(1, .3 + .7 * (time.monotonic() - s.nueva[2]) / .12)
                cx, cy = X + 15 + j * 121 + 53, Y + 15 + i * 121 + 53; caja(cr, cx - 53, cy - 53, 106, 106, s.C[0])
                if v: caja(cr, cx - z / 2, cy - z / 2, z, z, s.C.get(v, "3c3a32")); texto(cr, str(v), cx, cy, (55 if v < 100 else 45 if v < 1000 else 35) * z / 106, "776e65" if v < 8 else "f9f6f2")
        if s.fin: cr.set_source_rgba(.93, .89, .85, .73); cr.rectangle(X, Y, L, L); cr.fill(); texto(cr, "Game over!", X + 250, Y + 200, 56, "776e65"); caja(cr, X + 180, Y + 270, 140, 46, "8f7a66"); texto(cr, "Try again", X + 250, Y + 293, 18, "f9f6f2")

class Solitario:
    P = "♠♥♦♣"; V = "A 2 3 4 5 6 7 8 9 10 J Q K".split(); AN, AL = 92, 128
    def __init__(s):
        m = [(v, p) for p in range(4) for v in range(13)]; random.shuffle(m); s.col = []
        for i in range(7): s.col.append([[*m.pop(), k == i] for k in range(i + 1)])
        s.maz = [[*q, False] for q in m]; s.des = []; s.base = [[] for _ in range(4)]; s.man = None; s.t = time.monotonic(); s.n = s.malas = 0; s.guarda()
    def guarda(s): guardar({"en_bases": sum(map(len, s.base)), "jugadas": s.n, "rechazadas": s.malas, "tapadas": sum(not c[2] for q in s.col for c in q), "fin": sum(map(len, s.base)) == 52, "seg": time.monotonic() - s.t, "des": s.des[-1:], "cols": [q[-1:] for q in s.col], "largos": [len(q) for q in s.col], "cartas": sum(map(len, s.col)) + len(s.maz) + len(s.des) + sum(map(len, s.base)) + (len(s.man[0]) if s.man else 0)})
    def xc(s, i): return s.X + i * 112
    def ys(s, q):
        y, o = 210, []
        for c in q: o.append(y); y += 32 if c[2] else 14
        return o
    def toca(s, x, y):
        for i in range(7):
            if s.xc(i) <= x <= s.xc(i) + s.AN:
                if 40 <= y <= 40 + s.AL: return ("maz", 0) if i == 0 else ("des", 0) if i == 1 else ("base", i - 3) if i >= 3 else None
                Y = s.ys(s.col[i])
                for k in reversed(range(len(Y))):
                    if Y[k] <= y <= Y[k] + s.AL: return "col", i, k
                return "col", i, len(Y)
    def vale(s, cs, d):
        v, p, _ = cs[0]
        if d[0] == "base": b = s.base[d[1]]; return len(cs) == 1 and (v == 0 if not b else b[-1][1] == p and b[-1][0] == v - 1)
        q = s.col[d[1]]; return v == 12 if not q else q[-1][2] and q[-1][0] == v + 1 and (q[-1][1] in (1, 2)) != (p in (1, 2))
    def soltar(s, d):
        cs, o = s.man[:2]; s.man = None; ok = d and d[0] in ("base", "col") and d[:2] != o[:2] and s.vale(cs, d)
        if ok:
            (s.base[d[1]] if d[0] == "base" else s.col[d[1]]).extend(cs); s.n += 1
            if o[0] == "col" and s.col[o[1]]: s.col[o[1]][-1][2] = True
        else: (s.des if o[0] == "des" else s.col[o[1]] if o[0] == "col" else s.base[o[1]]).extend(cs)
        return ok
    def clic(s, t, x, y, n):
        q = s.toca(x, y)
        if t == "baja":
            if not q: return
            if q[0] == "maz":
                if s.maz: c = s.maz.pop(); c[2] = True; s.des.append(c)
                else: s.maz = [[a, b, False] for a, b, _ in reversed(s.des)]; s.des = []
                s.n += 1; s.guarda(); return
            L = s.des if q[0] == "des" else s.base[q[1]] if q[0] == "base" else s.col[q[1]]; k = q[2] if q[0] == "col" else len(L) - 1
            if 0 <= k < len(L) and L[k][2]:
                cs = L[k:]; del L[k:]; s.man = [cs, q, x, y, x, y]
                if n == 2 and len(cs) == 1:
                    for b in range(4):
                        if s.vale(cs, ("base", b)): s.soltar(("base", b)); break
                    s.guarda()
        elif s.man and t == "mueve": s.man[4:6] = x, y
        elif s.man and t == "sube":
            lejos = abs(x - s.man[2]) + abs(y - s.man[3]) > 8; ok = s.soltar(q); s.malas += lejos and not ok; s.guarda()
    def tecla(s, k): pass
    def carta(s, cr, c, x, y):
        if not c[2]: return caja(cr, x, y, s.AN, s.AL, "2b5aa8", 8, "ffffff")
        k = "c62828" if c[1] in (1, 2) else "1a1a1a"; caja(cr, x, y, s.AN, s.AL, "ffffff", 8, "555555"); texto(cr, s.V[c[0]] + s.P[c[1]], x + 7, y + 24, 22, k, False); texto(cr, s.P[c[1]], x + s.AN / 2, y + 80, 46, k)
    def dibujar(s, cr, w, h):
        s.X = (w - 764) / 2; cr.set_source_rgb(*hexa("1f7a4d")); cr.paint()
        for i in (0, 1, 3, 4, 5, 6): caja(cr, s.xc(i), 40, s.AN, s.AL, "1a6a42", 8, "5aa27c")
        if s.maz: s.carta(cr, s.maz[-1], s.xc(0), 40)
        else: texto(cr, "↻", s.xc(0) + 46, 104, 50, "5aa27c")
        if s.des: s.carta(cr, s.des[-1], s.xc(1), 40)
        for i, b in enumerate(s.base):
            if b: s.carta(cr, b[-1], s.xc(i + 3), 40)
        for i, q in enumerate(s.col):
            for c, y in zip(q, s.ys(q)): s.carta(cr, c, s.xc(i), y)
        if s.man:
            for k, c in enumerate(s.man[0]): s.carta(cr, c, s.man[4] - 46, s.man[5] - 16 + k * 32)
        if sum(map(len, s.base)) == 52: texto(cr, "You win!", w / 2, h / 2, 80, "ffffff")

class Frutas:
    """Caen frutas y bombas; la canasta se mueve con las flechas. 60 s desde la primera tecla."""
    def __init__(s): s.x = 300.0; s.c = []; s.ab = set(); s.ok = s.mal = s.bom = 0; s.t = None; s.u = s.sal = time.monotonic(); s.fin = False; s.guarda()
    def guarda(s): guardar({"atrapadas": s.ok, "perdidas": s.mal, "bombas": s.bom, "fin": s.fin})
    def tecla(s, k, abajo=True):
        if k in ("Left", "Right"): s.ab.add(k) if abajo else s.ab.discard(k); s.t = s.t or time.monotonic()
    def clic(s, *a): pass
    def dibujar(s, cr, w, h):
        a = time.monotonic(); dt = min(.05, a - s.u); s.u = a; X, Y = (w - 600) / 2, 90
        if s.t and not s.fin:
            s.x = min(560, max(40, s.x + 420 * dt * (("Right" in s.ab) - ("Left" in s.ab))))
            if a - s.sal > .75: s.sal = a; s.c.append([random.uniform(30, 570), 0.0, random.random() < .3])
            for c in s.c: c[1] += 230 * dt
            for c in [c for c in s.c if c[1] > 530]:
                s.c.remove(c); d = abs(c[0] - s.x) < 52
                if c[2]: s.bom += d
                else: s.ok += d; s.mal += not d
                s.guarda()
            if a - s.t > 60: s.fin = True; s.guarda()
        cr.set_source_rgb(*hexa("eef3f8")); cr.paint(); caja(cr, X, Y, 600, 580, "cfe6f5"); texto(cr, f"Frutas {s.ok}   Bombas {s.bom}", w / 2, 60, 26, "333333")
        for x, y, b in s.c: cr.arc(X + x, Y + y, 17, 0, 6.2832); cr.set_source_rgb(*hexa("222222" if b else "2e9e3f")); cr.fill()
        caja(cr, X + s.x - 45, Y + 530, 90, 30, "b5651d")
        if s.fin: texto(cr, "Game over", w / 2, 380, 60, "333333")
        elif not s.t: texto(cr, "← → to start. Catch green, avoid black", w / 2, 340, 24, "333333")

class Helado:
    """Como Bad Ice-Cream: tiempo real, y NO atiende eventos: mira 30 veces por segundo qué está hundido.
    Menú con botón que exige pasar por encima y luego mantener el clic. Un toque corto solo gira al personaje;
    para avanzar hay que sostener la flecha. Se gana con todas las frutas; el enemigo mata. Espacio rompe o pone hielo."""
    M = ["#############", "#...........#", "#.f.h.h.h.f.#", "#...h...h...#", "#.h.......h.#", "#...f.P.f...#", "#.h.......h.#", "#...h...h...#", "#.f.h.h.h.f.#", "#.........E.#", "#############"]
    Z = 44
    def __init__(s): s.ab = set(); s.raton = [0, 0, False]; s.sobre = False; s.est = "menu"; s.muertes = 0; s.u = 0; s.perdidas = 0; s.nivel(); s.guarda()
    def nivel(s):
        s.g = [list(q) for q in s.M]; s.dir = (0, 1); s.sost = 0; s.frutas = sum(q.count("f") for q in s.g); s.tot = s.frutas
        for y, q in enumerate(s.g):
            for x, c in enumerate(q):
                if c == "P": s.p = [x, y]; s.g[y][x] = "."
                if c == "E": s.e = [x, y]; s.ed = (-1, 0); s.g[y][x] = "."
        s.pp, s.ep, s.esp, s.n = list(s.p), list(s.e), False, 0
    def guarda(s): guardar({"estado": s.est, "frutas": s.tot - s.frutas, "de": s.tot, "muertes": s.muertes, "fin": s.est == "gano"})
    def tecla(s, k, abajo=True): s.ab.add(k) if abajo else s.ab.discard(k)
    def clic(s, t, x, y, n): s.raton[:2] = x, y; s.raton[2] = True if t == "baja" else False if t == "sube" else s.raton[2]
    def libre(s, x, y): return s.g[y][x] not in "#h"
    def paso(s, w, h):
        s.n += 1; x, y, b = s.raton; encima = abs(x - w / 2) < 90 and abs(y - h / 2 - 60) < 30
        if s.est != "juego":
            if encima and s.sobre and b: s.est = "juego"; s.nivel(); s.guarda()
            s.sobre = encima and not b or (encima and s.sobre); return
        d = next((v for k, v in (("Left", (-1, 0)), ("Right", (1, 0)), ("Up", (0, -1)), ("Down", (0, 1))) if k in s.ab), None); s.sost = s.sost + 1 if d and d == s.dir else 0
        if d: s.dir = d
        llego = abs(s.pp[0] - s.p[0]) + abs(s.pp[1] - s.p[1]) < .01
        if llego and d and s.sost >= 3 and s.libre(s.p[0] + d[0], s.p[1] + d[1]): s.p = [s.p[0] + d[0], s.p[1] + d[1]]
        e = "space" in s.ab
        if e and not s.esp and llego:
            x, y = s.p[0] + s.dir[0], s.p[1] + s.dir[1]; rompe = s.g[y][x] == "h"
            while (s.g[y][x] == "h") if rompe else (s.g[y][x] == "." and [x, y] != s.e): s.g[y][x] = "." if rompe else "h"; x += s.dir[0]; y += s.dir[1]
        s.esp = e
        for a, b, v in ((s.pp, s.p, .2), (s.ep, s.e, .09)):
            for i in (0, 1): a[i] += max(-v, min(v, b[i] - a[i]))
        if s.g[s.p[1]][s.p[0]] == "f" and llego: s.g[s.p[1]][s.p[0]] = "."; s.frutas -= 1; s.guarda()
        if abs(s.ep[0] - s.e[0]) + abs(s.ep[1] - s.e[1]) < .01:
            o = [q for q in ((1, 0), (-1, 0), (0, 1), (0, -1)) if s.libre(s.e[0] + q[0], s.e[1] + q[1])]; r = (-s.ed[0], -s.ed[1]); o = [q for q in o if q != r] or o
            if o: s.ed = s.ed if s.ed in o and random.random() < .6 else random.choice(o); s.e = [s.e[0] + s.ed[0], s.e[1] + s.ed[1]]
        if not s.frutas: s.est = "gano"; s.guarda()
        elif abs(s.pp[0] - s.ep[0]) + abs(s.pp[1] - s.ep[1]) < .7: s.est = "perdio"; s.muertes += 1; s.guarda()
    def dibujar(s, cr, w, h):
        a = time.monotonic()
        if a - s.u > 1 / 31: s.u = a; s.paso(w, h)
        cr.set_source_rgb(*hexa("2a4d7c")); cr.paint()
        if s.est != "juego":
            texto(cr, {"menu": "ICE CREAM MAZE", "gano": "LEVEL COMPLETE!", "perdio": "YOU MELTED"}[s.est], w / 2, h / 2 - 80, 54, "ffffff"); caja(cr, w / 2 - 90, h / 2 + 30, 180, 60, "ffcc33" if s.sobre else "e8a020", 14); texto(cr, "PLAY" if s.est == "menu" else "PLAY AGAIN", w / 2, h / 2 + 60, 24, "333333")
            texto(cr, "Arrows: hold to walk. Space: make or break ice. Collect all the fruit, avoid the red monster", w / 2, h / 2 + 140, 18, "ffffff"); return
        Z = s.Z; X, Y = (w - 13 * Z) / 2, (h - 11 * Z) / 2 + 20; texto(cr, f"Fruit {s.tot - s.frutas}/{s.tot}", w / 2, Y - 30, 26, "ffffff")
        for y, q in enumerate(s.g):
            for x, c in enumerate(q):
                cr.rectangle(X + x * Z, Y + y * Z, Z, Z); cr.set_source_rgb(*hexa({"#": "16304f", "h": "8fd8f5"}.get(c, "e9f4fa"))); cr.fill()
                if c == "h": caja(cr, X + x * Z + 3, Y + y * Z + 3, Z - 6, Z - 6, "b9eaff", 5, "5fb8dd")
                if c == "f": cr.arc(X + x * Z + 22, Y + y * Z + 22, 12, 0, 6.2832); cr.set_source_rgb(*hexa("f2c200")); cr.fill()
        for q, c in ((s.ep, "d62828"), (s.pp, "8a5a3c")): cr.arc(X + q[0] * Z + 22, Y + q[1] * Z + 22, 17, 0, 6.2832); cr.set_source_rgb(*hexa(c)); cr.fill()
        cr.arc(X + s.pp[0] * Z + 22 + s.dir[0] * 9, Y + s.pp[1] * Z + 22 + s.dir[1] * 9, 5, 0, 6.2832); cr.set_source_rgb(1, 1, 1); cr.fill()

def abrir(a):
    v = Gtk.ApplicationWindow(application=a, title={"2048": "2048", "solitario": "Solitaire", "frutas": "Fruit Catcher", "helado": "Ice Cream Maze"}[CUAL]); J = {"2048": D2048, "solitario": Solitario, "frutas": Frutas, "helado": Helado}[CUAL]()
    z = Gtk.DrawingArea(); z.set_draw_func(lambda _a, cr, w, h: J.dibujar(cr, w, h)); v.set_child(z); ult = [0, 0]; hasta = [0.0]
    def pinta(): hasta[0] = time.monotonic() + .2
    def tic(*_):
        if CUAL in ("frutas", "helado") or time.monotonic() < hasta[0]: z.queue_draw()
        return True
    z.add_tick_callback(tic)
    k = Gtk.EventControllerKey(); k.connect("key-pressed", lambda _k, val, *_: (J.tecla(Gdk.keyval_name(val)), pinta(), True)[2]); k.connect("key-released", lambda _k, val, *_: J.tecla(Gdk.keyval_name(val), False) if CUAL in ("frutas", "helado") else None); v.add_controller(k)
    g = Gtk.GestureClick(); g.connect("pressed", lambda _g, n, x, y: (ult.__setitem__(slice(0, 2), [x, y]), J.clic("baja", x, y, n), pinta())); g.connect("released", lambda _g, n, x, y: (J.clic("sube", x, y, n), pinta())); g.connect("unpaired-release", lambda _g, x, y, *_: (J.clic("sube", x, y, 1), pinta()))
    m = Gtk.EventControllerMotion(); m.connect("motion", lambda _m, x, y: (J.clic("mueve", x, y, 1), pinta()) if CUAL == "helado" or getattr(J, "man", None) else None); z.add_controller(m); z.add_controller(g); v.maximize(); v.present()
app = Gtk.Application(application_id="co.paracaidas.Juego"); app.connect("activate", abrir); app.run([])
