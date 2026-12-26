"""Qué modelo usa: los que se pueden elegir, por dónde se llega a cada uno y el último que elegiste.

Hay tres vías (cerebro.py):
  claude   el CLI oficial `claude`, con tu suscripción. Ids `claude-…`.
  api      cualquier servidor que hable el protocolo de OpenAI. Id `puerta:modelo`, p. ej. `ollama:qwen2.5vl:7b`.
  acp      el CLI de otra suscripción, por Agent Client Protocol. Id `agente` o `agente:modelo`, p. ej. `gemini-cli`.
Lo que no esté aquí se añade en ~/.config/paracaidas/modelos.toml (ver README).
"""
import os
import shutil
import tomllib
from argparse import ArgumentTypeError
from pathlib import Path

from gi.repository import GLib

MODELOS = {"opus": ("claude-opus-5-5", "Opus 5.5"),  # el primero es el de fábrica
           "fable": ("claude-fable-5-2", "Fable 5.2"),
           "sonnet": ("claude-sonnet-5-5", "Sonnet 5.5"),
           "haiku": ("claude-haiku-5-5", "Haiku 5.5")}
NOMBRES = dict(MODELOS.values())  # los únicos medidos con envios.py: preguntan antes de enviar
# puerta: (dirección, variable de entorno con la clave). La clave nunca se escribe en un archivo.
PUERTAS = {"ollama": ("http://localhost:11434/v1", None),
           "lmstudio": ("http://localhost:1234/v1", None),
           "llamacpp": ("http://localhost:8080/v1", None),
           "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
           "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
           "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
           "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY")}
# agente: comando que lo abre en modo ACP, según agentclientprotocol.com (2026-12)
AGENTES = {"gemini-cli": ["gemini", "--acp"], "opencode": ["opencode", "acp"], "copilot": ["copilot", "--acp", "--stdio"]}
ELEGIDO = Path(GLib.get_user_state_dir()) / "paracaidas" / "modelo"
PROPIOS = Path(GLib.get_user_config_dir()) / "paracaidas" / "modelos.toml"
_dichos = set()


def propios():
    """Los bloques de modelos.toml. Un archivo dañado no impide abrir el programa."""
    try:
        d = tomllib.loads(PROPIOS.read_text())
    except (OSError, ValueError) as e:
        if PROPIOS.exists():
            print(f"No pude leer {PROPIOS}: {e}", flush=True)
        return {}
    return {k: v for k, v in d.items() if isinstance(v, dict)}


def ficha(m):
    """id -> por dónde se llega a ese modelo. ValueError si no se conoce."""
    m = MODELOS.get(m, (m,))[0]
    if (p := propios().get(m)) is not None:
        nombre = p.get("nombre", m)
        if "comando" in p:
            return {"via": "acp", "nombre": nombre, "comando": list(p["comando"]), "modelo": p.get("modelo")}
        url, clave = PUERTAS.get(p.get("via"), (p.get("url"), None))
        if not url or not p.get("modelo"):
            raise ValueError(f"a «{m}» le falta `modelo` y `url` o `via` (o `comando`) en {PROPIOS}")
        return {"via": "api", "nombre": nombre, "url": url, "modelo": p["modelo"], "clave": p.get("clave", clave),
                "extra": p.get("extra", {}), "fotos": p.get("fotos")}
    if m in NOMBRES or m.startswith("claude-"):
        return {"via": "claude", "nombre": NOMBRES.get(m, m), "modelo": m}
    cabeza, _, resto = m.partition(":")
    if cabeza in PUERTAS and resto:
        url, clave = PUERTAS[cabeza]
        return {"via": "api", "nombre": f"{resto} ({cabeza})", "url": url, "modelo": resto, "clave": clave, "extra": {}, "fotos": None}
    if cabeza in AGENTES:
        return {"via": "acp", "nombre": f"{resto} ({cabeza})" if resto else cabeza, "comando": AGENTES[cabeza], "modelo": resto or None}
    raise ValueError(f"no conozco «{m}»")


def resolver(t):
    """«haiku», «ollama:qwen2.5vl:7b», «gemini-cli», un bloque de modelos.toml o un id `claude-…` -> id. Para --modelo."""
    t = t.strip()
    t = MODELOS.get(t.lower(), (t,))[0]
    try:
        ficha(t)
    except ValueError as e:
        raise ArgumentTypeError(f"{e}. Usa {', '.join(MODELOS)}; puerta:modelo con {', '.join(PUERTAS)}; {', '.join(AGENTES)}; "
                                f"o un bloque de {PROPIOS}")
    return t


def nombre(m):
    try:
        return ficha(m)["nombre"]
    except ValueError:
        return m


def probado(m):
    return m in NOMBRES


def hay_claude():
    from .cerebro import buscar_claude
    try:
        return bool(buscar_claude())
    except FileNotFoundError:
        return False


def menu(actual=None):
    """id -> nombre, en el orden del menú: los de Claude si está su CLI, los tuyos y el que esté en uso."""
    d = dict(NOMBRES) if hay_claude() else {}
    for k in propios():
        try:
            d[k] = ficha(k)["nombre"]
        except ValueError as e:
            if str(e) not in _dichos:  # el menú se arma en cada clic derecho
                _dichos.add(str(e))
                print(e, flush=True)
    if actual and actual not in d:
        d[actual] = nombre(actual)
    return d


def fabrica():
    """El primero que se pueda usar, o None si no hay ninguno configurado."""
    return next(iter(menu()), None)


def leer():
    try:
        m = ELEGIDO.read_text().strip()
        ficha(m)
        if m in NOMBRES or not m.startswith("claude-"):
            return m
    except (OSError, ValueError):
        pass
    return fabrica()


def falta(m):
    """Lo que impide usar ese modelo ahora mismo, dicho para el usuario; None si nada."""
    f = ficha(m)
    if f["via"] == "claude":
        from .cerebro import buscar_claude, con_sesion
        try:
            return None if con_sesion() else f"Falta iniciar sesión con tu suscripción:\n  {buscar_claude()} auth login"
        except FileNotFoundError as e:
            return str(e)
    if f["via"] == "acp" and not shutil.which(f["comando"][0]):
        return f"No encuentro `{f['comando'][0]}`. Instálalo e inicia sesión en él primero."
    if f["via"] == "api" and f["clave"]:
        if not os.environ.get(f["clave"]):
            return f"Falta la clave: define la variable de entorno {f['clave']} antes de abrir Paracaídas."
    return None


def guardar(m):
    ELEGIDO.parent.mkdir(parents=True, exist_ok=True)
    ELEGIDO.write_text(m + "\n")
