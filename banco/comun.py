"""Piezas compartidas del banco. Todo corre dentro del GNOME aislado."""
import os, re, subprocess, sys, threading, time
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQ, ".."))
from paracaidas.escritorio import SesionMutter, SesionPortal
from paracaidas.ojo import Ojo
LOG = os.environ["PARACAIDAS_LOG_GNOME"]

def persona():
    """Otro mouse y teclado, como los tuyos. Cierra la vista de actividades."""
    m = SesionMutter(); m.ancho, m.alto = 1280, 800
    m.tecla(0xFF1B, True); m.tecla(0xFF1B, False); time.sleep(1); return m

def portal(m):
    """Abre la misma vía del escritorio real y acepta el diálogo la primera vez."""
    from paracaidas.escritorio import TOKEN
    if TOKEN.exists(): return SesionPortal()
    c = {}; h = threading.Thread(target=lambda: c.update(s=SesionPortal())); h.start(); time.sleep(5)
    for x, y in ((890, 323), (927, 189)): m.mover(x, y); m.boton("izq", True); m.boton("izq", False); time.sleep(.8)
    h.join(10); return c["s"]

def trabadas(): return open(LOG, errors="replace").read().count("Received multiple virtual")

HOJA = r"""
import gi,sys; gi.require_version("Gtk","4.0"); from gi.repository import Gtk
def a(x):
    v=Gtk.ApplicationWindow(application=x); b=Gtk.Box(orientation=1); t=Gtk.TextView(vexpand=True); z=Gtk.Button(label="zona",height_request=160); n=[0]
    b.append(t); b.append(z); v.set_child(b); v.maximize(); v.present(); t.grab_focus()
    def g(*_): u=t.get_buffer(); open(sys.argv[1],"w").write(str(n[0])+"\n"+u.get_text(u.get_start_iter(),u.get_end_iter(),True))
    def c(*_): n[0]+=1; g(); t.grab_focus()
    z.connect("clicked",c); t.get_buffer().connect("changed",g); g()
x=Gtk.Application(application_id="co.p.H"); x.connect("activate",a); x.run([])
"""
SAL = os.environ["HOME"] + "/hoja.txt"
def hoja(): p = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", "-c", HOJA, SAL]); time.sleep(2); return p
def leer():
    for _ in range(50):  # la app reescribe el archivo: puede pillarse vacío
        n, _, t = open(SAL).read().partition("\n")
        if n: return int(n), t
        time.sleep(.01)

def teclado_sano(m):
    """Con el otro teclado: ¿responden todas las letras, números y el clic?"""
    q = "abcdefghijklmnopqrstuvwxyz1234567890"
    def tocar(*ks):
        for k in ks: m.tecla(k, True)
        for k in reversed(ks): m.tecla(k, False)
    m.mover(640, 200); time.sleep(.1); m.boton("izq", True); m.boton("izq", False); time.sleep(.2); tocar(0xFFE3, 0x61); tocar(0xFF08); time.sleep(.2)
    for c in q: tocar(ord(c)); time.sleep(.004)
    time.sleep(.3); n0, t = leer(); m.mover(640, 730); m.boton("izq", True); m.boton("izq", False); time.sleep(.3); n1, _ = leer()
    faltan = [c for c in q if c not in t]; return t == q and n1 == n0 + 1, f"faltan {faltan or 'ninguna'}; mayúsculas pegadas: {t != t.lower()}; clic {'bien' if n1 == n0 + 1 else 'MUERTO'}"
