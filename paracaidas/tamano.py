"""Tamaño del globo y de la letra: se cambia en el menú o hablando, y se recuerda."""
import re
from pathlib import Path

from gi.repository import GLib

TAMANOS = {0.85: "Pequeño", 1.0: "Normal", 1.25: "Grande", 1.5: "Muy grande", 1.8: "Enorme"}
ELEGIDO = Path(GLib.get_user_state_dir()) / "paracaidas" / "tamano"
_COSA = r"(?:(?:el|la|los|las|tu|tus|su)\W+)?(?:globos?|letras?|textos?|burbujas?|fuentes?|respuestas|input|cuadro)(?:\W+de\W+(?:texto|di[aá]logo))?(?:\W+y\W+(?:(?:el|la|tu)\W+)?(?:globo|letra|texto|fuente))?"
_VERBO = r"(?:(?:me\W+)?(?:(?:puedes|podr[ií]as)\W+)?(?:haz|hazme|haces|hacer|hacerme|pon|ponme|pones|poner|ponerme|quiero(?:\W+que)?|deja|dejar)\W+)?"
_QUE = r"(?:que\W+(?:(?:me|te|nos)\W+)?(?:botas|muestras|escribes|pones|dices|das|mandas|sacas|usas|tienes)\W+|que\W+(?:me|te)\W+(?:sale|aparece)\W+)?"  # «el texto que me muestras»
_FIN = r"(?:\W+(?:por favor|please|claude))?\W*$"


def _regla(es, verbo, en):
    return re.compile(rf"^\W*(?:claude\W+)?(?:{_VERBO}(?:{_COSA}\W+{_QUE})+(?:(?:que\W+)?sea\W+|se\W+vean?\W+)?m[aá]s\W+(?:{es})s?|{_VERBO}m[aá]s\W+(?:{es})s?\W+{_COSA}|(?:{verbo})\W+{_COSA}"
                      rf"|(?:make\W+)?(?:the\W+|your\W+)?(?:text|bubble|font)\W+(?:{en})){_FIN}", re.I)


MAS = _regla("grande", "agranda|aumenta|sube", "bigger|larger")
MENOS = _regla("peque[ñn][oa]|chic[oa]", "achica|reduce|baja|encoge", "smaller")


def leer():
    try:
        t = float(ELEGIDO.read_text())
    except (OSError, ValueError):
        return 1.0
    return t if t in TAMANOS else 1.0


def guardar(t):
    ELEGIDO.parent.mkdir(parents=True, exist_ok=True)
    ELEGIDO.write_text(f"{t}\n")


def vecino(t, paso):
    """El tamaño siguiente (paso 1) o anterior (paso -1); en los extremos, el mismo."""
    v = list(TAMANOS)
    return v[min(max(v.index(t) + paso, 0), len(v) - 1)]
