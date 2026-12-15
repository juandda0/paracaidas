"""python -m paracaidas            panel con voz y texto
python -m paracaidas "orden"    una sola orden y termina"""
import argparse
import queue
import re
import signal
import sys
import threading
import time

from gi.repository import GLib

from .cerebro import buscar_claude, con_sesion
from .escritorio import SesionMutter, SesionPortal
from .historial import ABRIR, CERRAR, Historial
from .ojo import Ojo
from .piloto import POR_VOZ, REGISTRO, Piloto
from .voz import ALTO, LLAMADA

VENTANA = 12  # s que sigue escuchando después de «Claude» o de terminar una tarea


def abrir_sesion():
    import os
    if os.environ.get("PARACAIDAS_AISLADO") == "1" and not os.environ.get("PARACAIDAS_PORTAL"):
        return SesionMutter()
    print("Abriendo el video de la pantalla. Si GNOME pide permiso, enciende «Allow Remote Interaction» y pulsa Share.", flush=True)
    return SesionPortal()


def abrir():
    for intento in range(4):
        try:
            s = abrir_sesion()
            return s, Ojo(s)
        except (GLib.Error, RuntimeError):  # el servicio de permisos de GNOME se está reiniciando
            if intento == 3:
                raise RuntimeError("el servicio de permisos de GNOME no responde. Cierra Paracaídas, corre "
                                   "`systemctl --user restart xdg-desktop-portal` y ábrelo otra vez")
            time.sleep(1 + intento)


def salir_limpio(p):
    """Cerrar la sesión suelta cualquier tecla o botón, también si el programa falla."""
    for f in (p.cerrar, p.ojo.cerrar, p.s.cerrar):
        try:
            f()
        except Exception as e:
            print(f"al cerrar: {e}", file=sys.stderr)


def consola(a):
    s, ojo = abrir()
    p = Piloto(s, ojo, a.modelo, avisar=lambda t, d: print(f"  {t}: {d}", flush=True),
               preguntar=lambda q: input(f"{q}\n> ") if sys.stdin.isatty() else None, reabrir=abrir)
    for q in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(q, lambda *_: p.frenar("cerraste el programa"))
    try:
        print(p.hacer(a.orden) or "Detenido.")
    finally:
        salir_limpio(p)


def panel(a):
    from .panel import Panel, QApplication
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    s, ojo = abrir()
    ordenes, voz = queue.Queue(), {"v": None}
    SIN_ESPERA = REGISTRO.parent / "sin_espera"  # existe = el usuario apagó «Activarse al decir Claude»
    oreja = {"fija": False, "hasta": 0.0}  # fija: con el botón; hasta: despierto por la palabra
    carga = threading.Lock()

    hist = Historial()

    def avisar(tipo, d):
        w.sen.evento.emit(tipo, d)
        if tipo == "di" or (tipo == "termina" and d):
            anotar("yo", d)
        elif tipo == "freno":
            anotar("yo", f"Me detuve: {d}.")

    def anotar(quien, texto):
        w.sen.evento.emit("dicho", hist.agregar(quien, texto))

    def preguntar(q):
        caja = queue.Queue()
        avisar("pregunta", (q, caja))
        anotar("yo", q)
        while not p.manos.alto_total.is_set():
            try:
                r = caja.get(timeout=0.2)
                anotar("tu", {"Yes, do it.": "Sí, hazlo", "No, do not do it.": "No"}.get(r, r.removesuffix(POR_VOZ)))
                return r
            except queue.Empty:
                pass
        avisar("sin_pregunta", None)
        return None

    def pedir(t, voz=False):
        if ABRIR.match(t) or CERRAR.match(t):  # lo resuelve el PC: ni tokens ni espera
            avisar("chat", bool(ABRIR.match(t)))
            return
        if ALTO.match(t):
            if p.activo:
                p.frenar("lo pediste")
            return
        anotar("tu", t)
        if p.activo:
            avisar("ti", t)
            p.decir(t, voz)
        else:
            ordenes.put((t, voz))

    def obrero():
        while True:
            t, hablada = ordenes.get()
            avisar("empieza", t)
            try:
                r = p.hacer(t, voz=hablada)
            except Exception as e:  # se muestra en la interfaz; el programa sigue vivo
                r = f"Falló: {e}"
            avisar("termina", r)

    def despierto():
        return oreja["fija"] or time.monotonic() < oreja["hasta"]

    def oido(t):
        """Llega cada frase que se oye cerca. Dormido, todo lo que no sea «Claude» se descarta
        aquí mismo: no se guarda, no se muestra y no sale del equipo."""
        llamada = LLAMADA.match(t)
        if llamada:
            t = (llamada[1] or "").strip()
            despertar()
        elif not despierto() or (p.activo and not oreja["fija"]):
            # Trabajando, una conversación de fondo no debe cambiarle la tarea. Frenar sí pasa siempre.
            if p.activo and ALTO.match(t):
                avisar("oido", t)
            return
        if t:
            avisar("oido", t)

    def despertar():
        oreja["hasta"] = time.monotonic() + VENTANA
        avisar("mic", True)

    def mostrar_oreja():
        v = voz["v"]
        avisar("mic", False if not (v and v.escuchando) else True if despierto() else "espera")

    def estado_voz(e):
        if despierto():
            if e == "oyendo":  # no dormirse a mitad de una frase
                oreja["hasta"] = max(oreja["hasta"], time.monotonic() + VENTANA)
            avisar("voz", {"oyendo": "Te oigo…", "dudoso": "No te entendí, repite"}.get(e, "Escuchando"))

    def abrir_mic():
        with carga:
            if voz["v"] is None:
                avisar("voz", "Cargando voz…")
                from .voz import Voz
                voz["v"] = Voz(oido, estado=estado_voz)
            voz["v"].empezar()
        mostrar_oreja()

    def ajustar_mic():
        """Micrófono abierto si se está escuchando o si se espera la palabra; si no, cerrado."""
        if oreja["fija"] or not SIN_ESPERA.exists():
            threading.Thread(target=abrir_mic, daemon=True).start()
        else:
            if voz["v"]:
                voz["v"].parar()
            mostrar_oreja()

    def alternar_mic():
        oreja["fija"] = not despierto()
        oreja["hasta"] = 0.0
        ajustar_mic()

    def alternar_espera():
        SIN_ESPERA.parent.mkdir(parents=True, exist_ok=True)
        SIN_ESPERA.unlink() if SIN_ESPERA.exists() else SIN_ESPERA.touch()
        ajustar_mic()

    def velar():
        """Vuelve a dormirse tras VENTANA s sin hablarle. Trabajando, la cuenta no corre."""
        antes = False
        while True:
            time.sleep(0.3)
            if oreja["hasta"] and (p.activo or w._caja):
                oreja["hasta"] = time.monotonic() + VENTANA
            if antes and not despierto():
                oreja["hasta"] = 0.0
                mostrar_oreja()
            antes = despierto()

    p = Piloto(s, ojo, a.modelo, avisar=avisar, preguntar=preguntar, reabrir=abrir)
    w = Panel(pedir, p.frenar, alternar_mic, app.quit, al_mover=lambda c: setattr(p.ojo, "ignorar", c), historial=hist,
              al_espera=alternar_espera, usa_espera=lambda: not SIN_ESPERA.exists())
    w.show()
    threading.Thread(target=obrero, daemon=True).start()
    threading.Thread(target=velar, daemon=True).start()
    oreja["fija"] = a.voz
    ajustar_mic()
    # La mascota se redibuja sola, así que Python atiende estas señales en menos de 50 ms.
    for q in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(q, lambda *_: app.quit())
    try:
        app.exec()
    finally:
        salir_limpio(p)
        if voz["v"]:
            voz["v"].parar()


def main():
    ap = argparse.ArgumentParser(prog="paracaidas", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("orden", nargs="?")
    ap.add_argument("--modelo", default="claude-opus-5-5")
    ap.add_argument("--voz", action="store_true", help="empezar escuchando")
    ap.add_argument("--probar-voz", action="store_true", help="leer 10 frases y medir cuánto te entiende")
    a = ap.parse_args()
    if a.probar_voz:
        from .voz import probar
        return probar()
    if not con_sesion():
        sys.exit(f"Falta iniciar sesión con tu suscripción:\n  {buscar_claude()} auth login")
    consola(a) if a.orden else panel(a)


if __name__ == "__main__":
    main()
