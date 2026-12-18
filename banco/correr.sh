#!/usr/bin/env bash
# banco/correr.sh prueba.py [args]: la corre en el GNOME aislado y quita el ruido.
D=$(cd "$(dirname "$0")/.." && pwd)
"$D/banco/aislado.sh" "$D/.venv/bin/python" -W ignore "$D/banco/$1" "${@:2}" 2>&1 | grep --line-buffered -vE 'xdg-d|PyGI|goa|calendar|addressbook|SpiReg|Gtk-W|Gdk-M|bus can|control socket|ibus|from gi|Non-compat|^\s*$|GLib-GIO|evolution'
