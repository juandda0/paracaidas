"""Qué modelo de Claude usa: los que se pueden elegir y el último que elegiste."""
from argparse import ArgumentTypeError
from pathlib import Path

from gi.repository import GLib

MODELOS = {"opus": ("claude-opus-5-5", "Opus 5.5"),  # el primero es el de fábrica
           "fable": ("claude-fable-5-2", "Fable 5.2"),
           "sonnet": ("claude-sonnet-5-5", "Sonnet 5.5"),
           "haiku": ("claude-haiku-5-5", "Haiku 5.5")}
NOMBRES = dict(MODELOS.values())
FABRICA = next(iter(NOMBRES))
ELEGIDO = Path(GLib.get_user_state_dir()) / "paracaidas" / "modelo"


def resolver(t):
    """«haiku» o un id completo -> id. Para --modelo."""
    t = t.strip().lower()
    if t in MODELOS:
        return MODELOS[t][0]
    if t.startswith("claude-"):
        return t
    raise ArgumentTypeError(f"no conozco «{t}». Usa {', '.join(MODELOS)} o un id completo (claude-…)")


def leer():
    try:
        m = ELEGIDO.read_text().strip()
    except OSError:
        return FABRICA
    return m if m in NOMBRES else FABRICA


def guardar(m):
    ELEGIDO.parent.mkdir(parents=True, exist_ok=True)
    ELEGIDO.write_text(m + "\n")
