"""Interfaz: la mascota de pie sobre una pastilla, arriba al centro.

GNOME en Wayland no deja que una app se ubique sola ni quede encima; por XWayland sí.
Mientras trabaja, los clics atraviesan la interfaz.
"""
import os
import time
from collections import deque

os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QT_NO_GLIB"] = "1"  # el bucle GLib ya corre en otro hilo

from PyQt6.QtCore import QObject, QPointF, QRect, QRectF, QSize, Qt, QTimer, pyqtSignal  # noqa: E402
from PyQt6.QtGui import QColor, QCursor, QFont, QFontMetrics, QImage, QLinearGradient, QPainter, QPen, QRegion  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton,  # noqa: E402
                             QScrollArea, QVBoxLayout, QWidget)

try:
    if os.environ.get("PARACAIDAS_MASCOTA") == "publica":
        raise ImportError
    from .mascota_local import ACENTO, AL, AN, BOTON, cuadro  # noqa: E402
except ImportError:
    from .mascota import ACENTO, AL, AN, BOTON, cuadro  # noqa: E402
from . import tamano  # noqa: E402
from .lienzo import Lienzo  # noqa: E402
from . import modelos  # noqa: E402
from .piloto import POR_VOZ  # noqa: E402

PIEL, TINTA, CLARO = ACENTO, "#18181b", "#f2f2f4"
ESCALA = 3
ANCHO, ALTO = 440, 700
ENCIMA = Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
POR_ACCION = {"c": "clic", "dc": "clic", "tc": "clic", "rc": "clic", "m": "moviendo", "s": "moviendo",
              "d": "moviendo", "t": "escribiendo", "k": "escribiendo", "w": "mirando", "r": "reflejo"}
# Un clic dura 1 ms; su animación necesita un mínimo para que se alcance a ver.
MINIMO = {"clic": 0.36, "escribiendo": 0.5, "moviendo": 0.4, "dibujando": 0.9, "reflejo": 0.5,
          "mirando": 0.25, "hecho": 2.6, "frenado": 2.6}
REPOSO = ("listo", "oyendo", "dormido")


def _fuente(px, peso=QFont.Weight.DemiBold):
    f = QFont()
    f.setFamilies(["Inter", "Adwaita Sans", "Cantarell", "sans-serif"])
    f.setPixelSize(px)
    f.setWeight(peso)
    return f


class Senales(QObject):
    """Los hilos del piloto solo hablan con la interfaz por aquí."""
    evento = pyqtSignal(str, object)


class Mascota(QWidget):
    tocada = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setFixedSize(AN * ESCALA, AL * ESCALA)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.estado, self.t0, self.base = "listo", time.monotonic(), "listo"
        self.cola = deque(maxlen=3)  # si va atrasada, se salta lo viejo
        self._toque = self._agarre = None
        self.reloj = QTimer(self, interval=50, timeout=self._tic)
        self.reloj.start()

    def fijar(self, e):
        """Estado de fondo: al que vuelve cuando no hay nada que animar."""
        self.base = e
        if e in ("preguntando", "frenado"):
            self.cola.clear()
            self._poner(e)

    def animar(self, e):
        if e != self.estado or e == "clic":
            self.cola.append(e)

    def _poner(self, e):
        self.estado, self.t0 = e, time.monotonic()

    def _tic(self):
        t = time.monotonic() - self.t0
        if t >= MINIMO.get(self.estado, 0):
            if self.cola:
                self._poner(self.cola.popleft())
            elif self.estado != self.base:
                self._poner(self.base)
            elif self.base == "listo" and t > 90:
                self.base = "dormido"
        # En reposo basta con 4 cuadros por segundo.
        if self.estado not in REPOSO or self.estado == "oyendo" or int(t * 20) % 5 == 0:
            self.update()

    def paintEvent(self, _):
        a = cuadro(self.estado, time.monotonic() - self.t0)
        im = QImage(a.tobytes(), AN, AL, AN * 4, QImage.Format.Format_RGBA8888)
        QPainter(self).drawImage(self.rect(), im)

    def mousePressEvent(self, e):
        self._toque = e.globalPosition()

    def mouseMoveEvent(self, e):
        # GNOME no deja arrastrar ventanas fijas: la movemos nosotros.
        if self._agarre is None and self._toque and (e.globalPosition() - self._toque).manhattanLength() > 8:
            self._agarre = self.mapTo(self.window(), e.position().toPoint())
            self._toque = None
        self._seguir()

    def _seguir(self):
        # La posición del evento es relativa a la ventana, que se está moviendo: se queda
        # atrás. La del puntero no.
        if self._agarre is not None:
            self.window().move(QCursor.pos() - self._agarre)

    def mouseReleaseEvent(self, e):
        self._seguir()
        if self._toque and e.button() == Qt.MouseButton.LeftButton:
            self.tocada.emit()
        self._toque = self._agarre = None


class Redondo(QPushButton):
    """Círculo negro: cuadrado = parar, micrófono = escuchar."""

    def __init__(self, f):
        super().__init__()
        self.setFixedSize(24, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.parar = False
        self.clicked.connect(f)

    def poner(self, parar):
        self.parar = parar
        self.setToolTip("Detener" if parar else "Hablar")
        self.setAccessibleName(self.toolTip())
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#3f3f46" if self.underMouse() else "#000"))
        p.drawEllipse(self.rect())
        p.setBrush(QColor("white"))
        if self.parar:
            p.drawRoundedRect(QRectF(8, 8, 8, 8), 2, 2)
        else:
            p.drawRoundedRect(QRectF(10, 5.5, 4, 8), 2, 2)
            p.setPen(QPen(QColor("white"), 1.4))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(QRectF(8, 7.5, 8, 8), 180 * 16, 180 * 16)
            p.drawLine(QPointF(12, 15.5), QPointF(12, 18))


class Pastilla(QWidget):
    MAX = 300

    def __init__(self, f):
        super().__init__()
        self.txt, self.k = "", 1.0
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 4, 4, 4)
        h.addStretch()
        self.boton = Redondo(f)
        h.addWidget(self.boton)
        self.medir(1.0)
        self.poner("Listo")

    def medir(self, k):
        """Crece la letra; el botón y la altura, solo lo que haga falta."""
        self.k = k
        self.setFixedHeight(max(32, round(14 * k) + 14))
        self.poner(self.txt)

    def poner(self, t):
        self.txt = " ".join(t.split())
        self.ancho_txt = QFontMetrics(_fuente(round(14 * self.k))).horizontalAdvance(self.txt)
        self.setFixedWidth(min(self.ancho_txt, round(self.MAX * self.k)) + 14 + 8 + 28)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(0, 0, 0, 38), 1))
        p.setBrush(QColor(CLARO))
        q = self.height() / 2 - .5
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), q, q)
        p.setFont(_fuente(round(14 * self.k)))
        r = QRectF(14, 0, self.width() - 14 - 8 - 28, self.height())
        if self.ancho_txt > round(self.MAX * self.k):  # el final se desvanece, como en la referencia
            g = QLinearGradient(r.topLeft(), r.topRight())
            g.setColorAt(0.8, QColor(TINTA))
            g.setColorAt(1, QColor(24, 24, 27, 0))
            pen = QPen()
            pen.setBrush(g)
            p.setPen(pen)
        else:
            p.setPen(QColor(TINTA))
        p.drawText(r, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextSingleLine, self.txt)


class Chat(QFrame):
    """El historial: lo tuyo a la derecha, lo suyo a la izquierda."""
    AN = 400

    def __init__(self, al_cerrar, al_borrar):
        super().__init__()
        self.k, self._items = 1.0, []
        self.setObjectName("chat")
        self.setStyleSheet(f"""#chat {{ background:{CLARO}; border:1px solid #d4d4d8; border-radius:18px; }}
            QScrollArea, #lista {{ background:transparent; border:none; }}
            QScrollBar:vertical {{ width:6px; background:transparent; margin:2px; }}
            QScrollBar::handle:vertical {{ background:#a1a1aa; border-radius:2px; min-height:28px; }}
            QScrollBar::add-line, QScrollBar::sub-line {{ height:0; }}
            QPushButton {{ background:transparent; color:#52525b; border:none; padding:6px 8px; border-radius:8px; }}
            QPushButton:hover {{ background:#e4e4e7; color:{TINTA}; }}""")
        v = QVBoxLayout(self)
        v.setContentsMargins(6, 8, 6, 8)
        v.setSpacing(4)
        cab = QHBoxLayout()
        cab.setContentsMargins(12, 0, 4, 0)
        self._titulo = t = QLabel("Historial")
        t.setStyleSheet(f"color:{TINTA};")
        cab.addWidget(t)
        cab.addStretch()
        self._borrar = QPushButton("Borrar", cursor=Qt.CursorShape.PointingHandCursor)
        self._cerrar = cerrar = QPushButton("Cerrar", cursor=Qt.CursorShape.PointingHandCursor)
        self._borrar.clicked.connect(self._pedir_borrar)
        cerrar.clicked.connect(al_cerrar)
        self.al_borrar = al_borrar
        for b in (self._borrar, cerrar):
            cab.addWidget(b)
        v.addLayout(cab)
        self.area = QScrollArea(widgetResizable=True)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lista = QWidget()
        lista.setObjectName("lista")
        self.v = QVBoxLayout(lista)
        self.v.setContentsMargins(8, 4, 8, 4)
        self.v.setSpacing(6)
        self.area.setWidget(lista)
        v.addWidget(self.area)
        self._seguro = QTimer(self, singleShot=True, interval=4000, timeout=lambda: self._borrar.setText("Borrar"))
        self.vaciar()

    def _pedir_borrar(self):
        if self._seguro.isActive():  # segundo clic
            self._seguro.stop()
            self._borrar.setText("Borrar")
            self.al_borrar()
            self.vaciar()
        else:
            self._borrar.setText("¿Borrar todo?")
            self._seguro.start()

    def medir(self, k):
        self.k = k
        self._titulo.setFont(_fuente(round(15 * k), QFont.Weight.Bold))
        for b in (self._borrar, self._cerrar):
            b.setFont(_fuente(round(13 * k)))
        items, self._items = self._items, []
        self._limpiar()
        for it in items:
            self.agregar(it)

    def vaciar(self):
        self._items = []
        self._limpiar()

    def _limpiar(self):
        while self.v.count():
            if w := self.v.takeAt(0).widget():
                w.setParent(None)  # se va ya, no cuando Qt alcance a borrarlo
                w.deleteLater()
        self._dia = None
        self._nada = self._nota("Aún no me has pedido nada.")
        self.v.addStretch()

    def _nota(self, txt):
        e = QLabel(txt, alignment=Qt.AlignmentFlag.AlignCenter)
        e.setFont(_fuente(round(12 * self.k), QFont.Weight.Medium))
        e.setStyleSheet("color:#52525b; padding:6px;")
        self.v.insertWidget(max(0, self.v.count() - 1) if self.v.count() else 0, e)
        return e

    def agregar(self, it):
        t, quien, texto = it
        self._items.append(it)
        if self._nada:
            self._nada.setParent(None)
            self._nada.deleteLater()
            self._nada = None
        f = time.localtime(t)
        if (dia := f[:3]) != self._dia:
            self._dia = dia
            hoy = time.localtime()[:3] == dia
            self._nota("Hoy" if hoy else f"{f.tm_mday} {'ene feb mar abr may jun jul ago sep oct nov dic'.split()[f.tm_mon - 1]} {f.tm_year}")
        b = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        b.setText(texto)
        b.setFont(_fuente(round(14 * self.k), QFont.Weight.Medium))
        b.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        b.setToolTip(time.strftime("%H:%M", f))
        mio = quien == "tu"
        b.setStyleSheet("border-radius:14px; padding:8px 13px; " + (f"background:{TINTA}; color:white;" if mio else f"background:white; color:{TINTA};"))
        an = min(round(310 * self.k), b.fontMetrics().horizontalAdvance(texto) + 40)
        b.setFixedSize(an, b.heightForWidth(an))
        self.v.insertWidget(self.v.count() - 1, b, 0, Qt.AlignmentFlag.AlignRight if mio else Qt.AlignmentFlag.AlignLeft)
        QTimer.singleShot(30, self.al_final)

    def al_final(self):
        b = self.area.verticalScrollBar()
        b.setValue(b.maximum())


class Panel(QWidget):
    def __init__(self, al_pedir, al_frenar, al_mic, al_salir, al_mover=lambda cajas: None, historial=None,
                 al_espera=None, usa_espera=lambda: False, al_modelo=None, usa_modelo=lambda: "", al_palabras=None, al_olvidar=None):
        # Tipo «dock»: queda fija al minimizar todo, con Super+D y en todos los espacios de
        # trabajo, y GNOME no la pone en Alt+Tab ni avisa que «está lista».
        super().__init__(None, ENCIMA)
        self.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDock)
        self.setWindowTitle("Paracaídas")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(ANCHO, ALTO)
        self.al_pedir, self.al_frenar, self.al_mic, self.al_salir, self.al_mover = al_pedir, al_frenar, al_mic, al_salir, al_mover
        self._caja, self.trabajando, self.escuchando = None, False, False
        self.espera = False  # micrófono abierto, pendiente solo de oír «Claude»
        self.sen = Senales()
        self.sen.evento.connect(self._evento)
        self._cajas = []
        self.capa = Lienzo(ENCIMA, self._zonas)

        self.mascota = Mascota()
        self.mascota.tocada.connect(self._alternar_entrada)
        self.pastilla = Pastilla(self._boton)
        self.entrada = QLineEdit(placeholderText="Escribe una orden")
        self.entrada.returnPressed.connect(self._enter)
        self.historial, self.al_espera, self.usa_espera = historial, al_espera, usa_espera
        self.al_modelo, self.usa_modelo, self.al_palabras, self.al_olvidar = al_modelo, usa_modelo, al_palabras, al_olvidar
        self._chat_abierto = False  # lo que quiere el usuario; mientras trabaja se oculta igual
        self.chat = Chat(lambda: self._ver_chat(False), historial.borrar if historial else lambda: None)
        for it in historial.items if historial else ():
            self.chat.agregar(it)
        self.burbuja = QLabel(wordWrap=True, alignment=Qt.AlignmentFlag.AlignCenter)
        self.resp = QWidget()
        h = QHBoxLayout(self.resp)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        for txt, r, css in (("Sí, hazlo", "Yes, do it.", f"background:{BOTON}; color:white; border:none;"),
                            ("No", "No, do not do it.", f"background:{CLARO}; color:{TINTA}; border:1px solid #d4d4d8;")):
            b = QPushButton(txt, cursor=Qt.CursorShape.PointingHandCursor)
            b.setProperty("css", css)
            b.clicked.connect(lambda _, r=r: self._responder(r))
            h.addWidget(b)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        v.addWidget(self.mascota, 0, Qt.AlignmentFlag.AlignHCenter)
        v.addSpacing(-10)  # de pie sobre la pastilla
        for w in (self.pastilla, self.chat, self.entrada, self.burbuja, self.resp):
            v.addWidget(w, 0, Qt.AlignmentFlag.AlignHCenter)
        v.addStretch()
        for w in (self.chat, self.entrada, self.burbuja, self.resp):
            w.hide()
        self._borrar = QTimer(self, singleShot=True, timeout=self.capa.limpiar)
        self._olvidar = QTimer(self, singleShot=True, timeout=lambda: self._decir(""))
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.center().x() - ANCHO // 2, g.top() + 4)
        self._medir(tamano.leer())

    def _medir(self, k):
        """Aplica el tamaño a todo lo que se lee. La mascota no cambia, ni se mueve de su sitio."""
        self.k, n = k, lambda v: round(v * k)
        g, centro = QApplication.primaryScreen().availableGeometry(), self.x() + self.width() // 2
        self.ancho = min(n(400), g.width() - 40)
        self.setFixedSize(self.ancho + 40, min(max(ALTO, n(ALTO)), g.height() - 4))
        self.move(centro - self.width() // 2, self.y())
        self.pastilla.medir(k)
        self.entrada.setFixedSize(min(n(340), self.ancho), n(38))
        self.entrada.setFont(_fuente(n(14), QFont.Weight.Medium))
        self.entrada.setStyleSheet(f"""QLineEdit {{ background:{CLARO}; color:{TINTA}; border:1px solid #d4d4d8;
            border-radius:{n(38) // 2}px; padding:0 16px; selection-background-color:{PIEL}; }}
            QLineEdit:focus {{ border:2px solid {PIEL}; padding:0 15px; }}""")
        self.chat.setFixedSize(self.ancho, min(n(420), self.height() - 180 - n(38)))
        self.chat.medir(k)
        self.burbuja.setFont(_fuente(n(14), QFont.Weight.Medium))
        self.burbuja.setStyleSheet(f"background:{TINTA}; color:white; border-radius:16px; padding:{n(9)}px {n(16)}px;")
        for b in self.resp.findChildren(QPushButton):
            b.setFixedHeight(n(36))
            b.setFont(_fuente(n(14)))
            b.setStyleSheet(f"QPushButton {{ {b.property('css')} border-radius:{n(36) // 2}px; padding:0 {n(20)}px; }}")
        if self.burbuja.isVisible():
            self._ajustar_burbuja()
        self._forma()

    def _tamano(self, k):
        igual = k == self.k
        tamano.guardar(k)
        self._medir(k)
        if not self._caja:  # no taparle una pregunta pendiente
            self._decir(f"Ya es el más {'grande' if k > 1 else 'pequeño'} que tengo." if igual else f"Así se ve el tamaño {tamano.TAMANOS[k].lower()}.", 5)

    def _ajustar_burbuja(self):
        # QLabel con ajuste de línea no calcula bien su ancho: se lo damos.
        t, n = self.burbuja.text(), round(36 * self.k)
        an = min(self.ancho, self.burbuja.fontMetrics().horizontalAdvance(t) + n)
        self.burbuja.setFixedSize(QSize(an, self.burbuja.heightForWidth(an)))

    # -- forma: solo lo visible recibe clics, y el video ignora esa zona
    def _forma(self):
        def f():
            self.layout().activate()
            reg, cajas = QRegion(), []
            k, o = self.devicePixelRatioF(), self.mapToGlobal(self.rect().topLeft())
            for w in (self.mascota, self.pastilla, self.chat, self.entrada, self.burbuja, self.resp):
                if w.isVisible():
                    r = w.geometry().adjusted(-2, -2, 2, 2)
                    reg += QRegion(r)
                    q = r.translated(o)
                    cajas.append(tuple(int(n * k) for n in (q.left(), q.top(), q.right() + 1, q.bottom() + 1)))
            self.setMask(reg)
            self._cajas = cajas
            self.capa.d.evitar = [QRectF(*(n / k for n in (c[0], c[1], c[2] - c[0], c[3] - c[1]))) for c in cajas]
            self._zonas()
        QTimer.singleShot(0, f)

    def _zonas(self):
        self.al_mover(self._cajas + self.capa.cajas)

    def moveEvent(self, _):
        self._forma()

    def showEvent(self, _):
        self._forma()

    def _atravesable(self, si):
        if w := self.windowHandle():
            w.setFlag(Qt.WindowType.WindowTransparentForInput, si)
            # Qt reescribe el tipo de ventana al cambiar la bandera y olvida «dock»: salía en Alt+Tab.
            for v in (False, True):
                self.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDock, v)

    # -- eventos que llegan del piloto y de la voz
    def _evento(self, tipo, d):
        m = self.mascota
        if tipo == "empieza":
            self.trabajando = True
            self.chat.hide()  # le taparía la pantalla a Claude
            self.entrada.hide()
            self._decir("")
            self.pastilla.poner(d)
            m.fijar("pensando")
            self._borrar.stop()
            self.capa.limpiar()
            self._atravesable(True)
        elif tipo == "termina":
            self.trabajando = False
            self._atravesable(False)
            m.fijar("oyendo" if self.escuchando else "listo")
            # Una ilustración se mira con más calma que una flecha.
            self._borrar.start(90_000 if self.capa.d.figuras else 20_000)
            if d:
                m.cola.clear()
                m.animar("hecho")
                if not self._chat_abierto:
                    self._decir(d, 9)
            if self._chat_abierto:
                self._ver_chat(True)
            self.pastilla.poner(self._reposo())
        elif tipo == "freno":
            m.fijar("frenado")
            m.base = "oyendo" if self.escuchando else "listo"
            self._decir(f"Me detuve: {d}.", 5)
        elif tipo == "fase":
            m.base = d
        elif tipo == "accion":
            if e := POR_ACCION.get(d.split(" ", 1)[0]):
                m.animar(e)
        elif tipo == "dibujo":
            self.capa.agregar(*d)
            if not self.capa.vacio:
                m.animar("dibujando")
        elif tipo == "libre":
            self._atravesable(not d)  # tu mouse es tuyo: el botón de parar debe responder
        elif tipo == "turno":
            m.fijar("mirando")
            self._decir(d)
        elif tipo == "fin_turno":
            m.fijar("pensando")
            self._decir("")
        elif tipo == "ti":
            self.pastilla.poner(d)
        elif tipo == "di":
            self._decir(d, 8)
        elif tipo == "pregunta":
            q, self._caja = d
            self._atravesable(False)
            m.fijar("preguntando")
            self._decir(q)
            self.resp.show()
        elif tipo == "sin_pregunta":
            self._caja = None
            self.resp.hide()
            self._decir("")
        elif tipo == "mic":
            self.escuchando, self.espera = d is True, d == "espera"
            if not self.trabajando:
                m.fijar("oyendo" if self.escuchando else "listo")
                self.pastilla.poner(self._reposo())
        elif tipo == "chat":
            self._ver_chat(d)
            return
        elif tipo == "tamano":  # 1 más grande, -1 más pequeño
            self._tamano(tamano.vecino(self.k, d))
            return
        elif tipo == "aviso":
            if not self._caja:
                self._decir(d, 4)
            return
        elif tipo == "dicho":
            self.chat.agregar(d)
            return
        elif tipo == "oido":
            self.recibir(d, voz=True)
            return
        elif tipo == "voz":
            if not self.trabajando:
                self.pastilla.poner(d)
        self.pastilla.boton.poner(self.trabajando or self.escuchando)
        self._forma()

    def _reposo(self):
        return "Escuchando" if self.escuchando else "Di «Claude»" if self.espera else "Listo"

    def _decir(self, t, seg=0):
        self._olvidar.stop()
        self.burbuja.setText(t)
        if t:
            self._ajustar_burbuja()
        self.burbuja.setVisible(bool(t))
        if seg:
            self._olvidar.start(int(seg * 1000))
        self._forma()

    # -- gestos del usuario
    def _boton(self):
        if self.trabajando:
            self.al_frenar("lo pediste")
        else:
            self.al_mic()

    def _ver_chat(self, ver):
        self._chat_abierto = ver
        if self.trabajando:
            if ver:
                self._decir("Te abro el historial apenas termine.", 5)
            return
        self._decir("")
        self.chat.setVisible(ver)
        self.entrada.setVisible(ver)
        if self.mascota.base == "dormido":
            self.mascota.base = "listo"
        if ver:
            self.mascota.animar("mirando")
            self.activateWindow()
            self.entrada.setFocus()
            QTimer.singleShot(60, self.chat.al_final)
        self._forma()

    def _alternar_entrada(self):
        if self._chat_abierto:
            return self._ver_chat(False)
        ver = not self.entrada.isVisible()
        self.entrada.setVisible(ver)
        if self.mascota.base == "dormido":
            self.mascota.base = "listo"
        if ver:
            self.activateWindow()
            self.entrada.setFocus()
        self._forma()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape and self.entrada.isVisible():
            self._alternar_entrada()

    def contextMenuEvent(self, e):
        m = QMenu(self)
        m.addAction("Escribir una orden", self._alternar_entrada)
        m.addAction("Cerrar el historial" if self._chat_abierto else "Abrir el historial",
                    lambda: self._ver_chat(not self._chat_abierto))
        m.addAction("Dejar de escuchar" if self.escuchando else "Hablar", self.al_mic)
        if not self.capa.vacio:
            m.addAction("Borrar los dibujos", self.capa.limpiar)
        if self.al_espera:
            a = m.addAction("Activarse al decir «Claude»", self.al_espera)
            a.setCheckable(True)
            a.setChecked(self.usa_espera())
        if self.al_modelo:
            actual = self.usa_modelo()
            s = m.addMenu(f"Modelo: {modelos.nombre(actual)}")
            for i, nombre in modelos.menu(actual).items():
                a = s.addAction(nombre, lambda i=i: self._elegir_modelo(i))
                a.setCheckable(True)
                a.setChecked(i == actual)
        s = m.addMenu(f"Tamaño del texto: {tamano.TAMANOS[self.k]}")
        for k, nombre in tamano.TAMANOS.items():
            a = s.addAction(nombre, lambda k=k: k != self.k and self._tamano(k))
            a.setCheckable(True)
            a.setChecked(k == self.k)
        if self.al_palabras:
            m.addAction("Palabras que debe conocer…", self.al_palabras)
        if self.al_olvidar:
            m.addAction("Olvidar lo aprendido", self.al_olvidar)
        m.addSeparator()
        m.addAction("Salir", self.al_salir)
        m.exec(e.globalPos())

    def _elegir_modelo(self, i):
        if i != self.usa_modelo():
            aviso = self.al_modelo(i)
            if aviso and not self._caja:  # no taparle una pregunta pendiente
                self._decir(aviso, 4 if modelos.probado(i) else 9)

    def _enter(self):
        if t := self.entrada.text().strip():
            self.entrada.clear()
            self.recibir(t)

    def recibir(self, t, voz=False):
        """Texto del usuario, escrito o hablado."""
        if self._caja:
            self._responder(t + (POR_VOZ if voz else ""))
        else:
            self.al_pedir(t, voz)

    def _responder(self, r):
        caja, self._caja = self._caja, None
        self.resp.hide()
        self._decir("")
        self._atravesable(True)
        self.mascota.fijar("pensando")
        if caja:
            caja.put(r)
