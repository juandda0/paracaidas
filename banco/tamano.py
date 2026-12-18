"""El globo y la letra en cada tamaño: caben en pantalla, nada se corta y la mascota no se mueve. Fotos en $FOTOS."""
from comun import *
import cv2
os.environ["PARACAIDAS_MASCOTA"] = "publica"
from paracaidas import tamano
from paracaidas.panel import Panel, QApplication, QLabel
F = os.environ["FOTOS"]; app = QApplication([]); om = Ojo(persona())
class Hist: items = [(time.time(), "tu", "Abre Brave y busca vuelos a Bogotá para el viernes"), (time.time(), "yo", "Abrí Brave y busqué los vuelos. El más barato sale a las 6:40 de la mañana.")]; borrar = lambda s: None
w = Panel(lambda *a: None, lambda *a: None, lambda: None, lambda: None, historial=Hist()); w.show()
def correr(seg):
    t = time.monotonic()
    while time.monotonic() - t < seg: app.processEvents(); time.sleep(.01)
LARGO = "¿Envío este mensaje a Andrea por correo? «Hola, Andrea: te confirmo la reunión del jueves a las diez de la mañana. Llevo las páginas del museo listas para revisar.»"
def mascota(): q = w.mascota.mapToGlobal(w.mascota.rect().center()); return q.x(), q.y()
correr(1); base, mal = mascota(), 0
for k, n in tamano.TAMANOS.items():
    w.sen.evento.emit("tamano", 0); w._tamano(k); w.sen.evento.emit("pregunta", (LARGO, None)); w._ver_chat(False); w._decir(LARGO); w.resp.show(); w.entrada.show(); w._forma(); correr(.8); cv2.imwrite(f"{F}/tamano_{k}_globo.png", om.actual.bgr)
    d = app.primaryScreen().availableGeometry(); b = w.burbuja; fondo = b.mapToGlobal(b.rect().bottomRight()); r = w.resp.mapToGlobal(w.resp.rect().bottomRight())
    ok = [b.height() >= b.heightForWidth(b.width()), d.contains(fondo), d.contains(r), abs(mascota()[0] - base[0]) <= 1 and mascota()[1] == base[1], b.font().pixelSize() == round(14 * k), tamano.leer() == k]
    w.resp.hide(); w._ver_chat(True); correr(.6); cv2.imwrite(f"{F}/tamano_{k}_chat.png", om.actual.bgr); e = w.entrada.mapToGlobal(w.entrada.rect().bottomRight()); ok += [d.contains(e), len([q for q in w.chat.findChildren(QLabel) if q.text() in [i[2] for i in Hist.items]]) == 2]; w._ver_chat(False); mal += not all(ok)
    print(f"{n:11s} globo {b.width()}x{b.height()} letra {b.font().pixelSize()} px  {'BIEN' if all(ok) else 'MAL ' + str(ok)}", flush=True)
w._medir(1.0); w._caja = None; w.sen.evento.emit("tamano", 1); correr(.3); print("por voz, más grande:", w.k, "BIEN" if w.k == 1.25 else "MAL"); [w.sen.evento.emit("tamano", -1) for _ in range(5)]; correr(.3); print("en el mínimo:", w.k, repr(w.burbuja.text()), "| errores", mal, flush=True); os._exit(0)
