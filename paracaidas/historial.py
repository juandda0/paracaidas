"""Lo que pediste y lo que respondió, guardado solo en este equipo."""
import json
import os
import re
import time
from pathlib import Path

from gi.repository import GLib

ARCHIVO = Path(GLib.get_user_state_dir()) / "paracaidas" / "historial.jsonl"
MAXIMO = 300
_CORTES = r"^\W*(?:oye\W+|por favor\W+)?(?:%s)\W+(?:(?:el|mi|tu)\W+)?historial(?:\W+de (?:la |nuestra )?conversaci[oó]n(?:es)?)?(?:\W+por favor)?\W*$"
_INGLES = r"|^\W*(?:please\W+)?(?:%s)\W+(?:(?:the|my|your)\W+)?(?:chat |conversation )?history(?:\W+please)?\W*$"
ABRIR = re.compile(_CORTES % "[aá]bre(?:me)?|abrir|mu[eé]stra(?:me)?|mostrar|ens[eé][ñn]a(?:me)?|ver|quiero ver" + _INGLES % "open|show(?: me)?", re.I)
CERRAR = re.compile(_CORTES % "cierra|cerrar|oculta|ocultar|quita|guarda" + _INGLES % "close|hide", re.I)


class Historial:
    def __init__(self, archivo=ARCHIVO):
        self.archivo, self.items = archivo, []
        try:
            for l in archivo.read_text().splitlines()[-MAXIMO:]:
                d = json.loads(l)
                self.items.append((d["t"], d["q"], d["x"]))
        except (OSError, ValueError, KeyError):
            pass  # sin historial, o un archivo dañado: se empieza de cero
        if len(self.items) == MAXIMO:
            self._reescribir()

    def agregar(self, quien, texto):
        """quien: "tu" o "yo". Devuelve la entrada."""
        it = (time.time(), quien, texto.strip())
        self.items.append(it)
        self.archivo.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with open(os.open(self.archivo, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a") as f:
            f.write(json.dumps(dict(zip("tqx", it)), ensure_ascii=False) + "\n")
        return it

    def _reescribir(self):
        with open(os.open(self.archivo, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.writelines(json.dumps(dict(zip("tqx", it)), ensure_ascii=False) + "\n" for it in self.items)

    def borrar(self):
        self.items.clear()
        self.archivo.unlink(missing_ok=True)
