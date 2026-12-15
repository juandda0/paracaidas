"""Interfaz: la mascota de pie sobre una pastilla, arriba al centro, y la capa de dibujo.

GNOME en Wayland no deja que una app se ubique sola ni quede encima; por XWayland sí.
Mientras trabaja, los clics atraviesan la interfaz.
"""
import os
import time
from collections import deque

os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QT_NO_GLIB"] = "1"  # el bucle GLib ya corre en otro hilo

from PyQt6.QtCore import QObject, QPointF, QRect, QRectF, QSize, Qt, QTimer, pyqtSignal  # noqa: E402
from PyQt6.QtGui import QColor, QCursor, QFont, QImage, QLinearGradient, QPainter, QPen, QRegion  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton,  # noqa: E402
                             QScrollArea, QVBoxLayout, QWidget)

try:
    if os.environ.get("PARACAIDAS_MASCOTA") == "publica":
        raise ImportError
    from .mascota_local import ACENTO, AL, AN, BOTON, cuadro  # noqa: E402
except ImportError:
    from .mascota import ACENTO, AL, AN, BOTON, cuadro  # noqa: E402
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


class Capa(QWidget):
    """Dibuja sobre toda la pantalla y deja pasar los clics."""

    def __init__(self):
        super().__init__(None, ENCIMA | Qt.WindowType.X11BypassWindowManagerHint
                         | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setGeometry(QApplication.primaryScreen().geometry())
        self.items = []

    def agregar(self, it):
        self.items = [] if it[0] == "clear" else self.items + [it]
        self.setVisible(bool(self.items))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k = 1 / self.devicePixelRatioF()
        p.setFont(_fuente(17))
        for tipo, v, txt in self.items:
            v = [q * k for q in v]
            p.setPen(QPen(QColor(PIEL), 4, cap=Qt.PenCapStyle.RoundCap, join=Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            if tipo == "box":
                p.drawRoundedRect(QRectF(QPointF(v[0], v[1]), QPointF(v[2], v[3])).adjusted(-4, -4, 4, 4), 8, 8)
                pos = (v[0] - 4, v[3] + 12)
            elif tipo == "arrow":
                a, b = QPointF(v[0], v[1]), QPointF(v[2], v[3])
                p.drawLine(a, b)
                d = b - a
                u = d / max((d.x() ** 2 + d.y() ** 2) ** .5, 1)
                for s in (1, -1):
                    p.drawLine(b, b - u * 16 + QPointF(-u.y(), u.x()) * 10 * s)
                continue
            else:
                pos = (v[0], v[1])
            if txt:
                r = QRectF(p.fontMetrics().boundingRect(txt)).adjusted(-14, -7, 14, 7)
                r.moveTopLeft(QPointF(min(max(0, pos[0]), self.width() - r.width()),
                                      min(max(0, pos[1]), self.height() - r.height())))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(TINTA))
                p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
                p.setPen(QColor("white"))
                p.drawText(r, Qt.AlignmentFlag.AlignCenter, txt)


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
        self.txt = ""
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 4, 4, 4)
        h.addStretch()
        self.boton = Redondo(f)
        h.addWidget(self.boton)
        self.setFixedHeight(32)
        self.poner("Listo")

    def poner(self, t):
        self.txt = " ".join(t.split())
        self.ancho_txt = self.fontMetricsDe().horizontalAdvance(self.txt)
        self.setFixedWidth(min(self.ancho_txt, self.MAX) + 14 + 8 + 28)
        self.update()

    @staticmethod
    def fontMetricsDe():
        from PyQt6.QtGui import QFontMetrics
        return QFontMetrics(_fuente(14))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(0, 0, 0, 38), 1))
        p.setBrush(QColor(CLARO))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 15.5, 15.5)
        p.setFont(_fuente(14))
        r = QRectF(14, 0, self.width() - 14 - 8 - 28, self.height())
        if self.ancho_txt > self.MAX:  # el final se desvanece, como en la referencia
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
        t = QLabel("Historial")
        t.setFont(_fuente(15, QFont.Weight.Bold))
        t.setStyleSheet(f"color:{TINTA};")
        cab.addWidget(t)
        cab.addStretch()
        self._borrar = QPushButton("Borrar", cursor=Qt.CursorShape.PointingHandCursor)
        cerrar = QPushButton("Cerrar", cursor=Qt.CursorShape.PointingHandCursor)
        self._borrar.clicked.connect(self._pedir_borrar)
        cerrar.clicked.connect(al_cerrar)
        self.al_borrar = al_borrar
        for b in (self._borrar, cerrar):
            b.setFont(_fuente(13))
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

    def vaciar(self):
        while self.v.count():
            if w := self.v.takeAt(0).widget():
                w.deleteLater()
        self._dia = None
        self._nada = self._nota("Aún no me has pedido nada.")
        self.v.addStretch()

    def _nota(self, txt):
        e = QLabel(txt, alignment=Qt.AlignmentFlag.AlignCenter)
        e.setFont(_fuente(12, QFont.Weight.Medium))
        e.setStyleSheet("color:#52525b; padding:6px;")
        self.v.insertWidget(max(0, self.v.count() - 1) if self.v.count() else 0, e)
        return e

    def agregar(self, it):
        t, quien, texto = it
        if self._nada:
            self._nada.deleteLater()
            self._nada = None
        f = time.localtime(t)
        if (dia := f[:3]) != self._dia:
            self._dia = dia
            hoy = time.localtime()[:3] == dia
            self._nota("Hoy" if hoy else f"{f.tm_mday} {'ene feb mar abr may jun jul ago sep oct nov dic'.split()[f.tm_mon - 1]} {f.tm_year}")
        b = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        b.setText(texto)
        b.setFont(_fuente(14, QFont.Weight.Medium))
        b.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        b.setToolTip(time.strftime("%H:%M", f))
        mio = quien == "tu"
        b.setStyleSheet("border-radius:14px; padding:8px 13px; " + (f"background:{TINTA}; color:white;" if mio else f"background:white; color:{TINTA};"))
        an = min(310, b.fontMetrics().horizontalAdvance(texto) + 40)
        b.setFixedSize(an, b.heightForWidth(an))
        self.v.insertWidget(self.v.count() - 1, b, 0, Qt.AlignmentFlag.AlignRight if mio else Qt.AlignmentFlag.AlignLeft)
        QTimer.singleShot(30, self.al_final)

    def al_final(self):
        b = self.area.verticalScrollBar()
        b.setValue(b.maximum())


class Panel(QWidget):
    def __init__(self, al_pedir, al_frenar, al_mic, al_salir, al_mover=lambda cajas: None, historial=None,
                 al_espera=None, usa_espera=lambda: False):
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
        self.capa = Capa()

        self.mascota = Mascota()
        self.mascota.tocada.connect(self._alternar_entrada)
        self.pastilla = Pastilla(self._boton)
        self.entrada = QLineEdit(placeholderText="Escribe una orden")
        self.entrada.setFixedSize(340, 38)
        self.entrada.setFont(_fuente(14, QFont.Weight.Medium))
        self.entrada.setStyleSheet(f"""QLineEdit {{ background:{CLARO}; color:{TINTA}; border:1px solid #d4d4d8;
            border-radius:19px; padding:0 16px; selection-background-color:{PIEL}; }}
            QLineEdit:focus {{ border:2px solid {PIEL}; padding:0 15px; }}""")
        self.entrada.returnPressed.connect(self._enter)
        self.historial, self.al_espera, self.usa_espera = historial, al_espera, usa_espera
        self._chat_abierto = False  # lo que quiere el usuario; mientras trabaja se oculta igual
        self.chat = Chat(lambda: self._ver_chat(False), historial.borrar if historial else lambda: None)
        self.chat.setFixedSize(Chat.AN, 420)
        for it in historial.items if historial else ():
            self.chat.agregar(it)
        self.burbuja = QLabel(wordWrap=True, alignment=Qt.AlignmentFlag.AlignCenter)
        self.burbuja.setFont(_fuente(14, QFont.Weight.Medium))
        self.burbuja.setStyleSheet(f"background:{TINTA}; color:white; border-radius:16px; padding:9px 16px;")
        self.burbuja.setMaximumWidth(400)
        self.resp = QWidget()
        h = QHBoxLayout(self.resp)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        for txt, r, css in (("Sí, hazlo", "Yes, do it.", f"background:{BOTON}; color:white; border:none;"),
                            ("No", "No, do not do it.", f"background:{CLARO}; color:{TINTA}; border:1px solid #d4d4d8;")):
            b = QPushButton(txt, cursor=Qt.CursorShape.PointingHandCursor)
            b.setFixedHeight(36)
            b.setFont(_fuente(14))
            b.setStyleSheet(f"QPushButton {{ {css} border-radius:18px; padding:0 20px; }}")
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
        self._borrar = QTimer(self, singleShot=True, timeout=lambda: self.capa.agregar(("clear", [], "")))
        self._olvidar = QTimer(self, singleShot=True, timeout=lambda: self._decir(""))
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.center().x() - ANCHO // 2, g.top() + 4)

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
            self.al_mover(cajas)
        QTimer.singleShot(0, f)

    def moveEvent(self, _):
        self._forma()

    def showEvent(self, _):
        self._forma()

    def _atravesable(self, si):
        if w := self.windowHandle():
            w.setFlag(Qt.WindowType.WindowTransparentForInput, si)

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
            self.capa.agregar(("clear", [], ""))
            self._atravesable(True)
        elif tipo == "termina":
            self.trabajando = False
            self._atravesable(False)
            m.fijar("oyendo" if self.escuchando else "listo")
            self._borrar.start(12_000)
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
            self.capa.agregar(d)
            m.animar("dibujando")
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
            # QLabel con ajuste de línea no calcula bien su ancho: se lo damos.
            an = min(400, self.burbuja.fontMetrics().horizontalAdvance(t) + 36)
            self.burbuja.setFixedSize(QSize(an, self.burbuja.heightForWidth(an)))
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
        if self.al_espera:
            a = m.addAction("Activarse al decir «Claude»", self.al_espera)
            a.setCheckable(True)
            a.setChecked(self.usa_espera())
        m.addSeparator()
        m.addAction("Salir", self.al_salir)
        m.exec(e.globalPos())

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
