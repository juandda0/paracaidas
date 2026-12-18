"""Cómo hizo las tareas que salieron bien, para no explorar de nuevo cuando pides algo parecido.

No se repiten a ciegas: se le muestran a Claude junto con la orden y él decide con la pantalla delante.
Por eso los clics se guardan sin posición, y de lo que escribió solo queda lo que ya estaba en la orden,
una dirección web o el nombre de una app. Una tarea en la que pidió permiso no se guarda: ese permiso no
vale para otra vez.
"""
import json
import os
import re
import time
import unicodedata
from pathlib import Path

from gi.repository import GLib

ARCHIVO = Path(GLib.get_user_state_dir()) / "paracaidas" / "aprendido.json"
MAXIMO, PASOS, PARECIDO = 200, 30, 0.6
VACIAS = set("""a al ahi aqui asi ahora bien bueno claude con cual de del dale el ella en ese esa eso esta este esto favor gracias hay hola la las le lo los me mi mis
ok oye para por porfa que se si su sus te tu tus un una uno y ya yo puedes puede podrias quiero necesito hazme haz please can could you the my to and of in on for it""".split())
SIN_PERMISO = re.compile(r"sin\W+pregunt|sin\W+(?:pedir|consultar)|no\W+(?:me\W+)?preguntes|(?:don'?t|without|no need to)\W+ask", re.I)
# Enviar, publicar, borrar, pagar, aceptar: nunca se aprende, ni cuando se hizo bien.
DELICADO = re.compile(r"\b(?:env[ií]|m[aá]nd|reenv|publ[ií][cq]|post(?:e|[eé]a|ear)?\b|coment|resp[oó]nd|cont[eé]st|escr[ií]b[eia]\w*\W+a\b|d[ií](?:le|les|selo)\b|borr|elimin|compr|p[aá]g(?:a|ar|ue|alo)\b|transf|ac[eé]pt|firm"
                      r"|instal|contrase|send|repl|tell|publish|delet|remov|buy|pay|accept|sign|password)", re.I)
QUEJA = re.compile(r"^\W*(?:(?:eso |as[ií] |ese |esa )?no\b|mal\b|te equivocaste|deshaz|desh[aá]zlo|corr[ií]ge|wrong|undo)", re.I)
NO_PUDO = re.compile(r"^\W*(?:no (?:pude|pud|logr|encontr|hay|se |est[aá]|puedo|tengo)|me detuve|i (?:could|can)(?:n'?t| not)|couldn)", re.I)
WEB = re.compile(r"(?:https?://)?[\w-]+(?:\.[\w-]+)+(?:/\S*)?$")


def palabras(t):
    """Las que dicen de qué trata la orden, sin tildes ni terminaciones: «abrir», «abre» y «ábreme» son la misma."""
    t = unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()
    return {re.sub(r"(?<=\w{3})(?:(?:ir|ar|er|e|a|o|i)?(?:me|lo|la|le|s)*|(?:ir|ar|er|es|as|os|e|a|o|s))$", "", p)
            for p in re.findall(r"[a-z0-9]+", t) if p not in VACIAS}


def parecido(a, b):
    a, b = palabras(a), palabras(b)
    return 2 * len(a & b) / (len(a) + len(b)) if a and b else 0.0


def limpiar(lineas, orden):
    """La ruta sin posiciones ni textos privados."""
    res, antes, dichas = [], "", palabras(orden)
    for l in lineas:
        op, _, resto = l.strip().partition(" ")
        l = f"{op} {resto}".strip()
        if op in ("c", "dc", "rc", "tc", "m", "d"):  # en una ruta viene el nombre del botón, no su posición
            nombre = "" if re.match(r"[\d\s.,?-]*$", resto) else re.sub(r"\s*[\d\s.,?-]+$", "", resto)[:40]
            l = f"{op} {nombre or '? ?'}"
        elif op == "t":
            app = antes in ("k super", "k ctrl+l", "k ctrl+k")
            if not (WEB.match(resto.strip()) or (app and len(resto) <= 60) or (len(resto) <= 80 and palabras(resto) <= dichas)):
                l = "t (the text of that order)"
        elif op not in ("k", "h", "s", "w"):
            continue  # dibujos y reflejos dependen de lo que había en pantalla
        if l != "w":
            antes = l
        if not (l == "w" and res[-1:] == ["w"]):
            res.append(l)
    return res


class Recetas:
    def __init__(self, archivo=ARCHIVO):
        self.archivo, self.items, self._ultima = archivo, [], None
        try:
            self.items = [d for d in json.loads(archivo.read_text()) if {"orden", "pasos", "seg", "t"} <= d.keys()]
        except (OSError, ValueError, AttributeError):
            pass  # nada aprendido, o un archivo dañado: se empieza de cero

    def _escribir(self):
        self.archivo.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        tmp = self.archivo.with_suffix(".tmp")
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            json.dump(self.items, f, ensure_ascii=False)
        os.replace(tmp, self.archivo)

    def queja(self, orden):
        """Si lo primero que dices después es que estuvo mal, aquello no se aprende."""
        u, self._ultima = self._ultima, None
        if u in self.items and time.time() - u["t"] < 60 and QUEJA.match(orden):
            self.items.remove(u)
            self._escribir()

    def buscar(self, orden):
        v = sorted(((parecido(orden, d["orden"]), d["t"], i) for i, d in enumerate(self.items)), reverse=True)
        return [self.items[i] for p, _, i in v[:2] if p >= PARECIDO]

    def para(self, orden):
        """Lo que se agrega a la orden, o "" si no ha hecho nada parecido."""
        if not (v := self.buscar(orden)):
            return ""
        return ("\n(engine: you already did something similar and this route worked. If it fits this order, send it in this very reply up to the first click, adapting "
                "what changes; then find each named target in the new frame. If the screen does not match, ignore it. "
                "All the safety rules still apply: no permission carries over.)\n"
                + "\n".join(f"- \"{d['orden']}\" took {d['seg']:.0f} s: {' | '.join(d['pasos'])}" for d in v))

    def usada(self, orden, consultas):
        """Si guiándose por una ruta dio más vueltas que al aprenderla, esa ruta estorba: se olvida."""
        malas = [d for d in self.buscar(orden) if consultas > d.get("consultas", 99)]
        if malas:
            self.items = [d for d in self.items if d not in malas]
            self._escribir()

    def aprender(self, orden, lineas, final, seg, consultas=1):
        pasos = limpiar(lineas, orden)
        if not any(p != "w" for p in pasos) or len(pasos) > PASOS or not palabras(orden) or NO_PUDO.match(final or "no pude") or SIN_PERMISO.search(orden) or DELICADO.search(orden):
            return
        nueva = {"orden": orden[:200], "pasos": pasos, "seg": round(seg, 1), "consultas": consultas, "t": time.time()}
        for d in [d for d in self.items if parecido(orden, d["orden"]) > 0.99]:
            if d["seg"] <= seg and d["pasos"] != pasos and time.time() - d["t"] < 30 * 86400:
                d["t"] = nueva["t"]  # la de antes fue más rápida: se queda esa
                self._escribir()
                return
            self.items.remove(d)
        self.items = (self.items + [nueva])[-MAXIMO:]
        self._ultima = nueva
        self._escribir()

    def borrar(self):
        self.items.clear()
        self.archivo.unlink(missing_ok=True)
