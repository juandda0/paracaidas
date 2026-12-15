"""Tarea real de varios pasos: llenar un formulario, guardar y confirmar un diálogo que tarda en salir."""
import json, sys, time, gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk
SALIDA = sys.argv[1]; t0 = time.monotonic()
def abrir(a):
    v = Gtk.ApplicationWindow(application=a, title="Registro de cliente"); b = Gtk.Box(orientation=1, spacing=10, margin_top=24, margin_start=40, margin_end=40)
    campos = {}
    for n in ("Nombre", "Correo", "Ciudad", "Teléfono"):
        b.append(Gtk.Label(label=n, xalign=0)); e = Gtk.Entry(); campos[n] = e; b.append(e)
    b.append(Gtk.Label(label="Plan", xalign=0)); plan = Gtk.DropDown.new_from_strings(["Básico", "Estándar", "Premium"]); b.append(plan)
    ch = Gtk.CheckButton(label="Enviar factura por correo"); b.append(ch); g = Gtk.Button(label="Guardar", halign=1); b.append(g); est = Gtk.Label(label="", xalign=0); b.append(est)
    def confirmar(_):
        json.dump({"seg": time.monotonic() - t0, **{k: e.get_text() for k, e in campos.items()}, "Plan": plan.get_selected_item().get_string(), "Factura": ch.get_active()}, open(SALIDA, "w"), ensure_ascii=False)
        d.close(); est.set_label("Cliente registrado correctamente")
    def dialogo():
        global d
        d = Gtk.Window(title="Confirmar", transient_for=v, modal=True, default_width=360); x = Gtk.Box(orientation=1, spacing=16, margin_top=20, margin_bottom=20, margin_start=20, margin_end=20)
        x.append(Gtk.Label(label="¿Registrar este cliente?")); o = Gtk.Button(label="Confirmar registro"); o.connect("clicked", confirmar); x.append(o); d.set_child(x); d.present(); return False
    g.connect("clicked", lambda _: (est.set_label("Validando…"), GLib.timeout_add(700, dialogo)))
    v.set_child(b); v.maximize(); v.present()
app = Gtk.Application(application_id="co.paracaidas.Formulario"); app.connect("activate", abrir); app.run([])
