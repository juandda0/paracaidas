"""Video en vivo de la pantalla.

El compositor empuja cada fotograma apenas algo cambia; aquí nunca se "pide"
una captura. Cada fotograma se compara con el anterior en una rejilla para
saber qué cambió, dónde y hace cuánto.
"""
import threading
import time
from collections import deque
from dataclasses import dataclass

import cv2
import gi
import numpy as np

gi.require_version("Gst", "1.0")
gi.require_version("GstVideo", "1.0")
from gi.repository import Gst, GstVideo  # noqa: E402

Gst.init(None)
CELDA = 16  # px por celda de la rejilla de cambios
UMBRAL = 10  # diferencia de gris (0-255) para contar una celda como cambiada


@dataclass
class Fotograma:
    n: int
    t: float  # reloj monotónico de llegada
    bgr: np.ndarray
    celdas: np.ndarray  # rejilla booleana de lo que cambió respecto al anterior


class Ojo:
    def __init__(self, sesion, fps=60):
        self.sesion = sesion
        self._cv = threading.Condition()
        self._pausa, self._en_pausa, self._pendiente = threading.RLock(), False, None
        self.actual: Fotograma | None = None
        self.recientes = deque(maxlen=240)  # (n, t, caja) de los últimos cambios
        self._gris = None
        self._rejillas = deque(maxlen=120)  # (t, celdas) de los últimos 2 s
        self.ignorar = []  # cajas en píxeles: nuestra propia interfaz animada
        self._vigias = []  # funciones que corren con CADA fotograma
        self.ms_proceso = deque(maxlen=600)
        self.error = None
        origen = f"pipewiresrc path={sesion.nodo} do-timestamp=true keepalive-time=1000"
        if sesion.fd is not None:
            origen += f" fd={sesion.fd}"
        self.tubo = Gst.parse_launch(
            f"{origen} ! video/x-raw,format=BGRx,max-framerate={fps}/1 ! "
            "appsink name=s emit-signals=true sync=false "
            "max-buffers=1 drop=true")
        self.tubo.get_by_name("s").connect("new-sample", self._nuevo)
        self.tubo.set_state(Gst.State.PLAYING)
        if not self.esperar(lambda: self.actual is not None, 10):
            m = self.tubo.get_bus().pop_filtered(Gst.MessageType.ERROR)
            raise RuntimeError(f"Sin video: {m.parse_error() if m else 'no llegó ningún fotograma'}")

    def _nuevo(self, sink):
        muestra = sink.emit("pull-sample")
        with self._pausa:
            if self._en_pausa:
                self._pendiente = muestra  # se guarda sin copiarla ni mirarla
                return Gst.FlowReturn.OK
            return self._leer(muestra)

    def pausar(self):
        """Entre tareas nadie mira: no se procesa nada, solo se retiene el último fotograma."""
        with self._pausa:
            self._en_pausa = True

    def reanudar(self):
        with self._pausa:
            self._en_pausa = False
            muestra, self._pendiente = self._pendiente, None
            if muestra:
                self._leer(muestra)

    def _leer(self, muestra):
        t = time.monotonic()
        try:
            info = GstVideo.VideoInfo.new_from_caps(muestra.get_caps())
            buf = muestra.get_buffer()
            ok, mapa = buf.map(Gst.MapFlags.READ)
            if not ok:
                return Gst.FlowReturn.OK
            try:
                paso = info.stride[0]
                crudo = np.frombuffer(mapa.data, np.uint8, count=paso * info.height)
                bgr = cv2.cvtColor(crudo.reshape(info.height, paso)[:, :info.width * 4].reshape(
                    info.height, info.width, 4), cv2.COLOR_BGRA2BGR)
            finally:
                buf.unmap(mapa)
            self._procesar(bgr, t)
        except Exception as e:  # un fallo aquí no debe congelar el video en silencio
            self.error = e
            with self._cv:
                self._cv.notify_all()
            return Gst.FlowReturn.ERROR
        return Gst.FlowReturn.OK

    def _procesar(self, bgr, t):
        alto, ancho = bgr.shape[:2]
        self.sesion.ancho, self.sesion.alto = ancho, alto
        gris = cv2.cvtColor(bgr[::2, ::2], cv2.COLOR_BGR2GRAY)
        f, c = -(-alto // CELDA), -(-ancho // CELDA)
        if self._gris is None or self._gris.shape != gris.shape:
            celdas = np.ones((f, c), bool)
        else:
            # El máximo por celda detecta hasta un cursor de texto de 1 px;
            # un promedio lo borraría.
            dif = cv2.absdiff(gris, self._gris)
            m = CELDA // 2
            dif = cv2.copyMakeBorder(dif, 0, f * m - dif.shape[0], 0, c * m - dif.shape[1],
                                     cv2.BORDER_CONSTANT, value=0)
            celdas = dif.reshape(f, m, c, m).max(axis=(1, 3)) > UMBRAL
        self._gris = gris
        for x1, y1, x2, y2 in self.ignorar:
            celdas[max(0, y1 // CELDA):-(-y2 // CELDA), max(0, x1 // CELDA):-(-x2 // CELDA)] = False
        with self._cv:
            n = self.actual.n + 1 if self.actual else 1
            fot = Fotograma(n, t, bgr, celdas)
            if self.actual and self.actual.celdas.shape != celdas.shape:
                self._rejillas.clear()
            self.actual = fot
            self._rejillas.append((t, celdas))
            caja = self.caja(celdas)
            if caja:
                self.recientes.append((n, t, caja, int(celdas.sum())))
            self._cv.notify_all()
        for v in list(self._vigias):
            v(fot)
        self.ms_proceso.append((time.monotonic() - t) * 1000)

    @staticmethod
    def caja(celdas):
        """Rectángulo en píxeles (x1, y1, x2, y2) que encierra las celdas activas."""
        ys, xs = np.nonzero(celdas)
        if not len(xs):
            return None
        return (int(xs.min()) * CELDA, int(ys.min()) * CELDA,
                (int(xs.max()) + 1) * CELDA, (int(ys.max()) + 1) * CELDA)

    # -- consultas
    def en_movimiento(self, seg=1.5):
        """Rejilla de lo que lleva rato moviéndose, como un video. Lo que se abre o se carga también
        se mueve, pero dura poco: solo cuenta lo que cambió en casi todos los tramos de 0,3 s."""
        ahora, tramos = time.monotonic(), {}
        with self._cv:
            for t, celdas in self._rejillas:
                if ahora - t < seg:
                    i = int((ahora - t) / 0.3)
                    tramos[i] = tramos[i] | celdas if i in tramos else celdas
            forma = self.actual.celdas.shape
        veces = sum((cv2.dilate(c.astype(np.uint8), np.ones((9, 9), np.uint8)) for c in tramos.values()), np.zeros(forma, np.uint8))
        return veces >= round(seg / 0.3) - 1

    def cambio_bajo(self, antes, x, y):
        """¿En ese punto apareció algo que no estaba en la imagen `antes`? Busca la pieza entera que
        cambió (borde, texto y relleno), porque un aviso blanco sobre fondo blanco es igual en casi
        todos sus puntos. No cuentan un resalte suave ni lo que pasa dentro de un video."""
        ahora = self.actual.bgr
        if antes.shape != ahora.shape:
            return True
        if not (0 <= y < antes.shape[0] and 0 <= x < antes.shape[1]):
            return False
        dif = cv2.absdiff(antes[::2, ::2], ahora[::2, ::2]).max(axis=2)
        f, c = self.actual.celdas.shape
        m = CELDA // 2
        dif = cv2.copyMakeBorder(dif, 0, f * m - dif.shape[0], 0, c * m - dif.shape[1], cv2.BORDER_CONSTANT, value=0)
        por_celda = dif.reshape(f, m, c, m).max(axis=(1, 3))
        por_celda[self.en_movimiento()] = 0
        for x1, y1, x2, y2 in self.ignorar:
            por_celda[max(0, y1 // CELDA):-(-y2 // CELDA), max(0, x1 // CELDA):-(-x2 // CELDA)] = 0
        algo = cv2.morphologyEx((por_celda > UMBRAL).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        n, marcas, est, _ = cv2.connectedComponentsWithStats(algo, connectivity=8)
        cx, cy = int(x) // CELDA, int(y) // CELDA
        for i in range(1, n):
            x1, y1, an, al = est[i, :4]
            if x1 <= cx < x1 + an and y1 <= cy < y1 + al and ((marcas == i) & (por_celda > 40)).sum() >= 2:
                return not self._misma_forma(antes, ahora, int(x), int(y))
        return False

    @staticmethod
    def _misma_forma(antes, ahora, x, y):
        """¿Es lo mismo, solo que terminó de aparecer? Un aviso que se aclara o se acomoda al abrirse
        cambia de color y unos píxeles de sitio, pero conserva el dibujo. Una zona lisa no prueba nada."""
        g = [cv2.cvtColor(q[max(0, y - 28):y + 28, max(0, x - 90):x + 90], cv2.COLOR_BGR2GRAY) for q in (antes, ahora)]
        m = g[0][12:-12, 12:-12]
        if min(m.shape, default=0) < 8 or m.std() < 3 or g[1].std() < 3:
            return False
        return float(cv2.matchTemplate(g[1], m, cv2.TM_CCOEFF_NORMED).max()) > 0.8

    def vigilar(self, f):
        self._vigias.append(f)
        return lambda: self._vigias.remove(f) if f in self._vigias else None

    def esperar(self, cond, limite):
        fin = time.monotonic() + limite
        with self._cv:
            while not cond():
                if self.error:
                    raise self.error
                falta = fin - time.monotonic()
                if falta <= 0 or not self._cv.wait(falta):
                    return bool(cond())
            return True

    def cambios_desde(self, t, area_min=1):
        """Cajas que cambiaron después de t."""
        return [c for c in list(self.recientes) if c[1] > t and c[3] >= area_min]

    def asentar(self, desde, quieto=0.08, sin_cambio=0.25, limite=3.0, area_min=2):
        """Espera a que la pantalla reaccione a algo hecho en `desde` y se quede quieta.

        Sustituye las pausas fijas: vuelve a los `quieto` s del último cambio, o a los
        `sin_cambio` s si nada se movió. Ignora parpadeos de cursor (area_min).
        Devuelve True si hubo cambio.
        """
        fin = desde + limite
        while True:
            ahora = time.monotonic()
            cs = self.cambios_desde(desde, area_min)
            meta = cs[-1][1] + quieto if cs else desde + sin_cambio
            if ahora >= meta or ahora >= fin:
                return bool(cs)
            with self._cv:
                self._cv.wait(min(meta, fin) - ahora)

    def vivo(self):
        """¿Sigue abierto el video? No sirve mirar hace cuánto llegó un fotograma: en una
        pantalla quieta GNOME no manda ninguno. Al cortarse sí avisa, por D-Bus y por GStreamer."""
        if self.error or self.sesion.cerrada:
            return False
        if self.tubo.get_bus().pop_filtered(Gst.MessageType.ERROR | Gst.MessageType.EOS):
            self.error = RuntimeError("se cortó el video")
            return False
        return True

    def cerrar(self):
        self.tubo.set_state(Gst.State.NULL)
