"""La mascota en pixel art, dibujada por código: cuadro(estado, t) -> imagen RGBA.

Para usar otra, crea mascota_local.py con los mismos nombres (git la ignora).

Una celda = un píxel del dibujo; el panel la amplía sin suavizar.
"""
import math

import numpy as np

AN, AL = 34, 32  # lienzo en celdas; los pies tocan la última fila
BX, BY = 9, 16  # esquina del cuerpo (16 x 12)
PIEL, SOMBRA, NEGRO, BLANCO = (56, 163, 152), (24, 112, 106), (20, 20, 22), (255, 255, 255)
CREMA, LAPIZ, MORADO, LILA = (250, 243, 230), (232, 176, 60), (98, 64, 170), (150, 118, 214)
ROJO, AZUL, VERDE, GRIS = (200, 40, 40), (66, 133, 244), (52, 168, 83), (110, 110, 118)

ACENTO, BOTON = "#2a9d8f", "#0f766e"  # trazos y botón principal de la interfaz
ESTADOS = ("listo", "oyendo", "pensando", "mirando", "escribiendo", "clic", "moviendo",
           "reflejo", "dibujando", "preguntando", "hecho", "frenado", "dormido")


class _Lienzo:
    def __init__(self):
        self.a = np.zeros((AL, AN, 4), np.uint8)

    def r(self, x, y, w, h, c):
        x, y, w, h = round(x), round(y), round(w), round(h)
        if w > 0 and h > 0:
            self.a[max(0, y):max(0, y + h), max(0, x):max(0, x + w)] = (*c, 255)

    def dib(self, x, y, filas, colores):
        x, y = round(x), round(y)  # una sola vez, o el dibujo se deforma al moverse
        for j, f in enumerate(filas):
            for i, q in enumerate(f):
                if q in colores:
                    self.r(x + i, y + j, 1, 1, colores[q])

    def cuerpo(self, dx=0, dy=0, ojos="si", mira=(0, 0), izq=0, der=0, pies=(0, 0, 0, 0), salto=0):
        """dy agacha (encoge las patas), salto despega del suelo, izq/der suben los brazos."""
        x, y = BX + dx, BY + dy - salto
        for lx, p in zip((2, 10), (pies[0], pies[1] or pies[3])):  # dos botas
            self.r(x + lx + 1, y + 11, 3, 4 - dy - p, SOMBRA)
            self.r(x + lx, y + 14 - dy - p, 5, 2, NEGRO)
        for i, corte in enumerate((5, 3, 2, 1, 1, 0, 0, 0, 0, 1, 2, 4)):  # cuerpo de gota
            self.r(x + corte, y + i, 16 - 2 * corte, 1, PIEL)
        self.r(x + 4, y + 7, 8, 4, CREMA)  # barriga
        self.r(x - 2, y + 6 - izq, 3, 3, SOMBRA)  # manoplas redondas
        self.r(x + 15, y + 6 - der, 3, 3, SOMBRA)
        for ex in (2, 12):
            if ojos:
                self.r(x + ex - 1, y + 2, 4, 4, BLANCO)
            if ojos == "si":
                self.r(x + ex + mira[0], y + 3 + mira[1], 2, 2, NEGRO)
            elif ojos == "no":
                self.r(x + ex + mira[0], y + 3, 2, 1, NEGRO)
            elif ojos == "feliz":
                self.r(x + ex, y + 2, 2, 1, NEGRO)
                self.r(x + ex - 1, y + 3, 1, 1, NEGRO)
                self.r(x + ex + 2, y + 3, 1, 1, NEGRO)
        return x, y


def _paso(t, dur, n):
    return int(t / dur) % n


def cuadro(estado, t):
    """t = segundos desde que empezó el estado."""
    c = _Lienzo()
    resp = _paso(t, 0.7, 2)  # respiración
    ojo = "no" if t % 3.1 > 2.98 else "si"
    if estado == "listo":
        c.cuerpo(dy=resp, ojos=ojo, mira=((0, 1, 1, 0, -1, -1)[_paso(t, 1.3, 6)], 0))
    elif estado == "oyendo":
        x, y = c.cuerpo(dy=resp, ojos=ojo, mira=(0, -1))
        c.r(x + 1, y - 2, 14, 2, NEGRO)  # audífonos
        for ox in (-2, 15):
            c.r(x + ox, y - 1, 3, 7, NEGRO)
            c.r(x + ox + 1, y + 1, 1, 3, GRIS)
        for i in range(3):  # ondas de sonido a los lados
            h = 2 + 2 * abs(math.sin(t * 7 + i * 1.1)) * (3 - i)
            for px in (x - 4 - i * 2, x + 19 + i * 2):
                c.r(px, y + 2 - h / 2, 1, h, SOMBRA)
    elif estado == "pensando":
        x, y = c.cuerpo(dx=(0, 1)[_paso(t, 0.45, 2)], ojos=ojo, mira=(1, -1), der=4)
        for i in range(1 + _paso(t, 0.16, 4)):
            if i < 3:
                c.r(x + 4 + i * 4, y - 5 - (i == _paso(t, 0.16, 4) - 1), 2, 2, SOMBRA)
    elif estado == "mirando":
        m = (-1, 0, 1, 0)[_paso(t, 0.14, 4)]
        x, y = c.cuerpo(dy=resp, ojos=ojo, mira=(m, 1))
        c.r(x - 1, y + 6, 18, 9, NEGRO)
        c.r(x, y + 7, 7, 7, CREMA)
        c.r(x + 9, y + 7, 7, 7, CREMA)
        for j in (0, 2, 4):
            c.r(x + 1, y + 8 + j, (5, 4, 3)[j // 2], 1, PIEL)
            c.r(x + 10, y + 8 + j, (4, 5, 3)[j // 2], 1, PIEL)
        hoja = _paso(t, 0.09, 12)  # pasa la página
        if hoja < 4:
            c.r(x + (9, 7, 4, 1)[hoja], y + 6, (6, 3, 4, 6)[hoja], 7, BLANCO)
    elif estado == "escribiendo":
        k = _paso(t, 0.05, 24)
        x, y = c.cuerpo(ojos=ojo, mira=(k % 8 // 3 - 1, 1), dy=k // 6 % 2)
        c.r(x, y + 6, 16, 9, NEGRO)
        c.r(x + 1, y + 7, 14, 7, CREMA)
        for j in range(3):
            c.r(x + 2, y + 8 + j * 2, max(0, min(10, (k - j * 8) * 1.4)), 1, PIEL)
        lx, ly = x + 3 + min(10, k % 8 * 1.4), y + 6 + k // 8 * 2
        for i in range(5):
            c.r(lx + i, ly - i + 1, 2, 1, LAPIZ if i else NEGRO)
    elif estado == "clic":
        f = min(int(t / 0.06), 5)
        x, y = c.cuerpo(dy=(0, 1, 2, 1, 0, 0)[f], mira=(1, 0), der=(1, 0, -1, 0, 1, 1)[f], ojos=ojo)
        fx, fy = x + 18, y - 5 + (0, 2, 3, 1, 0, 0)[f]
        c.dib(fx, fy, ["#      ", "##     ", "#o#    ", "#oo#   ", "#ooo#  ", "#oooo# ", "#oo### ", "#oo#   ", "## o#  ", "    #  "],
              {"#": NEGRO, "o": BLANCO})
        if f in (2, 3, 4):
            for ax, ay in ((-3, -1), (-2, -3), (1, -4), (-4, 2)):
                c.r(fx + ax * (1 if f == 2 else 1.3), fy + ay * (1 if f == 2 else 1.3), 1, 1, LAPIZ)
    elif estado == "moviendo":
        f = _paso(t, 0.09, 4)
        c.cuerpo(dx=(0, 1, 0, -1)[f], ojos=ojo, mira=(1, 0), pies=((0, 2, 0, 2), (0, 0, 0, 0), (2, 0, 2, 0), (0, 0, 0, 0))[f],
                 izq=f % 2, der=1 - f % 2)
    elif estado == "reflejo":
        f = _paso(t, 0.05, 4)
        x, y = c.cuerpo(dx=1, dy=f // 2, ojos="", pies=((0, 2, 0, 2), (2, 0, 2, 0))[f // 2])
        c.r(x, y + 1, 16, 1, NEGRO)
        for ox in (1, 9):
            c.r(x + ox, y + 1, 6, 4, NEGRO)
            c.r(x + ox + 1 + f % 3, y + 2, 1, 1, BLANCO)
        for i, ly in enumerate((y + 1, y + 6, y + 10)):
            c.r(x - 10 + (f + i) % 4, ly, 5 - i % 2, 1, SOMBRA)
    elif estado == "dibujando":
        f = _paso(t, 0.14, 6)
        x, y = c.cuerpo(dy=resp, ojos=ojo, mira=(1, 0), der=(2, 4, 5, 4, 2, 1)[f])
        c.r(x - 2, y - 1, 20, 2, MORADO)
        c.r(x + 1, y - 3, 14, 2, LILA)
        for j, (ox, w) in enumerate(((2, 12), (3, 10), (4, 8), (5, 6), (6, 5), (7, 4), (8, 3), (8, 2), (7, 2))):
            c.r(x + ox, y - 4 - j, w, 1, MORADO)
        c.r(x + 7, y - 6, 3, 1, LAPIZ)
        c.r(x + 8, y - 7, 1, 3, LAPIZ)
        vy = y + 3 - (2, 4, 5, 4, 2, 1)[f]
        c.r(x + 20, vy - 2, 1, 5, NEGRO)
        for i in range(3):
            if (f + i) % 3:
                c.r(x + 19 + i * 2, vy - 5 - (f + i * 2) % 4, 1, 1, LAPIZ)
    elif estado == "preguntando":
        f = _paso(t, 0.18, 4)
        x, y = c.cuerpo(dy=resp, ojos=ojo, der=(5, 7, 5, 6)[f])
        c.dib(x + 5, y - 10 - f % 2, [" #### ", "##  ##", "    ##", "  ### ", "  ##  ", "      ", "  ##  "], {"#": AZUL})
    elif estado == "hecho":
        if t < 1.3:
            s = round(5 * abs(math.sin(t * 2 * math.pi / 0.9)))
            c.cuerpo(ojos="feliz", izq=6, der=6, salto=s)
            for i in range(12):
                col = (LAPIZ, AZUL, VERDE, PIEL)[i % 4]
                c.r(2 + i * 2.7, (i * 5 % 9) + t * 15 - 3, 1, 2 if i % 2 else 1, col)
        else:
            c.cuerpo(dy=resp, ojos="feliz")
    elif estado == "frenado":
        x, y = c.cuerpo(dy=resp if t > 0.3 else 1, ojos=ojo, der=3)
        c.r(x + 19, y, 1, 12, GRIS)
        c.dib(x + 15, y - 9, ["  #####  ", " ####### ", "#########", "#ooooooo#", "#ooooooo#", "#########", " ####### ", "  #####  "],
              {"#": ROJO, "o": BLANCO})
    elif estado == "dormido":
        x, y = c.cuerpo(dy=3 + _paso(t, 1.2, 2) % 2, ojos="no", izq=-2, der=-2)
        for i in range(2):
            f = (t * 0.5 + i * 0.5) % 1
            if f < 0.85:
                c.dib(x + 14 + f * 4, y - 3 - f * 10, ["###", " # ", "###"] if i else ["####", "  # ", " #  ", "####"], {"#": GRIS})
    return c.a
