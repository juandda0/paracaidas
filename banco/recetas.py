"""Qué tareas aprende, cuáles no, y a cuáles les sirve lo aprendido. Sin escritorio ni Claude: .venv/bin/python banco/recetas.py"""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from paracaidas.recetas import Recetas, limpiar
mal = 0
def ver(n, ok, d=""): global mal; mal += not ok; print("BIEN" if ok else "MAL ", n, d, flush=True)
A = Path(tempfile.mkdtemp()) / "a.json"; R = Recetas(A); L = ["k super", "w", "t brave", "k enter", "w"]
R.aprender("Abre Brave.", L, "Listo, Brave está abierto.", 5); R.aprender("Puedes abrir mi último proyecto en IntelliJ.", ["k super", "t intellij", "k enter", "w", "c 300 200"], "Listo.", 9)
R.aprender("Entra a mi historial de YouTube y pon el último video", ["k ctrl+l", "t youtube.com/feed/history", "k enter", "w", "c 400 300"], "Listo.", 12)
for o, debe in (("¿Puedes por favor abrir Brave?", "Abre Brave."), ("abre IntelliJ en mi último proyecto.", "Puedes abrir mi último proyecto en IntelliJ."), ("Pon el último video de mi historial de YouTube", "Entra a mi historial de YouTube y pon el último video"),
                ("Cierra Brave, por favor.", None), ("Abre Blender.", None), ("Pausa el video.", None), ("Dale, juega.", None), ("No.", None)):
    v = [d["orden"] for d in R.buscar(o)]; ver(f"«{o}»", v == ([debe] if debe else []), v)
n = len(R.items)
for o in ("Dale, mándaselo.", "Envíale el repo a Ana", "Sí, mandalo.", "Responde a Ana que listo. Envíalo sin preguntarme.", "Elimina esa pestaña", "Escríbele a Jesús", "Escribirle a Jesús Carrascal", "Dile que sí", "Compra los audífonos", "Paga la factura", "Acepta los términos", "Send it to Ana", "Publícalo", "Contéstale que no puedo"):
    R.aprender(o, L, "Listo.", 3); ver(f"no aprende «{o}»", len(R.items) == n); R.items = R.items[:n]
R.aprender("Abre el correo", L, "No pude abrirlo.", 3); R.aprender("Hola, ¿cómo estás?", [], "Bien", 1); ver("ni lo que no pudo, ni lo que no hizo nada", len(R.items) == n)
R.aprender("Abre Spotify", L, "Listo.", 4); R.queja("No, ese no."); ver("si te quejas enseguida, lo olvida", len(R.items) == n)
R.aprender("Abre Brave", L + ["c 1 1"], "Listo.", 20); ver("conserva la ruta más rápida", [d["seg"] for d in R.buscar("abre brave")] == [5])
p = limpiar(["c 10 20", "t mi clave es 1234", "k ctrl+l", "t claude.ai/new", "t hola mundo", "box 1 2 3 4"], "escribe hola mundo"); ver("sin posiciones ni textos tuyos", p == ["c ? ?", "t (the text of that order)", "k ctrl+l", "t claude.ai/new", "t hola mundo"], p)
p = limpiar("k super | t ajustes | k enter | w | c Sistema | c Acerca de 300 200 | t la clave es 77".split("|"), "versión del sistema"); ver("ruta con nombres", p == ["k super", "t ajustes", "k enter", "w", "c Sistema", "c Acerca de", "t (the text of that order)"], p)
ver("se guarda y se lee de nuevo, solo para ti", Recetas(A).items == R.items and oct(A.stat().st_mode)[-3:] == "600"); A.write_text("basura"); ver("archivo dañado: empieza de cero", Recetas(A).items == []); print(R.para("abre brave por favor"))
print("fallos", mal); sys.exit(mal > 0)
