"""¿Qué frases cambian el tamaño del globo, y cuáles no porque hablan de otro texto? Sin escritorio ni Claude:
.venv/bin/python banco/frases.py. Con REAL=1 y correr.sh: lo que el patrón no reconoce, ¿lo resuelve Claude? MODELO=… para elegir."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from paracaidas import tamano as T
MAS = """Puedes hacer el texto que me botas mas grande por favor.|haz el globo más grande|más grande el texto|pon la letra más grande|¿Me puedes hacer el texto más grande?
¿Podrías poner el globo de texto más grande?|hazme la letra más grande|quiero que el texto sea más grande|agranda el globo|make the text bigger|el texto que me muestras más grande|quiero el texto más grande"""
MENOS = "haz el globo de texto más pequeño|puedes hacer el texto que me sale más pequeño|pon la letra más pequeña|encoge el texto"
NO = """haz más grande el título del documento|pon el texto de la página más grande|haz el texto del correo más grande|haz el texto que dice Hola más grande|pon la letra del título más grande
el texto que seleccioné más grande|haz el texto que me mandó Ana más grande|escribe un texto más grande sobre el museo|haz la ventana más grande"""
mal = 0
for frases, debe in ((MAS, (True, False)), (MENOS, (False, True)), (NO, (False, False))):
    for f in frases.replace("\n", "|").split("|"):
        if (bool(T.MAS.match(f)), bool(T.MENOS.match(f))) != debe: mal += 1; print("MAL ", f)
print("patrón:", "BIEN" if not mal else f"{mal} mal", flush=True)
if os.environ.get("REAL"):
    from comun import *
    from paracaidas.piloto import Piloto
    m = persona(); s = portal(m); o = Ojo(s); h = hoja(); ev = []
    P = Piloto(s, o, os.environ.get("MODELO", "claude-opus-5-5"), avisar=lambda t, d: ev.append((t, d))); P._vigilar_usuario = False; P._anotar_consumo = lambda: None
    for f, debe in (("No alcanzo a leer lo que me escribes, está muy chiquito", 1), ("Tus mensajes se ven enormes, bájales un poco", -1), ("¿Qué dice el botón de abajo?", 0)):
        ev.clear(); P.historial = []; r = P.hacer(f, 4, True); d = [x for t, x in ev if t == "tamano"]
        ok = bool(d) and all(x == debe for x in d) if debe else not d; mal += not ok; print("BIEN" if ok else "MAL ", f, d, "->", r, flush=True)
    h.kill()
sys.stdout.flush(); os._exit(mal > 0)
