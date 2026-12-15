"""Ejecuta acciones y reflejos. El lenguaje es de una acción por línea para que
cada una se ejecute apenas Claude termina de escribirla, sin esperar el resto."""
import re
import threading
import time

import cv2
import numpy as np
from gi.repository import GLib

TECLAS = {"enter": 0xFF0D, "tab": 0xFF09, "esc": 0xFF1B, "backspace": 0xFF08, "delete": 0xFFFF,
          "up": 0xFF52, "down": 0xFF54, "left": 0xFF51, "right": 0xFF53, "home": 0xFF50,
          "end": 0xFF57, "pageup": 0xFF55, "pagedown": 0xFF56, "space": 0x20, "ctrl": 0xFFE3,
          "shift": 0xFFE1, "alt": 0xFFE9, "super": 0xFFEB, "menu": 0xFF67,
          **{f"f{i}": 0xFFBD + i for i in range(1, 13)}}


class Frenado(Exception):
    """El usuario frenó o tomó el control."""


class SesionCerrada(Exception):
    """GNOME cortó el acceso a la pantalla: no se puede seguir."""


def keysym(c):
    if c == "\n":
        return TECLAS["enter"]
    if c == "\t":
        return TECLAS["tab"]
    o = ord(c)
    return o if 0x20 <= o <= 0x7E or 0xA0 <= o <= 0xFF else 0x01000000 | o


class Reflejo:
    """Regla que Claude deja armada y que se revisa en cada fotograma del video."""

    def __init__(self, tipo, accion, caja, dato=None, veces=1, vence=15.0):
        self.tipo, self.accion, self.caja, self.dato = tipo, accion, caja, dato
        self.quedan, self.vence = veces, time.monotonic() + vence
        self.armado = time.monotonic()
        self.ultimo, self.t_ultimo, self.disparos = None, 0.0, 0
        self.visto = self.armado
        self.presente = False
        self.fin = threading.Event()

    ignorar = ()

    def buscar(self, fot):
        """Devuelve el punto (x, y) donde actuar, o None."""
        x1, y1, x2, y2 = self.caja
        if self.tipo == "cambio":
            c = fot.celdas[y1 // 16:-(-y2 // 16), x1 // 16:-(-x2 // 16)]
            return ((x1 + x2) / 2, (y1 + y2) / 2) if fot.t > self.armado and c.sum() >= 2 else None
        zona = fot.bgr[y1:y2, x1:x2]
        if self.tipo == "color":
            b = np.array(self.dato, int)
            m = cv2.inRange(zona, np.clip(b - 22, 0, 255).astype(np.uint8),
                            np.clip(b + 22, 0, 255).astype(np.uint8))
            for a1, b1, a2, b2 in self.ignorar:  # nunca perseguir a la mascota
                m[max(0, b1 - y1):max(0, b2 - y1), max(0, a1 - x1):max(0, a2 - x1)] = 0
            n, _, est, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
            if n < 2:
                return None
            i = 1 + int(est[1:, cv2.CC_STAT_AREA].argmax())
            if est[i, cv2.CC_STAT_AREA] < 60:
                return None
            return x1 + cen[i][0], y1 + cen[i][1]
        # imagen: el recorte que Claude señaló, buscado a media resolución
        h, w = self.dato.shape[:2]
        if zona.shape[0] < h or zona.shape[1] < w:
            return None
        r = cv2.matchTemplate(zona[::2, ::2], self.dato[::2, ::2], cv2.TM_CCOEFF_NORMED)
        _, v, _, (px, py) = cv2.minMaxLoc(r)
        return (x1 + px * 2 + w / 2, y1 + py * 2 + h / 2) if v > 0.9 else None


class Manos:
    def __init__(self, sesion, ojo, decir=print):
        self.s, self.ojo, self.decir = sesion, ojo, decir
        self.escala = 1.0  # píxeles de pantalla por píxel de la imagen que vio Claude
        self.alto_total = threading.Event()
        self.interrumpido = lambda: False  # el usuario cambió la orden a mitad de tarea
        self.t_accion = time.monotonic()  # inicio de la última acción, para asentar()
        self._candado = threading.RLock()  # un reflejo nunca parte en dos una acción

    # -- primitivas
    def _vivo(self):
        if self.alto_total.is_set():
            raise Frenado()
        if self.s.cerrada:
            raise SesionCerrada()

    def _pausa(self, seg):
        if self.alto_total.wait(seg):
            raise Frenado()

    # Mientras emitimos sin parar, nuestros eventos tapan los del usuario. Cada RAFAGA s se
    # deja un HUECO en silencio para que _guardia() pueda notar que tocó algo.
    RAFAGA, HUECO = 0.09, 0.045
    _hueco = 0.0

    def _respirar(self):
        ahora = time.monotonic()
        if ahora - self.s.ultima_entrada >= self.HUECO:
            self._hueco = ahora  # ya hubo silencio por su cuenta
        elif ahora - self._hueco > self.RAFAGA:
            self._pausa(self.HUECO)
            self._hueco = time.monotonic()

    def clic(self, x, y, boton="izq", veces=1):
        with self._candado:
            self._respirar()
            self._vivo()
            self.t_accion = time.monotonic()
            self.s.mover(x, y)
            with self.s.cerrojo:
                for _ in range(veces):
                    try:
                        self.s.boton(boton, True)
                    finally:
                        self.s.boton(boton, False)

    def arrastrar(self, pts):
        with self._candado:
            self._vivo()
            self.t_accion = time.monotonic()
            self.s.mover(*pts[0])
            self.s.boton("izq", True)
            try:
                for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                    n = max(4, int(max(abs(xb - xa), abs(yb - ya)) / 25))
                    for i in range(1, n + 1):
                        self.s.mover(xa + (xb - xa) * i / n, ya + (yb - ya) * i / n)
                        self._pausa(0.004)
                        self._respirar()
            finally:
                self.s.boton("izq", False)

    def combo(self, txt):
        with self._candado:
            self._respirar()
            self._vivo()
            self.t_accion = time.monotonic()
            partes = [p for p in re.split(r"\+(?=.)", txt.strip()) if p]
            ks = []
            for p in partes:
                k = TECLAS.get(p.lower())
                if k is None and len(p) != 1:
                    raise ValueError(f"tecla desconocida: {p}")
                ks.append(k or keysym(p.lower() if len(partes) > 1 else p))
            self.s.combinar(ks)

    # Lo que cualquier teclado latino produce con una sola tecla. El resto (tildes, ñ,
    # ^ ` ~, emojis) depende de la distribución activa y GNOME lo descarta en silencio.
    _SEGURO = re.compile(r"[A-Za-z0-9 .,;:_\-+/()=?!@#$%&*'\"<>\n\t]*")

    def escribir(self, txt):
        with self._candado:
            self.t_accion = time.monotonic()
            # Por tramos entre Tab y Enter: esos sí van como teclas, mueven el foco.
            for tramo in re.split(r"([\n\t])", txt):
                self._vivo()
                tecleable = self._SEGURO.fullmatch(tramo)
                if tecleable and len(tramo) <= 60:
                    self._teclear(tramo)
                    continue
                self._respirar()
                self._vivo()
                t = time.monotonic()
                # Se da por pegado cuando el video lo muestra: así el siguiente clic
                # no cambia el foco antes de que la app haya recibido el texto.
                if not self.s.pegar(tramo) or not self.ojo.esperar(
                        lambda: self.ojo.cambios_desde(t), 0.4):
                    raise ValueError("el campo no mostró el texto pegado; ¿tiene el foco?")

    def _teclear(self, txt):
        for c in txt:
            self._respirar()
            self._vivo()
            self.s.combinar([keysym(c)])
            self._pausa(0.002)

    # -- reflejos
    def armar(self, r):
        def vigia(fot):
            if r.fin.is_set():
                return
            if self.alto_total.is_set() or self.interrumpido() or time.monotonic() > r.vence:
                r.fin.set()
                return
            p = r.buscar(fot)
            r.presente = p is not None
            if p is None:
                return
            r.visto = time.monotonic()
            # No repetir sobre el mismo punto mientras la app no haya respondido, ni
            # perseguir el objetivo mientras su ventana se cierra con animación.
            if (r.ultimo and abs(p[0] - r.ultimo[0]) + abs(p[1] - r.ultimo[1]) < 16
                    and fot.t - r.t_ultimo < 0.9):
                return
            r.ultimo, r.t_ultimo = p, fot.t
            r.disparos += 1
            r.quedan -= 1
            try:
                if r.accion == "clic":
                    self.clic(*p)
                elif r.accion.startswith("k "):
                    self.combo(r.accion[2:])
            except (Frenado, SesionCerrada, PermissionError, GLib.Error):
                r.quedan = 0
            if r.quedan <= 0:
                r.fin.set()

        quitar = self.ojo.vigilar(vigia)
        if r.tipo != "cambio":
            vigia(self.ojo.actual)  # puede que ya esté en pantalla
        while not r.fin.wait(0.05):
            if self.alto_total.is_set() or self.interrumpido() or self.s.cerrada or time.monotonic() > r.vence:
                break
            # Ya actuó y el objetivo no volvió: devolver el control sin agotar el plazo.
            if r.tipo != "cambio" and r.disparos and not r.presente and time.monotonic() - r.visto > 1.2:
                break
        quitar()
        self._vivo()
        return r.disparos

    # -- lenguaje
    def ejecutar(self, linea):
        """Ejecuta una línea. Devuelve una nota para Claude, o None."""
        op, _, resto = linea.strip().partition(" ")
        e = self.escala

        def nums(n, txt=resto):
            v = [float(q) for q in re.findall(r"-?\d+(?:\.\d+)?", txt)]
            if len(v) < n:
                raise ValueError(f"faltan coordenadas en: {linea}")
            return v

        if op in ("c", "dc", "tc", "rc"):
            x, y = nums(2)[:2]
            self.clic(x * e, y * e, "der" if op == "rc" else "izq", {"dc": 2, "tc": 3}.get(op, 1))
        elif op == "m":
            x, y = nums(2)[:2]
            self._vivo()
            self.t_accion = time.monotonic()
            self.s.mover(x * e, y * e)
        elif op == "d":
            v = [q * e for q in nums(4)]
            self.arrastrar(list(zip(v[::2], v[1::2])))
        elif op == "s":
            x, y, p = nums(3)[:3]
            self._vivo()
            self.t_accion = time.monotonic()
            self.s.mover(x * e, y * e)
            self.s.rueda(max(-30, min(30, p)))
        elif op == "k":
            self.combo(resto)
        elif op == "t":
            self.escribir(resto.replace("\\n", "\n").replace("\\t", "\t"))
        elif op == "w":
            self._vivo()
            self.ojo.asentar(self.t_accion)
        elif op == "r":
            return self._reflejo(resto, e)
        else:
            raise ValueError(f"acción desconocida: {linea}")

    def _reflejo(self, txt, e):
        """r color #rrggbb x1 y1 x2 y2 [xN] [Ns]  |  r img x1 y1 x2 y2 …  |  r cambio x1 y1 x2 y2 -> k enter"""
        regla, _, acc = txt.partition("->")
        tipo, *p = regla.split()
        veces = next((int(q[1:]) for q in p if re.fullmatch(r"x\d+", q)), 1)
        vence = next((float(q[:-1]) for q in p if re.fullmatch(r"\d+s", q)), 15.0)
        v = [int(float(q) * e) for q in p if re.fullmatch(r"-?\d+(\.\d+)?", q)]
        an, al = self.s.ancho, self.s.alto
        dato, caja = None, (0, 0, an, al)
        if tipo in ("color", "cambio") and len(v) >= 4:
            caja = (max(0, v[0]), max(0, v[1]), min(an, v[2]), min(al, v[3]))
        if tipo == "color":
            h = next(q for q in p if q.startswith("#"))[1:]
            dato = (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))
        elif tipo == "img":
            if len(v) < 4:
                raise ValueError("r img necesita el recuadro del elemento")
            dato = self.ojo.actual.bgr[v[1]:v[3], v[0]:v[2]].copy()
        elif tipo != "cambio":
            raise ValueError(f"reflejo desconocido: {tipo}")
        r = Reflejo(tipo, acc.strip() or "clic", caja, dato, min(veces, 500), min(vence, 120))
        r.ignorar = self.ojo.ignorar
        n = self.armar(r)
        return f"reflejo {tipo}: {n} disparos" + ("" if r.quedan <= 0 else " (no volvió a aparecer)" if r.disparos else " (nunca apareció)")
