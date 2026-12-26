"""La mascota en pixel art, dibujada por código: cuadro(estado, t) -> imagen RGBA.

Es un paracaídas con cara: la campana mira, piensa y se desinfla; de sus cuerdas cuelga una caja que toca la pastilla.
Para usar otra, crea mascota_local.py con los mismos nombres (git la ignora).

Una celda = un píxel del dibujo; el panel la amplía sin suavizar.
"""
import math

import numpy as np

AN, AL = 34, 32  # lienzo en celdas; la caja toca la última fila
BX, BY = 6, 12  # esquina de la campana (22 x 9); debajo, 7 filas de cuerdas y 4 de carga
PIEL, SOMBRA, NEGRO, BLANCO = (56, 163, 152), (24, 112, 106), (20, 20, 22), (255, 255, 255)
CREMA, LAPIZ, GRIS = (250, 243, 230), (232, 176, 60), (110, 110, 118)
ROJO, AZUL, VERDE = (200, 40, 40), (66, 133, 244), (52, 168, 83)

ACENTO, BOTON = "#2a9d8f", "#0f766e"  # trazos y botón principal de la interfaz
ESTADOS = ("listo", "oyendo", "pensando", "mirando", "escribiendo", "clic", "moviendo",
           "reflejo", "dibujando", "preguntando", "hecho", "frenado", "dormido")
CAMPANA = (6, 4, 2, 1, 0, 0, 0, 0)  # cuánto se mete cada fila por lado; debajo va el borde ondulado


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

    def cuerpo(self, dx=0, dy=0, ojos="si", mira=(0, 0), caja=0, vuelo=0, carga="caja"):
        """dy baja la campana (se desinfla), dx la ladea, caja corre la carga a un lado y vuelo la despega del suelo."""
        x, y = BX + dx, BY + dy - vuelo
        cx, cy = 14 + caja, AL - 4 - vuelo  # esquina de la carga (6 x 4)
        n = max(1, cy - (y + 9))
        for hx, bx in ((0, 2), (5, 2), (16, 3), (21, 3)):  # cuerdas: del borde de la campana a un solo punto
            for i in range(n):
                self.r(x + hx + (cx + bx - x - hx) * (i + 1) / n, y + 9 + i, 1, 1, GRIS)
        if carga == "caja":
            self.r(cx, cy, 6, 4, NEGRO)  # borde oscuro y fondo claro: se ve sobre apps claras y oscuras
            self.r(cx + 1, cy + 1, 4, 2, CREMA)
        elif carga == "lapiz":  # cuelga de punta
            self.r(cx + 1, cy - 2, 3, 4, LAPIZ)
            self.r(cx + 1, cy - 3, 3, 1, ROJO)
            self.r(cx + 1, cy + 2, 3, 1, CREMA)
            self.r(cx + 2, cy + 3, 1, 1, NEGRO)
        for i, corte in enumerate(CAMPANA):
            self.r(x + corte, y + i, 22 - 2 * corte, 1, PIEL)
        self.r(x, y + 7, 22, 1, SOMBRA)
        for hx in (1, 6, 12, 17):  # borde ondulado: cuatro gajos
            self.r(x + hx, y + 8, 4, 1, SOMBRA)
        for ex in (4, 14):
            if ojos:
                self.r(x + ex, y + 2, 4, 4, BLANCO)
            if ojos == "si":
                self.r(x + ex + 1 + mira[0], y + 3 + mira[1], 2, 2, NEGRO)
            elif ojos == "no":
                self.r(x + ex, y + 2, 4, 4, PIEL)
                self.r(x + ex, y + 4, 4, 1, NEGRO)
            elif ojos == "feliz":
                self.r(x + ex, y + 2, 4, 4, PIEL)
                self.r(x + ex + 1, y + 3, 2, 1, NEGRO)
                self.r(x + ex, y + 4, 1, 1, NEGRO)
                self.r(x + ex + 3, y + 4, 1, 1, NEGRO)
        return x, y, cx, cy


def _paso(t, dur, n):
    return int(t / dur) % n


def cuadro(estado, t):
    """t = segundos desde que empezó el estado."""
    c = _Lienzo()
    resp = _paso(t, 0.7, 2)  # la campana se infla y se desinfla
    ojo = "no" if t % 3.1 > 2.98 else "si"
    if estado == "listo":
        c.cuerpo(dy=resp, ojos=ojo, mira=((0, 1, 1, 0, -1, -1)[_paso(t, 1.3, 6)], 0))
    elif estado == "oyendo":
        x, y, *_ = c.cuerpo(dy=resp, ojos=ojo, mira=(0, -1))
        c.dib(x - 2, y - 1, ["       ############       ", "     ###          ###     ", "   ###              ###   ", "  ##                  ##  "],
              {"#": NEGRO})  # audífonos: la diadema sigue la campana
        for ox in (-2, 21):
            c.r(x + ox, y + 3, 3, 5, NEGRO)
            c.r(x + ox + 1, y + 4, 1, 3, GRIS)
        for i in range(2):  # ondas de sonido a los lados
            h = 2 + 2 * abs(math.sin(t * 7 + i * 1.1)) * (2 - i)
            for px in (x - 4 - i * 2, x + 25 + i * 2):
                c.r(px, y + 4 - h / 2, 1, h, SOMBRA)
    elif estado == "pensando":
        f = _paso(t, 0.45, 4)
        x, y, *_ = c.cuerpo(dx=(0, 1, 0, -1)[f], caja=(0, -1, 0, 1)[f], ojos=ojo, mira=(1, -1))
        n = _paso(t, 0.16, 4)
        for i in range(min(n + 1, 3)):
            c.r(x + 7 + i * 4, y - 5 - (i == n), 2, 2, SOMBRA)
    elif estado == "mirando":
        k = _paso(t, 0.12, 8)
        x, y, cx, cy = c.cuerpo(dy=resp, ojos=ojo, mira=((-1, 0, 1, 1)[k % 4], 1), carga="")
        c.r(cx - 4, cy - 2, 14, 6, NEGRO)  # una hoja: va leyendo renglón por renglón
        c.r(cx - 3, cy - 1, 12, 4, CREMA)
        for j in range(2):
            c.r(cx - 2, cy + j * 2, 10 if j < k // 4 else (2 + k % 4 * 3 if j == k // 4 else 0), 1, PIEL)
    elif estado == "escribiendo":
        k = _paso(t, 0.05, 24)
        x, y, cx, cy = c.cuerpo(dy=1 + k // 3 % 2, ojos=ojo, mira=(k % 8 // 3 - 1, 1), carga="")
        c.r(cx - 4, cy, 14, 4, NEGRO)  # teclado
        for i in range(6):
            for j in range(2):
                c.r(cx - 3 + i * 2 + j, cy + 1 + j, 1, 1, LAPIZ if i + j * 6 == k % 12 else CREMA)
    elif estado == "clic":
        f = min(int(t / 0.06), 5)
        x, y, *_ = c.cuerpo(dy=(0, 2, 4, 2, 0, 0)[f], mira=(1, 0), ojos=ojo)
        fx, fy = BX + 20, BY - 9 + (0, 2, 3, 1, 0, 0)[f]
        c.dib(fx, fy, ["#      ", "##     ", "#o#    ", "#oo#   ", "#ooo#  ", "#oooo# ", "#oo### ", "#oo#   ", "## o#  ", "    #  "],
              {"#": NEGRO, "o": BLANCO})
        if f in (2, 3, 4):
            for ax, ay in ((-3, -1), (-2, -3), (1, -4), (-4, 2)):
                c.r(fx + ax * (1 if f == 2 else 1.3), fy + ay * (1 if f == 2 else 1.3), 1, 1, LAPIZ)
    elif estado == "moviendo":
        f = _paso(t, 0.09, 8)  # planea: la campana va y la caja la sigue como un péndulo
        c.cuerpo(dx=(0, 1, 2, 1, 0, -1, -2, -1)[f], caja=(-2, -1, 0, 1, 2, 1, 0, -1)[f], vuelo=2, ojos=ojo,
                 mira=((1, 1, 1, 0, -1, -1, -1, 0)[f], 0))
    elif estado == "reflejo":
        f = _paso(t, 0.05, 4)
        x, y, *_ = c.cuerpo(dx=2, caja=-2, vuelo=1 + f // 2, ojos="")
        c.r(x + 2, y + 2, 18, 1, NEGRO)  # gafas oscuras
        for ox in (3, 13):
            c.r(x + ox, y + 2, 6, 4, NEGRO)
            c.r(x + ox + 1 + f % 3, y + 3, 1, 1, BLANCO)
        for i, ly in enumerate((y + 2, y + 7, y + 13)):
            c.r(x - 8 + (f + i) % 4, ly, 5 - i % 2, 1, SOMBRA)
    elif estado == "dibujando":
        f = min(int(t / 0.14) % 8, 5)  # traza de izquierda a derecha, se queda un momento y vuelve a empezar
        k = (-4, -2, 0, 2, 4, 5)[f]
        x, y, cx, cy = c.cuerpo(dy=resp, dx=k // 3, caja=k, ojos=ojo, mira=((-1, -1, 0, 1, 1, 1)[f], 1), carga="lapiz")
        c.r(10, AL - 1, cx + 2 - 10, 1, SOMBRA)  # el trazo que va dejando
    elif estado == "preguntando":
        f = _paso(t, 0.18, 4)
        x, y, *_ = c.cuerpo(dy=resp, dx=(0, 1, 0, -1)[f] if t < 0.72 else 0, ojos=ojo, mira=(0, -1))
        c.dib(x + 8, y - 10 - f % 2, [" #### ", "##  ##", "    ##", "  ### ", "  ##  ", "      ", "  ##  "], {"#": AZUL})
    elif estado == "hecho":
        if t < 1.3:
            s = round(5 * abs(math.sin(t * 2 * math.pi / 0.9)))
            c.cuerpo(ojos="feliz", vuelo=s)
            for i in range(12):
                col = (LAPIZ, AZUL, VERDE, PIEL)[i % 4]
                c.r(2 + i * 2.7, (i * 5 % 9) + t * 15 - 3, 1, 2 if i % 2 else 1, col)
        else:
            c.cuerpo(dy=resp, ojos="feliz")
    elif estado == "frenado":
        x, y, *_ = c.cuerpo(dy=3 if t > 0.12 else 1, ojos=ojo, mira=(1, 0))
        c.r(BX + 23, BY - 1, 1, AL - BY + 1, GRIS)
        c.dib(BX + 19, BY - 10, ["  #####  ", " ####### ", "#########", "#ooooooo#", "#ooooooo#", "#########", " ####### ", "  #####  "],
              {"#": ROJO, "o": BLANCO})
    elif estado == "dormido":
        x, y, *_ = c.cuerpo(dy=5 + _paso(t, 1.2, 2), ojos="no")
        for i in range(2):
            f = (t * 0.5 + i * 0.5) % 1
            if f < 0.85:
                c.dib(x + 18 + f * 4, y - 3 - f * 10, ["###", " # ", "###"] if i else ["####", "  # ", " #  ", "####"], {"#": GRIS})
    return c.a
