"""Ventana de prueba: un círculo rojo que salta a otro sitio con cada clic.
Mide, desde dentro de la app, cuánto pasa entre mostrarlo y recibir el clic."""
import json, random, sys, time
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk

META = int(sys.argv[1]); SALIDA = sys.argv[2]; R = 28
random.seed(7)
st = {"x": 300, "y": 300, "t": None, "ms": [], "fallos": 0}

def dibujar(_a, cr, w, h):
    cr.set_source_rgb(.96, .96, .96); cr.paint()
    cr.set_source_rgb(.86, .15, .15); cr.arc(st["x"], st["y"], R, 0, 6.2832); cr.fill()
    if st["t"] is None: st["t"] = time.monotonic()

def clic(_g, _n, x, y):
    if (x - st["x"])**2 + (y - st["y"])**2 > (R + 2)**2:
        st["fallos"] += 1; return
    st["ms"].append((time.monotonic() - st["t"]) * 1000)
    if len(st["ms"]) >= META:
        json.dump({"ms": st["ms"], "fallos": st["fallos"]}, open(SALIDA, "w")); app.quit(); return
    w, h = area.get_width(), area.get_height()
    st.update(x=random.randint(60, w - 60), y=random.randint(60, h - 60), t=None)
    area.queue_draw()

def abrir(a):
    global area
    v = Gtk.ApplicationWindow(application=a, title="Blanco")
    area = Gtk.DrawingArea(); area.set_draw_func(dibujar)
    g = Gtk.GestureClick(); g.connect("pressed", clic); area.add_controller(g)
    v.set_child(area); v.fullscreen(); v.present()

app = Gtk.Application(application_id="co.paracaidas.Blanco"); app.connect("activate", abrir); app.run([])
