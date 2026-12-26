"""python -m paracaidas            panel con voz y texto
python -m paracaidas "orden"    una sola orden y termina"""
import argparse
import os
import queue
import re
import signal
import subprocess
import sys
import threading
import time

from gi.repository import GLib

from . import memoria, modelos, tamano
from .dibujo import BORRAR
from .escritorio import SesionMutter, SesionPortal
from .historial import ABRIR, CERRAR, Historial
from .ojo import Ojo
from .piloto import POR_VOZ, REGISTRO, Piloto
from .voz import ALTO, CALLAR, LLAMADA, PALABRAS, vocabulario

VENTANA = 12  # s que sigue escuchando después de «Claude» o de terminar una tarea
SIN_PROBAR = "No está medido con este motor: puede enviar o borrar sin preguntarte. Vigílalo."
SIN_MODELO = f"""No hay ningún modelo que usar. Elige una:
  - Claude con tu suscripción: instala el CLI `claude` y corre `claude auth login`.
  - Un modelo abierto o de otra empresa: paracaidas --modelo ollama:NOMBRE (o {', '.join(k for k in modelos.PUERTAS if k != 'ollama')}).
  - Otra suscripción, por su CLI: paracaidas --modelo {' | '.join(modelos.AGENTES)}.
  - O descríbelo en {modelos.PROPIOS} (ver README)."""


def abrir_sesion():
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
    app = QApplication(["paracaidas"])  # sin nombre, GNOME la muestra como «Unknown»
    app.setApplicationName("paracaidas")
    app.setQuitOnLastWindowClosed(False)
    s, ojo = abrir()
    ordenes, voz = queue.Queue(), {"v": None}
    # Despertar al oír «Claude» viene apagado: deja el micrófono siempre abierto. Se enciende en el
    # menú (y se recuerda), o con PARACAIDAS_ESPERA=1 solo para esa vez.
    CON_ESPERA = REGISTRO.parent / "con_espera"

    def usa_espera():
        return CON_ESPERA.exists() or os.environ.get("PARACAIDAS_ESPERA") == "1"

    oreja = {"fija": False, "hasta": 0.0}  # fija: con el botón; hasta: despierto por la palabra
    carga = threading.Lock()

    hist = Historial()

    def avisar(tipo, d):
        w.sen.evento.emit(tipo, d)
        if tipo in ("di", "turno") or (tipo == "termina" and d):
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
        if CALLAR.match(t):
            callar()
            return
        if tamano.MAS.match(t) or tamano.MENOS.match(t):
            avisar("tamano", 1 if tamano.MAS.match(t) else -1)
            return
        if BORRAR.match(t) and not p.ocupado:
            avisar("dibujo", ("clear",))
            return
        if ALTO.match(t):
            if p.ocupado:
                p.frenar("lo pediste")
            return
        anotar("tu", t)
        if p.ocupado:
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

    def callar():
        """«Deja de escuchar»: apaga el micrófono; si está trabajando, sigue con lo suyo."""
        if not despierto():
            return
        oreja["fija"], oreja["hasta"] = False, 0.0
        ajustar_mic()
        avisar("aviso", "Dejé de escuchar." + (" Di «Claude» para volver." if usa_espera() else ""))

    def editar_palabras():
        vocabulario()  # crea el archivo si no existe
        subprocess.Popen(["xdg-open", str(PALABRAS)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def oido(t):
        """Llega cada frase que se oye cerca. Dormido, todo lo que no sea «Claude» se descarta
        aquí mismo: no se guarda, no se muestra y no sale del equipo."""
        llamada = LLAMADA.match(t)
        if llamada:
            t = (llamada[1] or "").strip()
            despertar()
        elif not despierto() or (p.activo and not oreja["fija"]):
            # Trabajando, una conversación de fondo no debe cambiarle la tarea. Frenar sí pasa siempre.
            if p.ocupado and ALTO.match(t):
                avisar("oido", t)
            return
        if CALLAR.match(t):  # aquí, y no en pedir(): no es la respuesta a una pregunta pendiente
            callar()
        elif t:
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
        if oreja["fija"] or usa_espera():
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
        CON_ESPERA.parent.mkdir(parents=True, exist_ok=True)
        CON_ESPERA.unlink() if CON_ESPERA.exists() else CON_ESPERA.touch()
        ajustar_mic()

    def elegir_modelo(m):
        """Devuelve qué decirle al usuario."""
        if f := modelos.falta(m):
            return f
        p.elegido = m
        modelos.guardar(m)
        return f"Desde la próxima orden uso {modelos.nombre(m)}." + ("" if modelos.probado(m) else " " + SIN_PROBAR)

    def olvidar():
        p.recetas.borrar()
        memoria.borrar()
        avisar("aviso", "Olvidé los pasos y los juegos que había aprendido.")

    def velar():
        """Vuelve a dormirse tras VENTANA s sin hablarle. Trabajando, la cuenta no corre."""
        antes = False
        while True:
            time.sleep(0.3)
            if oreja["hasta"] and (p.ocupado or w._caja):
                oreja["hasta"] = time.monotonic() + VENTANA
            if antes and not despierto():
                oreja["hasta"] = 0.0
                mostrar_oreja()
            antes = despierto()

    p = Piloto(s, ojo, a.modelo, avisar=avisar, preguntar=preguntar, reabrir=abrir)
    w = Panel(pedir, p.frenar, alternar_mic, app.quit, al_mover=lambda c: setattr(p.ojo, "ignorar", c), historial=hist,
              al_espera=alternar_espera, usa_espera=usa_espera,
              al_modelo=elegir_modelo, usa_modelo=lambda: p.elegido, al_palabras=editar_palabras, al_olvidar=olvidar)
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
    ap.add_argument("--modelo", type=modelos.resolver, metavar="MODELO",
                    help=f"solo por esta vez: {', '.join(modelos.MODELOS)}; puerta:modelo (ollama:qwen2.5vl:7b, openrouter:…); "
                         f"{', '.join(modelos.AGENTES)}; o un bloque de modelos.toml. Sin esto, el último que elegiste en el menú")
    ap.add_argument("--voz", action="store_true", help="empezar escuchando")
    ap.add_argument("--probar-voz", action="store_true", help="leer 10 frases y medir cuánto te entiende")
    a = ap.parse_args()
    a.modelo = a.modelo or modelos.leer()
    if a.probar_voz:
        from .voz import probar
        return probar()
    if not a.modelo:
        sys.exit(SIN_MODELO)
    if f := modelos.falta(a.modelo):
        sys.exit(f)
    if not modelos.probado(a.modelo):
        print(f"{modelos.nombre(a.modelo)}: {SIN_PROBAR}", flush=True)
    consola(a) if a.orden else panel(a)


if __name__ == "__main__":
    main()
