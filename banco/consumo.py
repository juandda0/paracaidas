"""CPU del programa abierto, sin hacer nada, a 1080p. Uso: TAM=1920x1080 X11=" " banco/correr.sh consumo.py"""
from comun import *
m = persona(); m.ancho, m.alto = 1920, 1080
if len(sys.argv) < 2:
    c = {}; h = threading.Thread(target=lambda: c.update(s=SesionPortal())); h.start(); time.sleep(5); dx, dy = 320, 140
    for x, y in ((890 + dx, 323 + dy), (927 + dx, 189 + dy)): m.mover(x, y); m.boton("izq", True); m.boton("izq", False); time.sleep(.8)
    h.join(10); c["s"].cerrar()
MOV = r"""
import gi; gi.require_version("Gtk","4.0"); from gi.repository import Gtk
def a(x):
    v=Gtk.ApplicationWindow(application=x); d=Gtk.DrawingArea(); n=[0]
    def f(_,c,w,h): c.set_source_rgb(1,1,1); c.paint(); c.set_source_rgb(.2,.3,.8); c.rectangle(n[0]%w,0,400,h); c.fill()
    d.set_draw_func(f); d.add_tick_callback(lambda *_: (n.__setitem__(0,n[0]+9), d.queue_draw(), True)[2]); v.set_child(d); v.maximize(); v.present()
x=Gtk.Application(application_id="co.p.M"); x.connect("activate",a); x.run([])
"""
open(os.environ["HOME"] + "/g.txt", "w").write("")
v = subprocess.Popen(["/usr/bin/python3", "-W", "ignore", "-c", MOV]); time.sleep(1)
p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "paracaidas"], cwd=AQ + "/..", env={**os.environ, "PARACAIDAS_PORTAL": "1", "HF_HOME": os.environ["REAL_HOME"] + "/.cache/huggingface", "PARACAIDAS_MIC": f"{sys.executable}|{AQ}/mic_falso.py|{os.environ['HOME']}/g.txt"}, stdout=subprocess.DEVNULL); time.sleep(16)
def hilos(): return {t: (open(f"/proc/{p.pid}/task/{t}/comm").read().strip(), sum(map(int, open(f"/proc/{p.pid}/task/{t}/stat").read().rsplit(")", 1)[1].split()[11:13]))) for t in os.listdir(f"/proc/{p.pid}/task")}
a = hilos(); time.sleep(10); b = hilos(); d = sorted(((v[1] - a.get(t, (0, 0))[1], v[0]) for t, v in b.items()), reverse=True)
print(f"CPU en reposo: {sum(q[0] for q in d) / 10:.0f} % de un núcleo | hilos: {[(n, f'{c/10:.0f}%') for c, n in d[:5]]} | RAM {int(open(f'/proc/{p.pid}/statm').read().split()[1]) * 4 // 1024} MB", flush=True)
p.send_signal(15); p.wait(10); os._exit(0)
