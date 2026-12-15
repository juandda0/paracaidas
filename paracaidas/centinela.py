"""Vigila el registro de GNOME: si una tecla o un clic llega fuera de orden, avisa al instante.

GNOME lleva una sola cuenta de teclas para todos los teclados. Una «soltada» que llega antes
que su «pulsada» deja la tecla hundida para todos, y el usuario se queda sin ella.
"""
import ctypes
import os
import signal
import subprocess
import threading

SENAL = "Received multiple virtual"


def _morir_con_el_padre():
    ctypes.CDLL(None).prctl(1, signal.SIGTERM)


class Centinela:
    def __init__(self, al_detectar):
        archivo = os.environ.get("PARACAIDAS_LOG_GNOME")  # el GNOME aislado escribe a un archivo
        orden = ["tail", "-n0", "-F", archivo] if archivo else [
            "journalctl", "--user", "-f", "-n0", "-o", "cat", "_COMM=gnome-shell"]
        self.avisos = 0
        self.p = subprocess.Popen(orden, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                  errors="replace", preexec_fn=_morir_con_el_padre)

        def leer():
            for linea in self.p.stdout:
                if SENAL in linea:
                    self.avisos += 1
                    al_detectar(linea.strip())

        threading.Thread(target=leer, daemon=True, name="centinela").start()

    def cerrar(self):
        self.p.terminate()
