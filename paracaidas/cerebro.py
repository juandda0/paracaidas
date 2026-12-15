"""Claude por suscripción: un único proceso `claude` siempre abierto.

Usa el CLI oficial con tu sesión iniciada. No lee ni toca credenciales, y quita
del entorno las variables que harían cobrar por API.
"""
import base64
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path


def buscar_claude():
    if p := os.environ.get("PARACAIDAS_CLAUDE"):
        return p
    if p := shutil.which("claude"):
        return p
    app = Path.home() / ".config/Claude/claude-code"
    c = sorted(app.glob("*/*/claude"), key=lambda q: [int(n) for n in q.parts[-3].split(".") if n.isdigit()])
    if not c:
        raise FileNotFoundError("No encuentro `claude`. Instálalo o define PARACAIDAS_CLAUDE.")
    return str(c[-1])


def entorno():
    fuera = ("ANTHROPIC_", "CLAUDE")
    env = {k: v for k, v in os.environ.items() if not k.startswith(fuera)}
    if "REAL_HOME" in env:  # dentro del banco aislado, la sesión vive en el HOME real
        env["HOME"] = env["REAL_HOME"]
        for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
            env.pop(k, None)
    env.update(CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", MAX_THINKING_TOKENS="0")
    return env


def con_sesion():
    r = subprocess.run([buscar_claude(), "auth", "status"], env=entorno(), capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        return False
    return bool(d.get("loggedIn")) and d.get("authMethod") != "api_key"


class Cerebro:
    def __init__(self, sistema, modelo="sonnet", esfuerzo="low", extra=()):
        self.dir = tempfile.mkdtemp(prefix="paracaidas-")
        self.p = subprocess.Popen(
            [buscar_claude(), "-p", "--input-format", "stream-json", "--output-format", "stream-json",
             "--include-partial-messages", "--verbose", "--model", modelo, "--effort", esfuerzo,
             "--system-prompt", sistema, "--setting-sources", "", "--strict-mcp-config",
             "--disable-slash-commands", "--no-session-persistence",
             *(extra or ("--tools", ""))],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1, cwd=self.dir, env=entorno())
        self._n = 0
        self.ocupado = False
        self._err = []
        threading.Thread(target=lambda: self._err.extend(self.p.stderr), daemon=True).start()

    def _enviar(self, obj):
        self.p.stdin.write(json.dumps(obj) + "\n")
        self.p.stdin.flush()

    def turno(self, texto, jpgs=()):
        """Envía y genera eventos: ('texto', trozo), ('fin', datos)."""
        cont = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                             "data": base64.b64encode(j).decode()}} for j in jpgs]
        cont.append({"type": "text", "text": texto})
        self.ocupado, t0, t1 = True, time.monotonic(), None
        self._enviar({"type": "user", "message": {"role": "user", "content": cont}})
        try:
            for l in self.p.stdout:
                try:
                    d = json.loads(l)
                except ValueError:
                    continue
                if d.get("type") == "stream_event":
                    ev = d["event"]
                    if ev.get("type") == "content_block_delta" and ev["delta"].get("type") == "text_delta":
                        t1 = t1 or time.monotonic()
                        yield "texto", ev["delta"]["text"]
                elif d.get("type") == "result":
                    u = d.get("usage", {})
                    yield "fin", {"error": d.get("result") if d.get("is_error") else None,
                                  "primer_token": (t1 or time.monotonic()) - t0,
                                  "total": time.monotonic() - t0,
                                  "salida": u.get("output_tokens"), "cache": u.get("cache_read_input_tokens"),
                                  "nuevo": (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)}
                    return
            yield "fin", {"error": "claude se cerró: " + "".join(self._err)[-500:], "total": 0, "primer_token": 0}
        finally:
            self.ocupado = False

    def interrumpir(self):
        if self.ocupado:
            self._n += 1
            self._enviar({"type": "control_request", "request_id": f"i{self._n}",
                          "request": {"subtype": "interrupt"}})

    def cerrar(self):
        try:
            self.p.stdin.close()
            self.p.wait(3)
        except (OSError, subprocess.TimeoutExpired):
            self.p.kill()
        shutil.rmtree(self.dir, ignore_errors=True)
