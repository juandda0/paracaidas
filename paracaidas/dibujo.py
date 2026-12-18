"""El lenguaje de dibujo: lo que Claude puede pintar sobre la pantalla. Sin Qt: lo usan el piloto y el lienzo."""
import math
import re

# Señalar sale quieto y de una vez. Solo se mueve si el usuario pide animación (decisión del 2026-12-16).
SISTEMA = """Drawing for the user: only an overlay, it never touches the app. Use it when the user asks where something is, how to do something, or asks you to explain or draw something. Your drawings show up in your next frames.
step N X1 Y1 X2 Y2 TEXT   the main tool for teaching: box around the control + number + label, all in one. Do not add box, arrow or note for the same control
box X1 Y1 X2 Y2 TEXT      circle X1 Y1 X2 Y2 TEXT      under X1 Y1 X2 Y2 TEXT (underline)      mark X1 Y1 X2 Y2 TEXT (highlighter)
spot X1 Y1 X2 Y2 TEXT     darken everything except that region
arrow X1 Y1 X2 Y2 TEXT    from tail to tip; stop the tip just short of the target
note X Y TEXT             free label          key X Y ctrl+s   draws the keys          clear   erase all your drawings
tu TEXT                   the user's turn: TEXT says what to do. Their mouse and keyboard are free; you get a new frame when they have done something
TEXT is optional (except in tu) and short, under 6 words, in the user's language. The engine puts it where it covers the least. Before TEXT you may add @color: naranja rojo verde azul amarillo morado rosa negro or #RRGGBB.
Everything is still by default. ONLY if the user's message asks for animation or movement, add one before TEXT: ~draw (the stroke appears little by little), ~pulse (box, circle, step), ~flow (dots run along the arrow), ~bounce (arrow), or use `ghost X1 Y1 X2 Y2`, a fake cursor that travels there and clicks in a loop.

Teaching: if the user wants to learn or to be shown how ("enséñame", "cómo hago", "muéstrame los pasos"), do NOT do it for them. Show only the step that is possible on the current screen, then `tu` and stop. When the new frame comes: if the step is done, `clear` and show the next one; if not, `tu` again with a better hint. End with fin when they got it. If they only ask where something is, point at it and fin.

Free drawing, for anything that is not on screen:
hoja X Y W H              open a sheet of paper there, over an empty or unimportant area. From here on EVERY drawing command uses coordinates relative to its top-left corner, until `hoja fin`
shape COLOR WIDTH PATH    closed shape: filled, with a black ink outline (WIDTH 3-4; 0 = no outline)
shade COLOR PATH          shadow or highlight, clipped to the last shape: overshoot freely, it never spills out
pen COLOR WIDTH PATH      open stroke, for details        txt X Y SIZE TEXT   text centered on X
arrow works here too, for diagrams; its TEXT goes along the arrow.
PATH is SVG path data (M L H V C S Q T A Z). Make real illustrations with character, not stick figures or stacked boxes:
- Compose first: the subject fills 70-80% of the sheet, centered, with one focal point. Believable proportions: for a character, a big head, a smaller body, limbs, hands or paws, doing something. Text under the subject, never on top, at least 16 in size.
- Draw back to front: a soft background or scene, then each part as a shape followed at once by its shade in a darker tone on the side away from the light. Parts behind (tail, far arm) go first.
- Curves everywhere (C, S, Q, A), shapes that overlap. Flat colors: 3-5 in total, one accent. White glints in the eyes.
- 20 to 40 lines for a drawing; a diagram needs fewer."""

NUMEROS = {"step": 5, "box": 4, "circle": 4, "under": 4, "mark": 4, "spot": 4, "arrow": 4, "ghost": 4, "note": 2,
           "key": 2, "txt": 3, "hoja": 4, "clear": 0}
CAMINOS = ("shape", "shade", "pen")
OPS = (*NUMEROS, *CAMINOS)
ANIMACIONES = ("draw", "pulse", "flow", "bounce")
COLORES = {"naranja": "#f97316", "rojo": "#ef4444", "verde": "#22c55e", "azul": "#3b82f6", "amarillo": "#facc15",
           "morado": "#8b5cf6", "rosa": "#ec4899", "negro": "#18181b", "blanco": "#ffffff", "gris": "#71717a",
           "cafe": "#92400e", "café": "#92400e", "celeste": "#7dd3fc"}
NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
LIMITE = 20_000  # una coordenada absurda no debe colgar la interfaz
BORRAR = re.compile(r"^\W*(?:borra|quita|limpia|elimina)(?:me)?\W+(?:el|los|tu|tus|ese|esos)\W+dibujos?(?:\W+por favor)?\W*$"
                    r"|^\W*(?:clear|erase|remove)\W+(?:the|your|that|those)\W+drawings?(?:\W+please)?\W*$", re.I)


def color(c):
    c = COLORES.get(c.lower(), c)
    return c if re.fullmatch(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})", c) else None


def _numero(t):
    v = float(t)
    if not math.isfinite(v) or abs(v) > LIMITE:
        raise ValueError(f"número fuera de rango: {t}")
    return v


def partir(linea):
    """(orden, números, texto o camino, color o None, animación o None). ValueError si no se puede dibujar."""
    op, _, resto = linea.strip().partition(" ")
    if op not in OPS:
        raise ValueError(f"dibujo desconocido: {op}")
    t = resto.split()
    if op == "hoja" and t[:1] == ["fin"]:
        return op, [], "fin", None, None
    if op in CAMINOS:
        if not t or not (c := color(t[0].lstrip("@"))):
            raise ValueError(f"`{op}` empieza por un color")
        grosor, i = 3.0, 1
        if op != "shade" and len(t) > 1 and NUM.fullmatch(t[1]):  # Haiku a veces olvida el grosor
            grosor, i = min(80.0, max(0.0, _numero(t[1]))), 2
        camino = " ".join(t[i:])
        if not re.match(r"[Mm]", camino) or len(NUM.findall(camino)) < 4:
            raise ValueError(f"`{op}` necesita un camino SVG que empiece por M")
        for q in NUM.findall(camino):
            _numero(q)
        return op, [grosor], camino, c, None
    n, v, c, anim = NUMEROS[op], [], None, None
    while t:
        if len(v) < n and NUM.fullmatch(t[0].strip(",")):
            v.append(_numero(t[0].strip(",")))
        elif t[0][0] == "@" and color(t[0][1:]):
            c = color(t[0][1:])
        elif t[0][0] == "~" and t[0][1:] in ANIMACIONES:
            anim = t[0][1:]
        else:
            break
        t.pop(0)
    if len(v) < n:
        raise ValueError(f"`{op}` necesita {n} números")
    texto = " ".join(t)[:160]
    if op in ("note", "key", "txt") and not texto:
        raise ValueError(f"`{op}` necesita un texto")
    return op, v, texto, c, anim
