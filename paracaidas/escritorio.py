"""Acceso al escritorio GNOME: video en vivo (PipeWire) + mouse y teclado.

Dos formas de abrirlo, con la misma interfaz:
  SesionPortal  escritorio real. GNOME muestra un diálogo y tú decides; el
                indicador de la barra superior corta todo cuando quieras.
  SesionMutter  solo para el GNOME aislado de pruebas (banco/).
"""
import os
import secrets
import select
import threading
import time
from pathlib import Path

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

BOTON = {"izq": 0x110, "der": 0x111, "medio": 0x112}
TOKEN = Path(GLib.get_user_state_dir()) / "paracaidas" / "permiso"

_bucle = None


def _asegurar_bucle():
    """Un único bucle GLib en segundo plano para recibir señales D-Bus."""
    global _bucle
    if _bucle is None:
        _bucle = GLib.MainLoop()
        threading.Thread(target=_bucle.run, daemon=True, name="glib").start()


class _Base:
    """Entrada común. Las subclases implementan _notificar()."""

    ancho = alto = 0
    cerrada = False
    _mouse_listo = False

    def __init__(self):
        _asegurar_bucle()
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.ultima_entrada = 0.0  # reloj monotónico de nuestro último evento
        self._abajo = set()  # botones y teclas pulsados, para soltarlos al frenar
        self.cerrojo = threading.RLock()  # el freno no puede partir un clic en dos

    def _llamar(self, destino, ruta, interfaz, metodo, firma=None, args=(), ret=None):
        r = self.bus.call_sync(
            destino, ruta, interfaz, metodo,
            GLib.Variant(firma, args) if firma else None,
            GLib.VariantType(ret) if ret else None,
            Gio.DBusCallFlags.NONE, 10_000, None)
        return r.unpack() if r else None

    # -- mouse
    def mover(self, x, y):
        x = min(max(float(x), 0.0), self.ancho - 1)
        y = min(max(float(y), 0.0), self.alto - 1)
        self.ultima_entrada = time.monotonic()
        self._mover(x, y)
        if not self._mouse_listo:
            # Si el equipo no tenía mouse, las apps tardan en enterarse de que ya hay uno
            # y el primer clic se pierde. Solo ocurre una vez por sesión.
            time.sleep(0.3)
            self._mover(x - 1 if x > 1 else x + 1, y)
            self._mover(x, y)
            self._mouse_listo = True

    def boton(self, nombre, abajo):
        cod = BOTON[nombre]
        with self.cerrojo:
            if abajo == (("b", cod) in self._abajo):
                return  # el freno ya lo soltó
            self._cambiar(("b", cod), abajo)

    def rueda(self, pasos, horizontal=False):
        self.ultima_entrada = time.monotonic()
        self._rueda(1 if horizontal else 0, int(pasos))

    # -- teclado
    def tecla(self, keysym, abajo):
        with self.cerrojo:
            if abajo == (("k", keysym) in self._abajo):
                return
            self._cambiar(("k", keysym), abajo)

    def combinar(self, ks):
        """Pulsa en orden y suelta al revés, pase lo que pase en medio."""
        with self.cerrojo:
            try:
                for k in ks:
                    self.tecla(k, True)
            finally:
                for k in reversed(ks):
                    self.tecla(k, False)

    def _cambiar(self, que, abajo):
        """Se anota antes de pulsar y se borra después de soltar: si el envío falla a
        medias, queda anotada y soltar_todo() la libera."""
        self.ultima_entrada = time.monotonic()
        if abajo:
            self._abajo.add(que)
        (self._boton if que[0] == "b" else self._tecla)(que[1], abajo)
        if not abajo:
            self._abajo.discard(que)

    # -- portapapeles (para texto que el teclado activo no puede producir)
    MIMES = ["text/plain;charset=utf-8", "text/plain", "UTF8_STRING"]

    def pegar(self, txt):
        """Pega con Ctrl+V y devuelve después lo que el usuario tenía copiado."""
        if self._devolver:
            self._devolver.cancel()
        elif not self._mio:  # si es nuestro, ya servimos lo que el usuario había copiado
            self._previo = self._leer_portapapeles()
        self._ofrecer(txt)
        # GNOME lee el portapapeles apenas cambia; esa lectura no es la de la app.
        self._entregado.wait(0.2)
        self._entregado.clear()
        self.combinar([0xFFE3, 0x76])
        ok = self._entregado.wait(1.0)
        self._devolver = threading.Timer(0.5, self._restaurar)
        self._devolver.daemon = True
        self._devolver.start()
        return ok

    _devolver = _previo = _entregado = None
    _hay_texto = False  # hay texto copiado por otra app
    _mio = False  # el portapapeles lo estamos sirviendo nosotros

    def _ajena(self, params):
        """En el portal, las señales de todas las sesiones llegan al mismo objeto."""
        p = params.unpack()
        return self.cerrada or (p and isinstance(p[0], str) and p[0].startswith("/") and p[0] != self._s)

    def _dueno(self, _c, _r, _o, _i, _s, params):
        if self._ajena(params):
            return
        op = {k.replace("-", "_"): v for k, v in params.unpack()[-1].items()}
        self._mio = bool(op.get("session_is_owner"))
        if self._mio:
            self._hay_texto = False
            return
        m = op.get("mime_types") or ()
        m = m[0] if m and isinstance(m[0], (list, tuple)) else m
        self._hay_texto = self.MIMES[0] in m

    def _restaurar(self):
        self._devolver = None
        if self._previo and not self.cerrada:
            self._ofrecer(self._previo)

    def _ofrecer(self, txt):
        self._texto, self._entregado = txt.encode(), threading.Event()
        self._mio, self._hay_texto = True, False  # sin esperar el aviso, que llega después
        self._publicar()

    def _transferir(self, _c, _r, _o, _i, _s, params):
        if self._ajena(params) or self._entregado is None:
            return
        _mime, serie = params.unpack()[-2:]
        try:
            fd = self._con_fd(*self._args_escribir(serie))
            os.set_blocking(fd, True)
            with os.fdopen(fd, "wb") as f:
                f.write(self._texto)
            self._hecho(serie, True)
        except (OSError, GLib.Error):
            try:
                self._hecho(serie, False)
            except GLib.Error:
                pass  # la sesión se cerró a mitad del pegado
        self._entregado.set()

    def _leer_portapapeles(self):
        # Una lectura fallida (vacío, o propio) tumba xdg-desktop-portal-gnome 48 y con él
        # la sesión: solo se lee cuando GNOME avisó que otra app copió texto.
        if not self._hay_texto:
            return None
        # La tubería llega en modo no bloqueante: hay que esperar cada trozo. Si el dueño
        # del portapapeles no contesta pronto, se sigue sin guardar lo anterior.
        try:
            fd = self._con_fd(*self._args_leer(self.MIMES[0]))
        except GLib.Error:
            return None  # vacío, o algo que no es texto
        datos, fin = b"", time.monotonic() + 0.3
        try:
            while len(datos) < 5_000_000:
                if not select.select([fd], [], [], max(0, fin - time.monotonic()))[0]:
                    return None
                if not (d := os.read(fd, 65536)):
                    return datos.decode(errors="ignore") or None
                datos += d
            return None
        except OSError:
            return None
        finally:
            os.close(fd)

    def _con_fd(self, destino, ruta, interfaz, metodo, firma, args):
        res, fds = self.bus.call_with_unix_fd_list_sync(
            destino, ruta, interfaz, metodo, GLib.Variant(firma, args), GLib.VariantType("(h)"),
            Gio.DBusCallFlags.NONE, 1000, None, None)
        return fds.get(res.unpack()[0])

    def soltar_todo(self):
        with self.cerrojo:
            for que in list(self._abajo):
                for _ in range(2):
                    try:
                        self._cambiar(que, False)
                        break
                    except (GLib.Error, PermissionError):
                        pass  # si la sesión ya se cerró, GNOME soltó todo al cerrarla
            self._abajo.clear()


class SesionMutter(_Base):
    """API interna de Mutter. Solo se usa dentro del GNOME aislado del banco."""

    RD, SC = "org.gnome.Mutter.RemoteDesktop", "org.gnome.Mutter.ScreenCast"

    def __init__(self, conector="Meta-0"):
        super().__init__()
        if os.environ.get("PARACAIDAS_AISLADO") != "1":
            raise RuntimeError("SesionMutter es solo para el escritorio de pruebas")
        self.fd = None
        self._s, = self._llamar(self.RD, "/org/gnome/Mutter/RemoteDesktop", self.RD, "CreateSession")
        sid, = self._llamar(self.RD, self._s, "org.freedesktop.DBus.Properties", "Get",
                            "(ss)", (self.RD + ".Session", "SessionId"))
        sc, = self._llamar(self.SC, "/org/gnome/Mutter/ScreenCast", self.SC, "CreateSession",
                           "(a{sv})", ({"remote-desktop-session-id": GLib.Variant("s", sid)},))
        self._flujo, = self._llamar(self.SC, sc, self.SC + ".Session", "RecordMonitor",
                                    "(sa{sv})", (conector, {"cursor-mode": GLib.Variant("u", 0)}))
        listo = threading.Event()

        def nodo(_c, _r, _o, _i, _s, params):
            self.nodo = params.unpack()[0]
            listo.set()

        self.bus.signal_subscribe(self.SC, self.SC + ".Stream", "PipeWireStreamAdded",
                                  self._flujo, None, Gio.DBusSignalFlags.NONE, nodo)
        self._llamar(self.RD, self._s, self.RD + ".Session", "Start")
        self.bus.signal_subscribe(self.RD, self.RD + ".Session", "SelectionOwnerChanged", self._s,
                                  None, Gio.DBusSignalFlags.NONE, self._dueno)
        self._llamar(self.RD, self._s, self.RD + ".Session", "EnableClipboard", "(a{sv})", ({},))
        self.bus.signal_subscribe(self.RD, self.RD + ".Session", "SelectionTransfer", self._s,
                                  None, Gio.DBusSignalFlags.NONE, self._transferir)
        if not listo.wait(10):
            raise RuntimeError("Mutter no entregó el flujo de video")

    def _n(self, metodo, firma, args):
        # Sin esperar respuesta: una ida y vuelta por evento sumaría latencia.
        self.bus.call(self.RD, self._s, self.RD + ".Session", metodo, GLib.Variant(firma, args),
                      None, Gio.DBusCallFlags.NONE, -1, None, None)

    def _mover(self, x, y): self._n("NotifyPointerMotionAbsolute", "(sdd)", (self._flujo, x, y))
    def _boton(self, c, a): self._n("NotifyPointerButton", "(ib)", (c, a))
    def _rueda(self, eje, p): self._n("NotifyPointerAxisDiscrete", "(ui)", (eje, p))
    def _tecla(self, k, a): self._n("NotifyKeyboardKeysym", "(ub)", (k, a))
    def _args_escribir(self, serie): return self.RD, self._s, self.RD + ".Session", "SelectionWrite", "(u)", (serie,)
    def _args_leer(self, mime): return self.RD, self._s, self.RD + ".Session", "SelectionRead", "(s)", (mime,)
    def _hecho(self, serie, ok): self._n("SelectionWriteDone", "(ub)", (serie, ok))

    def _publicar(self):
        self._llamar(self.RD, self._s, self.RD + ".Session", "SetSelection", "(a{sv})",
                     ({"mime-types": GLib.Variant("as", self.MIMES)},))

    def cerrar(self):
        self.soltar_todo()
        self.cerrada = True


class SesionPortal(_Base):
    """Portal oficial de escritorio remoto (el mismo permiso que pide una videollamada)."""

    P, RUTA = "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop"
    RD, SC = "org.freedesktop.portal.RemoteDesktop", "org.freedesktop.portal.ScreenCast"
    CB = "org.freedesktop.portal.Clipboard"

    def __init__(self):
        super().__init__()
        r = self._pedir(self.RD, "CreateSession", "(a{sv})", (),
                        {"session_handle_token": GLib.Variant("s", "p" + secrets.token_hex(6))})
        self._s = r["session_handle"]
        self.bus.signal_subscribe(self.P, "org.freedesktop.portal.Session", "Closed", self._s,
                                  None, Gio.DBusSignalFlags.NONE, self._al_cerrar)
        op = {"types": GLib.Variant("u", 1 | 2), "persist_mode": GLib.Variant("u", 2)}
        if TOKEN.exists():
            op["restore_token"] = GLib.Variant("s", TOKEN.read_text().strip())
        self._pedir(self.RD, "SelectDevices", "(oa{sv})", (self._s,), op)
        self._pedir(self.SC, "SelectSources", "(oa{sv})", (self._s,),
                    {"types": GLib.Variant("u", 1), "cursor_mode": GLib.Variant("u", 1)})
        self._llamar(self.P, self.RUTA, self.CB, "RequestClipboard", "(oa{sv})", (self._s, {}))
        self.bus.signal_subscribe(self.P, self.CB, "SelectionOwnerChanged", self.RUTA, None,
                                  Gio.DBusSignalFlags.NONE, self._dueno)
        self.bus.signal_subscribe(self.P, self.CB, "SelectionTransfer", self.RUTA, None,
                                  Gio.DBusSignalFlags.NONE, self._transferir)
        r = self._pedir(self.RD, "Start", "(osa{sv})", (self._s, ""), {}, espera=180)
        if r.get("devices", 0) & 3 != 3:
            raise PermissionError("No se concedió el control de mouse y teclado")
        if r.get("restore_token"):
            TOKEN.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            TOKEN.touch(mode=0o600)
            TOKEN.write_text(r["restore_token"])
        self.nodo, prop = r["streams"][0]
        self.ancho, self.alto = prop.get("size", (0, 0))
        res, fds = self.bus.call_with_unix_fd_list_sync(
            self.P, self.RUTA, self.SC, "OpenPipeWireRemote",
            GLib.Variant("(oa{sv})", (self._s, {})), GLib.VariantType("(h)"),
            Gio.DBusCallFlags.NONE, 10_000, None, None)
        self.fd = fds.get(res.unpack()[0])

    def _al_cerrar(self, *_):
        self.cerrada = True

    def _pedir(self, interfaz, metodo, firma, args, opciones, espera=30):
        """Los portales responden con una señal en un objeto Request."""
        ficha = "p" + secrets.token_hex(6)
        yo = self.bus.get_unique_name()[1:].replace(".", "_")
        ruta = f"/org/freedesktop/portal/desktop/request/{yo}/{ficha}"
        caja, listo = {}, threading.Event()

        def resp(_c, _r, _o, _i, _s, params):
            caja["cod"], caja["res"] = params.unpack()
            listo.set()

        sub = self.bus.signal_subscribe(self.P, "org.freedesktop.portal.Request", "Response",
                                        ruta, None, Gio.DBusSignalFlags.NONE, resp)
        try:
            op = dict(opciones, handle_token=GLib.Variant("s", ficha))
            self._llamar(self.P, self.RUTA, interfaz, metodo, firma, (*args, op))
            if not listo.wait(espera):
                raise TimeoutError(f"{metodo}: nadie respondió el diálogo de permiso")
        finally:
            self.bus.signal_unsubscribe(sub)
        if caja["cod"] == 1:
            raise PermissionError("Cancelaste el permiso de GNOME")
        if caja["cod"]:
            raise RuntimeError(f"GNOME no pudo completar {metodo}")  # p. ej. se está reiniciando
        return caja["res"]

    def _n(self, metodo, firma, args):
        if self.cerrada:
            raise PermissionError("La sesión se cerró desde GNOME")
        # El portal atiende cada llamada en un hilo distinto: sin esperar la respuesta,
        # las teclas y los clics llegan en desorden (Shift se suelta antes que la letra).
        with self.cerrojo:
            self.bus.call_sync(self.P, self.RUTA, self.RD, metodo, GLib.Variant(firma, args),
                               None, Gio.DBusCallFlags.NONE, 2000, None)
            self.ultima_entrada = time.monotonic()

    def _mover(self, x, y): self._n("NotifyPointerMotionAbsolute", "(oa{sv}udd)", (self._s, {}, self.nodo, x, y))
    def _boton(self, c, a): self._n("NotifyPointerButton", "(oa{sv}iu)", (self._s, {}, c, int(a)))
    def _rueda(self, eje, p): self._n("NotifyPointerAxisDiscrete", "(oa{sv}ui)", (self._s, {}, eje, p))
    def _tecla(self, k, a): self._n("NotifyKeyboardKeysym", "(oa{sv}iu)", (self._s, {}, k, int(a)))
    def _args_escribir(self, serie): return self.P, self.RUTA, self.CB, "SelectionWrite", "(ou)", (self._s, serie)
    def _args_leer(self, mime): return self.P, self.RUTA, self.CB, "SelectionRead", "(os)", (self._s, mime)

    def _hecho(self, serie, ok):
        self._llamar(self.P, self.RUTA, self.CB, "SelectionWriteDone", "(oub)", (self._s, serie, ok))

    def _publicar(self):
        self._llamar(self.P, self.RUTA, self.CB, "SetSelection", "(oa{sv})",
                     (self._s, {"mime_types": GLib.Variant("as", self.MIMES)}))

    def cerrar(self):
        self.soltar_todo()
        self.cerrada = True
        try:
            self._llamar(self.P, self._s, "org.freedesktop.portal.Session", "Close")
        except GLib.Error:
            pass
