"""Dibuja sobre toda la pantalla, con cara de marcador, y deja pasar los clics.

Señalar (step, box, arrow…) sale quieto: se pinta una vez y no gasta nada. Solo se repinta la zona
de lo que se mueve: una animación pedida por el usuario o el trazo de una ilustración.
"""
import math
import sys
import time
import zlib

import cv2
import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF, QRegion, QTransform
from PyQt6.QtWidgets import QApplication, QWidget

from . import dibujo
from .dibujo import COLORES, NUM

ACENTO, TINTA, BLANCO, PAPEL = COLORES["naranja"], COLORES["negro"], "#ffffff", "#fffdf7"
LETRA = 17
MAXIMO = 600  # piezas; más que eso es un error, no un dibujo
ASOMO = 0.3  # s que se ignora en el video la zona de algo que acaba de aparecer


def tono(c, a=1.0):
    q = QColor(c)
    q.setAlphaF(max(0.0, min(1.0, a)))
    return q


def fuente(px, peso=600):
    f = QFont()
    f.setFamilies(["Inter", "Adwaita Sans", "Cantarell", "sans-serif"])
    f.setPixelSize(max(8, min(300, int(px))))
    f.setWeight(QFont.Weight(peso))
    return f


def ancho(txt, px=LETRA):
    return QFontMetricsF(fuente(px)).horizontalAdvance(txt)


def sale(t):
    return 1 - (1 - min(1, max(0, t))) ** 3


def rect(x1, y1, x2, y2):
    return QRectF(QPointF(x1, y1), QPointF(x2, y2)).normalized()


# -- caminos
def svg(d):
    """El atributo `d` de un path de SVG, como QPainterPath."""
    P, x, y, sx, sy, cx, cy, ant = QPainterPath(), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, ""
    for op, resto in re_ordenes(d):
        U, rel = op.upper(), op.islower()
        if U == "Z":
            P.closeSubpath()
            x, y, ant = sx, sy, U
            continue
        v, n = numeros_arco(resto) if U == "A" else [float(q) for q in NUM.findall(resto)], \
            {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}[U]
        for i in range(0, len(v) - n + 1, n):
            a = v[i:i + n]
            ox, oy = (x, y) if rel else (0, 0)
            if U in "HV":
                x, y = (a[0] + ox, y) if U == "H" else (x, a[0] + oy)
                P.lineTo(x, y)
            elif U == "A":
                x2, y2 = a[5] + ox, a[6] + oy
                arco(P, x, y, abs(a[0]), abs(a[1]), math.radians(a[2]), bool(a[3]), bool(a[4]), x2, y2)
                x, y = x2, y2
            else:
                p = [q + (oy if j % 2 else ox) for j, q in enumerate(a)]
                if U in "ST":  # el punto de control que falta es el reflejo del anterior
                    sigue = ant in ("CS" if U == "S" else "QT") and ant
                    p = [2 * x - cx if sigue else x, 2 * y - cy if sigue else y] + p
                if U == "M" and i == 0:
                    P.moveTo(*p)
                    sx, sy = p
                elif U in "ML":
                    P.lineTo(*p)
                elif U in "CS":
                    P.cubicTo(*p)
                else:
                    P.quadTo(*p)
                if U not in "ML":
                    cx, cy = p[-4], p[-3]
                x, y = p[-2], p[-1]
            ant = U
    return P


def re_ordenes(d):
    i = [k for k, c in enumerate(d) if c in "MLHVCSQTAZmlhvcsqtaz"] + [len(d)]
    return [(d[a], d[a + 1:b]) for a, b in zip(i, i[1:])]


def numeros_arco(t):
    """En un arco, los dos indicadores 0/1 pueden venir pegados al número que sigue: `a9 9 0 1010 0`."""
    v, i = [], 0
    while True:
        while i < len(t) and t[i] in " ,\t":
            i += 1
        if len(v) % 7 in (3, 4) and i < len(t) and t[i] in "01":
            v.append(float(t[i]))
            i += 1
        elif m := NUM.match(t, i):
            v.append(float(m[0]))
            i = m.end()
        else:
            return v


def arco(P, x1, y1, rx, ry, fi, grande, horario, x2, y2):
    if not rx or not ry or (x1 == x2 and y1 == y2):
        return P.lineTo(x2, y2)
    c, s, dx, dy = math.cos(fi), math.sin(fi), (x1 - x2) / 2, (y1 - y2) / 2
    u, v = c * dx + s * dy, c * dy - s * dx
    if (k := (u / rx) ** 2 + (v / ry) ** 2) > 1:
        rx, ry = rx * k ** .5, ry * k ** .5
    q = (rx * v) ** 2 + (ry * u) ** 2
    k = (max(0, (rx * ry) ** 2 - q) / q) ** .5 * (1 if grande != horario else -1)
    cu, cv = k * rx * v / ry, -k * ry * u / rx
    X, Y = c * cu - s * cv + (x1 + x2) / 2, s * cu + c * cv + (y1 + y2) / 2
    a = math.atan2((v - cv) / ry, (u - cu) / rx)
    d = math.atan2((-v - cv) / ry, (-u - cu) / rx) - a
    d += 2 * math.pi if horario and d < 0 else -2 * math.pi if not horario and d > 0 else 0
    n = max(6, int(abs(d) * 12))
    for i in range(1, n + 1):
        t = a + d * i / n
        e, f = rx * math.cos(t), ry * math.sin(t)
        P.lineTo(X + c * e - s * f, Y + s * e + c * f)


def a_mano(z, r=10):
    """Un recuadro que abre y cierra en la misma esquina pasándose un poco, como quien lo hace a mano."""
    P, (x1, y1, x2, y2) = QPainterPath(), z.getCoords()
    r = min(r, z.width() / 2, z.height() / 2)
    P.moveTo(x1 + r, y1)
    for px, py, cx, cy, fx, fy in ((x2 - r, y1, x2, y1, x2, y1 + r), (x2, y2 - r, x2, y2, x2 - r, y2),
                                   (x1 + r, y2, x1, y2, x1, y2 - r), (x1, y1 + r, x1, y1, x1 + r, y1 - 1)):
        P.lineTo(px, py)
        P.quadTo(cx, cy, fx, fy)
    P.lineTo(min(x1 + r + 14, x2 - r), y1 + 1)
    return P


def vuelta(z):
    P, c, a, b = QPainterPath(), z.center(), z.width() / 2, z.height() / 2
    for i in range(101):
        t, k = i / 100 * 2.14 * math.pi - 2.2, 1 + .05 * (i / 100 - .5)
        q = QPointF(c.x() + a * k * math.cos(t), c.y() + b * k * math.sin(t))
        P.lineTo(q) if i else P.moveTo(q)
    return P


def curva(x1, y1, x2, y2, comba=.18):
    P, dx, dy = QPainterPath(QPointF(x1, y1)), x2 - x1, y2 - y1
    k = -comba if dx < 0 else comba
    P.quadTo((x1 + x2) / 2 + dy * k, (y1 + y2) / 2 - dx * k, x2, y2)
    return P


class Trazo:
    """Un camino hecho cinta de ancho variable, con temblor de mano, que se puede pintar por partes."""

    def __init__(self, camino, grosor=4.5, mano=1.0):
        self.cintas, self.largo = [], 0.0
        # ×8: Qt parte las curvas en tramos rectos que, a tamaño normal, se notan
        for pol in camino.toSubpathPolygons(QTransform.fromScale(8, 8)):
            p = np.array([(q.x(), q.y()) for q in pol], float).reshape(-1, 2) / 8
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))] if len(p) > 1 else [0]
            if (L := d[-1]) < .5:
                continue
            n = min(3000, max(4, int(L / 2.5)))
            s = np.linspace(0, L, n)
            q = np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])]
            t = np.gradient(q, axis=0)
            t = np.c_[[np.convolve(np.pad(k, 1, "edge"), (.25, .5, .25), "valid") for k in t.T]].T
            t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]
            nor = np.c_[-t[:, 1], t[:, 0]]
            azar = np.random.default_rng(zlib.crc32(q.round(1).tobytes()))  # el mismo dibujo tiembla igual
            q = q + nor * (self._temblor(n, 14, azar) * min(1.1, L / 90) * mano)[:, None]
            w = grosor / 2 * (1 + .16 * mano * self._temblor(n, 10, azar))
            if np.hypot(*(p[0] - p[-1])) > grosor * 2:  # abierto: las puntas se afinan
                w = w * np.minimum(1, np.minimum(s / (grosor * 2.2) + .55, (L - s) / (grosor * 3) + .45))
            self.cintas.append((q, nor * w[:, None], w, self.largo, L))
            self.largo += L

    @staticmethod
    def _temblor(n, paso, azar):
        """Ruido lento y suave: una mano, no estática."""
        m = max(2, n // paso + 2)
        v, s = azar.uniform(-1, 1, m), np.linspace(0, m - 1.001, n)
        i = s.astype(int)
        f = (s - i) ** 2 * (3 - 2 * (s - i))
        return v[i] * (1 - f) + v[i + 1] * f

    def pintar(self, p, c, f=1.0):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        P, meta = QPainterPath(), f * self.largo
        P.setFillRule(Qt.FillRule.WindingFill)
        for q, o, w, ini, L in self.cintas:
            if meta <= ini:
                break
            k = max(2, math.ceil(len(q) * min(1, (meta - ini) / L)))
            P.addPolygon(QPolygonF([QPointF(x, y) for x, y in np.r_[q[:k] + o[:k], (q[:k] - o[:k])[::-1]].tolist()]))
            P.closeSubpath()
            for i in (0, k - 1):  # aparte: dentro del camino, la punta redonda podría restar
                p.drawEllipse(QPointF(*q[i]), w[i], w[i])
        p.drawPath(P)


class Pieza:
    """f(p, k, t): k va de 0 a 1 mientras aparece; t son los segundos que lleva animada después."""

    def __init__(self, zona, f, dur=0.0, bucle=False, cajas=None):
        self.zona, self.f, self.dur, self.bucle = zona, f, dur, bucle
        self.cajas = cajas or [zona]  # lo que de verdad tapa: de un recuadro, solo sus bordes
        self.t0 = 0.0

    def viva(self, t):
        return t >= self.t0 and (self.bucle or t < self.t0 + self.dur)

    def pintar(self, p, t):
        if t >= self.t0:
            k = min(1.0, (t - self.t0) / self.dur) if self.dur else 1.0
            p.save()
            try:
                self.f(p, k, max(0.0, t - self.t0 - self.dur) if self.bucle else 0.0)
            finally:
                p.restore()


def bordes(z, g=12):
    return [QRectF(z.left(), z.top(), z.width(), g), QRectF(z.left(), z.bottom() - g, z.width(), g),
            QRectF(z.left(), z.top(), g, z.height()), QRectF(z.right() - g, z.top(), g, z.height())]


class Dibujos:
    """Entiende el lenguaje y pinta. Sin ventana, para poder probarlo en una imagen."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.evitar = []  # la mascota y su pastilla: ahí no van letreros
        self.lleno = None
        self.limpiar()

    def limpiar(self):
        self.piezas, self.hoja, self.libre = [], None, 0.0
        self.letreros, self.blancos, self.figuras = [], [], []

    def mirar(self, bgr):
        """Dónde hay contenido en la pantalla, para no taparlo con letreros. Una celda por cada 8 píxeles."""
        g = cv2.cvtColor(bgr[::2, ::2], cv2.COLOR_BGR2GRAY)
        e = cv2.max(cv2.absdiff(g, np.roll(g, 1, 1)), cv2.absdiff(g, np.roll(g, 1, 0)))
        e = (e > 24).astype(np.float32)
        self.lleno = cv2.resize(e, (max(1, self.w // 8), max(1, self.h // 8)), interpolation=cv2.INTER_AREA)

    def _carga(self, r):
        if self.lleno is None:
            return 0.0
        q = self.lleno[max(0, int(r.top() // 8)):int(r.bottom() // 8) + 1, max(0, int(r.left() // 8)):int(r.right() // 8) + 1]
        return float(q.mean()) if q.size else 0.0

    def linea(self, l, escala=1.0, ahora=None):
        ahora = time.monotonic() if ahora is None else ahora
        op, v, txt, c, anim = dibujo.partir(l)
        if op == "clear":
            return self.limpiar()
        if op == "hoja" and txt == "fin":
            self.hoja = None
            return
        if len(self.piezas) >= MAXIMO:
            return
        if op in dibujo.CAMINOS:
            zs = self._figura(op, v[0] * escala, txt, c, escala)
        else:
            j = 1 if op == "step" else 0  # el número del paso no es una coordenada
            o = self.hoja.topLeft() if self.hoja and op != "hoja" else QPointF(0, 0)
            xy = [q * escala + (o.y() if i % 2 else o.x()) for i, q in enumerate(v[j:])]
            if op == "txt":
                xy[2] = v[2] * escala
            zs = getattr(self, "_" + op)(v[:j] + xy, txt, c, anim)
        for z in zs:
            # En la hoja todo se va trazando; fuera de ella, solo si se pidió animación.
            if not (self.hoja or anim or op == "ghost"):
                z.dur = 0.0
            z.t0 = max(ahora, self.libre)
            self.libre = z.t0 + z.dur * .85
            self.piezas.append(z)

    # -- letreros
    def _cabe(self, x, y, a, al):
        return QPointF(min(max(6, x), max(6, self.w - a - 6)), min(max(6, y), max(6, self.h - al - 6)))

    def _sitio(self, z, txt):
        """Prueba lugares alrededor del objetivo y se queda con el que menos tapa."""
        a, al = ancho(txt) + 26, LETRA * 1.9
        X, Y = z.center().x() - a / 2, z.center().y() - al / 2
        ab, ar, de, iz = z.bottom() + 8, z.top() - al - 8, z.right() + 10, z.left() - a - 10
        mejor = None
        for i, (x, y) in enumerate(((z.left(), ab), (z.left(), ar), (de, Y), (iz, Y), (X, ab), (X, ar), (z.right() - a, ab),
                                    (z.right() - a, ar), (de, ab), (iz, ab), (z.left(), ab + 40), (z.left(), ar - 40))):
            r = QRectF(x, y, a, al)
            fuera = x < 4 or y < 4 or r.right() > self.w - 4 or r.bottom() > self.h - 4

            def tapa(q):
                i = r & q
                return i.width() * i.height() / (a * al) if i.isValid() else 0
            c = (i * .02 + 9 * fuera + 6 * sum(map(tapa, self.letreros + self.evitar)) + 3 * sum(map(tapa, self.blancos))
                 + 3 * self._carga(r))
            if mejor is None or c < mejor[0]:
                mejor = c, x, y
        return self._cabe(mejor[1], mejor[2], a, al)

    def _letrero(self, q, txt, fondo=TINTA, letra=BLANCO, px=LETRA):
        r = QRectF(q.x(), q.y(), ancho(txt, px) + 26, px * 1.9)
        self.letreros.append(r)

        def f(p, k, t):
            p.setOpacity(min(1, k * 2))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(tono(fondo))
            p.drawRoundedRect(r, 10, 10)
            p.setFont(fuente(px))
            p.setPen(tono(letra))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, txt)
        return Pieza(r.adjusted(-2, -2, 2, 2), f, .22)

    def _note(self, v, txt, c, anim):
        a, al = ancho(txt) + 26, LETRA * 1.9
        r = QRectF(self._cabe(*v, a, al), QPointF(0, 0))
        r.setSize(QRectF(0, 0, a, al).size())
        if any(r.intersects(q) for q in self.letreros):
            return [self._letrero(self._sitio(r, txt), txt)]
        return [self._letrero(r.topLeft(), txt)]

    # -- señalar
    def _marca(self, z, trazo, txt, c, anim, cajas):
        c, cen = c or ACENTO, z.center()

        def f(p, k, t):
            if t and anim == "pulse":
                e = (math.sin(t * 5) + 1) / 2
                p.translate(cen)
                p.scale(1 + e * .025, 1 + e * .025)
                p.translate(-cen)
            trazo.pintar(p, tono(c), sale(k))
        self.blancos.append(z)
        zs = [Pieza(z.adjusted(-14, -14, 14, 14), f, .5, anim == "pulse", cajas)]
        return zs + ([self._letrero(self._sitio(z, txt), txt)] if txt else [])

    def _box(self, v, txt, c, anim):
        z = rect(*v).adjusted(-6, -6, 6, 6)
        return self._marca(z, Trazo(a_mano(z)), txt, c, anim, bordes(z.adjusted(-8, -8, 8, 8), 18))

    def _circle(self, v, txt, c, anim):
        z = rect(*v)
        z.adjust(-z.width() * .12 - 5, -z.height() * .18 - 5, z.width() * .12 + 5, z.height() * .18 + 5)
        return self._marca(z, Trazo(vuelta(z)), txt, c, anim, None)

    def _under(self, v, txt, c, anim):
        z = rect(*v)
        x1, x2, y, m = z.left(), z.right(), z.bottom(), z.center().x()
        P = QPainterPath(QPointF(x1, y + 5))
        P.quadTo(m, y + 1, x2, y + 4)
        P.quadTo(m, y + 7, x1 + z.width() * .12, y + 11)
        return self._marca(QRectF(x1, y, z.width(), 14), Trazo(P, 4), txt, c, anim, None)

    def _mark(self, v, txt, c, anim):
        z = rect(*v).adjusted(-4, -2, 4, 2)
        c = c or COLORES["amarillo"]

        def f(p, k, t):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(tono(c, .38))
            p.drawRoundedRect(QRectF(z.left(), z.top(), z.width() * sale(k), z.height()), 5, 5)
        self.blancos.append(z)
        return [Pieza(z, f, .45)] + ([self._letrero(self._sitio(z, txt), txt)] if txt else [])

    def _spot(self, v, txt, c, anim):
        z, todo = rect(*v).adjusted(-8, -8, 8, 8), QRectF(0, 0, self.w, self.h)

        def f(p, k, t):
            P, e = QPainterPath(), (1 - sale(k)) * 60
            P.addRect(todo)
            P.addRoundedRect(z.adjusted(-e, -e, e, e), 12, 12)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(10, 10, 14, int(150 * sale(k))))
            p.drawPath(P)
        self.blancos.append(z)
        return [Pieza(todo, f, .35)] + ([self._letrero(self._sitio(z, txt), txt)] if txt else [])

    def _arrow(self, v, txt, c, anim):
        x1, y1, x2, y2 = v
        P, b = curva(*v), QPointF(x2, y2)
        q = P.pointAtPercent(.9)
        a, largo = math.atan2(b.y() - q.y(), b.x() - q.x()), math.hypot(x2 - x1, y2 - y1)
        L, c = min(24, 10 + largo * .12), c or ACENTO
        punta = QPainterPath(b + QPointF(math.cos(a + 2.6), math.sin(a + 2.6)) * L)
        punta.lineTo(b)
        punta.lineTo(b + QPointF(math.cos(a - 2.6), math.sin(a - 2.6)) * L)
        asta, punta, u = Trazo(P, 5), Trazo(punta, 5, .5), QPointF(math.cos(a), math.sin(a))

        def f(p, k, t):
            if t and anim == "bounce":
                p.translate(u * (-7 * (1 - abs(math.cos(t * 4)))))
            asta.pintar(p, tono(c), min(1, sale(k) * 1.15))
            if k > .75:
                punta.pintar(p, tono(c), (k - .75) * 4)
            if t and anim == "flow":
                for i in range(3):
                    m = (t * .55 + i / 3) % 1
                    p.setBrush(tono(BLANCO, math.sin(m * math.pi)))
                    p.drawEllipse(P.pointAtPercent(m), 2.6, 2.6)
        self.blancos.append(QRectF(x2 - 20, y2 - 20, 40, 40))
        zs = [Pieza(P.boundingRect().adjusted(-28, -28, 28, 28), f, min(.8, .25 + largo / 1500), anim in ("flow", "bounce"))]
        if txt and self.hoja:  # en un diagrama, el texto va sobre la flecha
            m, w = P.pointAtPercent(.5), ancho(txt, 15) + 26
            ocupado = self.letreros + [q.boundingRect() for q, _ in self.figuras if q.boundingRect().width() < self.hoja.width() * .8]
            r = min((QRectF(m.x() - w / 2 + dx, m.y() - 14 + dy, w, 28.5) for dy in (0, -26, 26, -48, 48) for dx in (0, -50, 50)),
                    key=lambda r: sum((r & o).width() * (r & o).height() for o in ocupado if r.intersects(o)))
            zs.append(self._letrero(r.topLeft(), txt, BLANCO, TINTA, 15))
        elif txt:
            zs.append(self._letrero(self._sitio(QRectF(x1 - 6, y1 - 6, 12, 12), txt), txt))
        return zs

    def _step(self, v, txt, c, anim):
        """Recuadro, número y letrero. El número va en una esquina, por fuera, para no tapar el control."""
        n, z = v[0], rect(*v[1:]).adjusted(-5, -5, 5, 5)
        zs = self._box(v[1:], "", c, anim)
        c = c or ACENTO

        def costo(q):
            r = QRectF(q[0] - 17, q[1] - 17, 34, 34)
            return 9 * (not QRectF(0, 0, self.w, self.h).contains(r)) + self._carga(r) + sum(r.intersects(o) for o in self.letreros + self.evitar)
        x, y = min([(a, b) for b in (z.top() - 9, z.bottom() + 9) for a in (z.left() - 9, z.right() + 9)], key=costo)
        x, y = min(max(18, x), self.w - 18), min(max(18, y), self.h - 18)
        r = QRectF(x - 17, y - 17, 34, 34)
        self.blancos.append(r)

        def f(p, k, t):
            p.translate(x, y)
            p.scale(max(.01, sale(k)), max(.01, sale(k)))
            p.setPen(QPen(tono(BLANCO), 2.5))
            p.setBrush(tono(c))
            p.drawEllipse(QPointF(0, 0), 15, 15)
            p.setFont(fuente(16, 700))
            p.drawText(QRectF(-17, -17, 34, 34), Qt.AlignmentFlag.AlignCenter, f"{n:g}")
        zs.append(Pieza(r, f, .25))
        return zs + ([self._letrero(self._sitio(z | r, txt), txt)] if txt else [])

    def _key(self, v, txt, c, anim):
        ks = [{"enter": "↵ Enter", "space": "Espacio"}.get(q.lower(), q.capitalize()) for q in txt.split("+") if q] or [txt]
        an = [max(40.0, ancho(q) + 26) for q in ks]
        total = sum(an) + 24 * (len(ks) - 1)
        q, c = self._cabe(*v, total, 46), c or ACENTO

        def f(p, k, t):
            x, y = q.x(), q.y()
            p.setOpacity(min(1, k * 2))
            for i, (txt, w) in enumerate(zip(ks, an)):
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(tono("#a1a1aa"))
                p.drawRoundedRect(QRectF(x, y + 4, w, 40), 9, 9)
                p.setPen(QPen(tono("#d4d4d8"), 1))
                p.setBrush(tono("#fafafa"))
                p.drawRoundedRect(QRectF(x, y, w, 40), 9, 9)
                p.setPen(tono(TINTA))
                p.setFont(fuente(LETRA))
                p.drawText(QRectF(x, y, w, 40), Qt.AlignmentFlag.AlignCenter, txt)
                x += w
                if i < len(ks) - 1:
                    p.setPen(tono(c))
                    p.setFont(fuente(20, 700))
                    p.drawText(QRectF(x, y, 24, 40), Qt.AlignmentFlag.AlignCenter, "+")
                    x += 24
        r = QRectF(q.x(), q.y(), total, 46)
        self.letreros.append(r)
        return [Pieza(r.adjusted(-2, -2, 2, 2), f, .25)]

    FLECHA = "M0 0 L0 21 L5 16.5 L8.5 24 L12 22.4 L8.6 15.2 L15.5 15 Z"

    def _ghost(self, v, txt, c, anim):
        P, M, c = curva(*v, comba=.12), svg(self.FLECHA), c or ACENTO

        def f(p, k, t):
            w, ciclo = P.pointAtPercent(k * k * (3 - 2 * k)), t % 2.6
            if t and ciclo < .6:
                p.setPen(QPen(tono(c, 1 - ciclo / .6), 3))
                p.drawEllipse(w, 6 + 40 * ciclo, 6 + 40 * ciclo)
            p.translate(w)
            s = 1.35 * (.88 if t and ciclo < .15 else 1)
            p.scale(s, s)
            p.setPen(QPen(tono(BLANCO), 1.8))
            p.setBrush(tono(TINTA))
            p.drawPath(M)
        zs = [Pieza(P.boundingRect().adjusted(-36, -36, 40, 44), f, .9, True)]
        return zs + ([self._letrero(self._sitio(QRectF(v[2] - 10, v[3] - 10, 40, 44), txt), txt)] if txt else [])

    # -- ilustrar
    def _hoja(self, v, txt, c, anim):
        x, y, w, h = v
        w, h = max(40.0, min(w, self.w)), max(40.0, min(h, self.h))
        z = self.hoja = QRectF(min(max(0, x), self.w - w), min(max(0, y), self.h - h), w, h)
        self.figuras = []

        def f(p, k, t):
            p.setOpacity(min(1, k * 1.6))
            p.setPen(QPen(QColor(0, 0, 0, 40), 1))
            p.setBrush(tono(c or PAPEL))
            p.drawRoundedRect(z, 16, 16)
        return [Pieza(z.adjusted(-2, -2, 2, 2), f, .25)]

    def _figura(self, op, g, camino, c, escala):
        P = QTransform.fromTranslate(*((self.hoja.x(), self.hoja.y()) if self.hoja else (0, 0))).scale(escala, escala).map(svg(camino))
        P.setFillRule(Qt.FillRule.WindingFill)
        if op == "shade":
            if not self.figuras:
                return []
            relleno = P.intersected(self.figuras[-1][0])
        else:
            relleno = P
        if op == "shape":
            self.figuras.append((P, c))
            if self.hoja and not self.hoja.adjusted(6, 6, -6, -6).contains(P.boundingRect()):  # ni las esquinas se salen del papel
                papel = QPainterPath()
                papel.addRoundedRect(self.hoja, 16, 16)
                relleno = P.intersected(papel)
        tr = Trazo(P, g, .7) if op != "shade" and g else None
        papel = self.hoja
        tinta = tono(c if op == "pen" else TINTA)

        def f(p, k, t):
            if papel:
                p.setClipRect(papel, Qt.ClipOperation.IntersectClip)
            if op != "pen":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(tono(c, sale((k - .45) / .55 if tr else k)))
                p.drawPath(relleno)
            if tr:
                tr.pintar(p, tinta, sale(k / .7 if op == "shape" else k))
        return [Pieza(P.boundingRect().adjusted(-g - 3, -g - 3, g + 3, g + 3), f, min(.8, .14 + tr.largo / 1600) if tr else .2)]

    def _txt(self, v, txt, c, anim):
        x, y, px = v
        px = max(11, min(200, px))
        a = ancho(txt, px)
        if self.hoja and a > self.hoja.width() - 16:
            px *= (self.hoja.width() - 16) / a
            a = ancho(txt, px)
        if self.hoja:
            x = min(max(self.hoja.left() + a / 2 + 8, x), self.hoja.right() - a / 2 - 8)
        r = QRectF(x - a / 2 - 4, y - px * 1.2, a + 8, px * 1.7)
        self.letreros.append(QRectF(x - a / 2, y - px, a, px * 1.3))
        # Si el color pedido no se lee sobre lo que hay debajo, se usa blanco o negro. Si cae a caballo
        # entre un fondo claro y uno oscuro, lleva placa.
        debajo = [QColor(next((k for P, k in reversed(self.figuras) if P.contains(QPointF(x + d, y - px * .35))), PAPEL)).lightnessF()
                  for d in (-a / 2, 0, a / 2)]
        c, placa = c or TINTA, max(debajo) - min(debajo) > .35
        if placa or abs(QColor(c).lightnessF() - debajo[1]) < .35:
            c = BLANCO if placa or debajo[1] < .5 else TINTA

        def f(p, k, t):
            p.setClipRect(QRectF(r.left(), r.top(), r.width() * k, r.height()), Qt.ClipOperation.IntersectClip)
            if placa:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(tono(TINTA))
                p.drawRoundedRect(r, 8, 8)
            p.setFont(fuente(px))
            p.setPen(tono(c))
            p.drawText(QPointF(x - a / 2, y), txt)
        return [Pieza(r, f, min(.5, .1 + len(txt) * .018))]

    # -- pintar
    def pintar(self, p, t, region=None):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for q in list(self.piezas):
            if region is None or region.intersects(q.zona.toAlignedRect()):
                try:
                    q.pintar(p, t)
                except Exception as e:
                    print(f"dibujo quitado: {e}", file=sys.stderr)
                    self.piezas.remove(q)


class Lienzo(QWidget):
    """La ventana transparente. `al_mover` avisa qué zonas están cambiando por culpa nuestra."""

    def __init__(self, banderas, al_mover=lambda: None):
        super().__init__(None, banderas | Qt.WindowType.X11BypassWindowManagerHint
                         | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        g = QApplication.primaryScreen().geometry()
        self.setGeometry(g)
        self.d, self.al_mover = Dibujos(g.width(), g.height()), al_mover
        self.cajas, self._recientes, self._foto = [], [], None
        self.reloj = QTimer(self, interval=16, timeout=self._tic)
        self.reloj.setTimerType(Qt.TimerType.PreciseTimer)

    @property
    def vacio(self):
        return not self.d.piezas

    def agregar(self, linea, escala=1.0, foto=None):
        t = time.monotonic()
        if linea.strip() == "clear":
            return self.limpiar()
        if foto is not None and foto is not self._foto:
            self._foto = foto
            self.d.mirar(foto)
        n = len(self.d.piezas)
        try:
            self.d.linea(linea, escala / self.devicePixelRatioF(), t)
        except Exception as e:  # en Qt una excepción aquí cierra el programa: se pierde el trazo, no la sesión
            print(f"dibujo saltado: {e}", file=sys.stderr)
        for q in self.d.piezas[n:]:
            self._recientes += [(c, max(t, q.t0), q.t0 + q.dur + ASOMO) for c in q.cajas]
        self._zonas(t)  # antes de pintar: el video no debe tomarlo por una reacción de la app
        if not self.vacio:
            self.show()
            self.reloj.start()
            self.update()

    def limpiar(self):
        if self.vacio:
            return
        t = time.monotonic()
        self._recientes = [(c, t, t + ASOMO) for q in self.d.piezas for c in q.cajas]
        self.d.limpiar()
        self._zonas(t)
        self.hide()
        self.reloj.start()

    def _zonas(self, t):
        self._recientes = [r for r in self._recientes if t < r[2]]
        k, o = self.devicePixelRatioF(), self.geometry().topLeft()
        cajas = [c for c, ini, _ in self._recientes if t >= ini - .05]
        cajas += [c for q in self.d.piezas if q.bucle for c in q.cajas]
        cajas = [tuple(int(n * k) for n in (c.left() + o.x(), c.top() + o.y(), c.right() + o.x() + 1, c.bottom() + o.y() + 1))
                 for c in cajas]
        if cajas != self.cajas:
            self.cajas = cajas
            self.al_mover()

    def _tic(self):
        t, reg = time.monotonic(), QRegion()
        for q in self.d.piezas:
            # un cuadro de más al terminar, para que quede completo
            if q.viva(t) or q.t0 <= t < q.t0 + q.dur + .06:
                reg += QRegion(q.zona.toAlignedRect())
        self._zonas(t)
        if not reg.isEmpty():
            self.update(reg)
        elif not self._recientes and t > self.d.libre + .1:
            self.reloj.stop()
            return
        # 60 cuadros mientras algo se traza; una animación en bucle se ve igual con 30
        self.reloj.setInterval(16 if t < self.d.libre + .1 else 33)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setClipRegion(e.region())
        self.d.pintar(p, time.monotonic(), e.region())
