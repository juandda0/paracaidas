"""El modelo que decide. `Cerebro(sistema, modelo)` abre la vía que le toca a ese modelo (modelos.py):

  claude   un único proceso `claude` siempre abierto, con tu sesión iniciada. No lee ni toca
           credenciales, y quita del entorno las variables que harían cobrar por API.
  api      un servidor que habla el protocolo de OpenAI (Ollama, LM Studio, llama.cpp, OpenRouter…).
           La clave, si hace falta, se toma de la variable de entorno que nombra modelos.py.
  acp      el CLI de otra suscripción, abierto una vez y hablado por Agent Client Protocol.

Las tres ofrecen lo mismo: turno(texto, jpgs) -> ('texto', trozo)… ('fin', datos), interrumpir() y cerrar().
"""
import base64
import http.client
import json
import os
import queue
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from . import modelos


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


def _casa(env):
    if "REAL_HOME" in env:  # dentro del banco aislado, la sesión vive en el HOME real
        env["HOME"] = env["REAL_HOME"]
        for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
            env.pop(k, None)
    return env


def entorno():
    fuera = ("ANTHROPIC_", "CLAUDE")
    env = _casa({k: v for k, v in os.environ.items() if not k.startswith(fuera)})
    env.update(CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", MAX_THINKING_TOKENS="0")
    return env


def con_sesion():
    r = subprocess.run([buscar_claude(), "auth", "status"], env=entorno(), capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        return False
    return bool(d.get("loggedIn")) and d.get("authMethod") != "api_key"


def Cerebro(sistema, modelo="sonnet", esfuerzo="low", extra=()):
    f = modelos.ficha(modelo)
    if f["via"] == "api":
        return CerebroAPI(sistema, f)
    if f["via"] == "acp":
        return CerebroACP(sistema, f)
    return CerebroClaude(sistema, f["modelo"], esfuerzo, extra)


def _aprox(texto, fotos=0):
    """Tokens a ojo, para cuando el servidor no los informa: sirve para saber cuándo renovar la sesión."""
    return len(texto) // 4 + 1000 * fotos


class CerebroClaude:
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


class CerebroAPI:
    """Protocolo de OpenAI (`/chat/completions` en streaming). El servidor no guarda nada: la conversación va entera en cada turno."""

    def __init__(self, sistema, f):
        u = urlsplit(f["url"].rstrip("/") + "/chat/completions")
        self.u, self.modelo, self.extra, self.fotos = u, f["modelo"], dict(f.get("extra") or {}), f.get("fotos")
        self.cab = {"Content-Type": "application/json", "Accept": "text/event-stream"}
        if f.get("clave") and os.environ.get(f["clave"]):
            self.cab["Authorization"] = "Bearer " + os.environ[f["clave"]]
        self.msgs = [{"role": "system", "content": sistema}]
        self.ocupado = self._corta = False
        self._sock, self._uso = None, True  # _uso: pedirle al servidor que informe los tokens

    def _pedir(self):
        cuerpo = {"model": self.modelo, "messages": self.msgs, "stream": True, **self.extra}
        if self._uso:
            cuerpo["stream_options"] = {"include_usage": True}
        C = http.client.HTTPSConnection if self.u.scheme == "https" else http.client.HTTPConnection
        c = C(self.u.netloc, timeout=180)
        c.connect()
        self._sock = c.sock  # para poder cortar desde otro hilo
        c.request("POST", self.u.path, json.dumps(cuerpo), self.cab)
        return c.getresponse()

    def _podar(self):
        """Con `fotos = N`, solo los últimos N mensajes conservan sus imágenes: para modelos de poco contexto."""
        con = [m for m in self.msgs if m["role"] == "user" and any(p["type"] == "image_url" for p in m["content"])]
        for m in con[:-self.fotos]:
            m["content"] = [p for p in m["content"] if p["type"] != "image_url"] + [{"type": "text", "text": "(frame omitted)"}]

    def turno(self, texto, jpgs=()):
        cont = [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(j).decode()}} for j in jpgs]
        cont.append({"type": "text", "text": texto})
        self.msgs.append({"role": "user", "content": cont})
        if self.fotos:
            self._podar()
        self.ocupado, self._corta, t0, t1 = True, False, time.monotonic(), None
        dicho, uso, error, pensando, pre = "", {}, None, None, ""
        try:
            r = self._pedir()
            if r.status == 400 and self._uso:  # algún servidor no conoce stream_options
                self._uso = False
                r = self._pedir()
            if r.status != 200:
                error = f"{self.u.netloc} respondió {r.status}: {r.read(600).decode(errors='replace')}"
            for l in r if not error else ():
                l = l.strip()
                if not l.startswith(b"data:") or l[5:].strip() == b"[DONE]":
                    continue
                try:
                    d = json.loads(l[5:])
                except ValueError:
                    continue
                uso = d.get("usage") or uso
                trozo = ((d.get("choices") or [{}])[0].get("delta") or {}).get("content") or ""
                if pensando is not False and trozo:  # algunos modelos piensan en voz alta dentro de <think>…</think>
                    pre += trozo
                    q = pre.lstrip()
                    if pensando is None and len(q) < 7 and "<think>".startswith(q):
                        continue
                    if pensando is None and not q.startswith("<think>"):
                        pensando, trozo = False, pre
                    elif "</think>" in pre:
                        pensando, trozo = False, pre.split("</think>", 1)[1].lstrip()
                    else:
                        pensando = True
                        continue
                if trozo:
                    t1 = t1 or time.monotonic()
                    dicho += trozo
                    yield "texto", trozo
        except (OSError, http.client.HTTPException) as e:
            if not self._corta:
                error = f"No pude hablar con {self.u.scheme}://{self.u.netloc}: {e}"
        finally:
            self.ocupado, s, self._sock = False, self._sock, None
            try:
                s and s.close()
            except OSError:
                pass
        if error:
            self.msgs.pop()  # que un reintento no encuentre la pregunta dos veces
        else:
            self.msgs.append({"role": "assistant", "content": dicho or "(interrupted)"})
        cache = (uso.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        entra = uso.get("prompt_tokens") or sum(_aprox("".join(p.get("text", "") for p in m["content"]) if isinstance(m["content"], list) else m["content"],
                                                       sum(p["type"] == "image_url" for p in m["content"]) if isinstance(m["content"], list) else 0)
                                                for m in self.msgs[:-1])
        yield "fin", {"error": error, "primer_token": (t1 or time.monotonic()) - t0, "total": time.monotonic() - t0,
                      "salida": uso.get("completion_tokens") or _aprox(dicho), "cache": cache, "nuevo": entra - cache}

    def interrumpir(self):
        if self.ocupado:
            self._corta = True
            try:
                self._sock and self._sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def cerrar(self):
        self.interrumpir()


class CerebroACP:
    """Un agente de otra suscripción (Gemini CLI, OpenCode, Copilot…), por Agent Client Protocol.

    Esos agentes traen herramientas propias (terminal, archivos). Aquí no se les ofrece ninguna y todo permiso
    que pidan se niega: solo deben escribir las líneas de acción. Lo que hagan sin pedir permiso no se puede impedir."""

    def __init__(self, sistema, f):
        self.dir = tempfile.mkdtemp(prefix="paracaidas-")
        self.sistema, self.f = sistema, f
        self.q, self.ocupado, self._n, self._err, self.sesion = queue.Queue(), False, 0, [], None
        self._usado = self._visto = 0
        self._falla = None
        try:
            self.p = subprocess.Popen(f["comando"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      text=True, bufsize=1, cwd=self.dir, env=_casa(dict(os.environ)))
        except OSError as e:
            self.p, self._falla = None, f"No pude abrir `{f['comando'][0]}`: {e}"
            return
        threading.Thread(target=lambda: self._err.extend(self.p.stderr), daemon=True).start()
        threading.Thread(target=self._leer, daemon=True).start()
        self._abre = threading.Thread(target=self._abrir, daemon=True)
        self._abre.start()

    def _enviar(self, obj):
        try:
            self.p.stdin.write(json.dumps({"jsonrpc": "2.0", **obj}) + "\n")
            self.p.stdin.flush()
        except (OSError, ValueError):
            pass

    def _leer(self):
        for l in self.p.stdout:
            try:
                d = json.loads(l)
            except ValueError:
                continue
            if "method" not in d:
                self.q.put(("resp", d))
            elif d["method"] == "session/update":
                u = d["params"].get("update", {})
                tipo, c = u.get("sessionUpdate"), u.get("content") or {}
                if tipo == "agent_message_chunk" and c.get("type") == "text":
                    self.q.put(("texto", c.get("text", "")))
                elif tipo == "usage_update":
                    self._usado = u.get("used") or self._usado
                elif tipo == "tool_call":
                    print(f"[acp] el agente quiso usar una herramienta propia: {u.get('title') or u.get('kind')}", file=sys.stderr, flush=True)
            elif d["method"] == "session/request_permission":
                no = next((o["optionId"] for o in d["params"].get("options", ()) if str(o.get("kind", "")).startswith("reject")), None)
                self._enviar({"id": d["id"], "result": {"outcome": {"outcome": "selected", "optionId": no} if no else {"outcome": "cancelled"}}})
            elif "id" in d:  # archivos, terminal: nada de eso se ofrece
                self._enviar({"id": d["id"], "error": {"code": -32601, "message": "Method not found"}})
        self.q.put(("cierre", None))

    def _llamar(self, metodo, params, espera=90):
        """Pide y espera la respuesta. Solo durante la apertura: en un turno, la respuesta llega entre los trozos."""
        self._n += 1
        self._enviar({"id": self._n, "method": metodo, "params": params})
        limite = time.monotonic() + espera
        while True:
            try:
                tipo, d = self.q.get(timeout=max(0.1, limite - time.monotonic()))
            except queue.Empty:
                raise RuntimeError(f"`{self.f['comando'][0]}` no respondió a {metodo}")
            if tipo == "cierre":
                raise RuntimeError(f"`{self.f['comando'][0]}` se cerró: " + "".join(self._err)[-400:])
            if tipo == "resp" and d.get("id") == self._n:
                if e := d.get("error"):
                    raise RuntimeError(f"{metodo}: {e.get('message')}" + (". Inicia sesión en ese CLI y vuelve a intentar." if "auth" in json.dumps(e).lower() else ""))
                return d.get("result") or {}

    def _abrir(self):
        try:
            r = self._llamar("initialize", {"protocolVersion": 1, "clientInfo": {"name": "paracaidas", "title": "Paracaídas", "version": "1"},
                                            "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False}})
            if not ((r.get("agentCapabilities") or {}).get("promptCapabilities") or {}).get("image"):
                raise RuntimeError(f"`{self.f['comando'][0]}` no acepta imágenes por ACP, y sin ver la pantalla no sirve")
            s = self._llamar("session/new", {"cwd": self.dir, "mcpServers": []})
            if self.f.get("modelo"):
                op = next((o for o in s.get("configOptions") or () if o.get("category") == "model"), None)
                if not op:
                    raise RuntimeError(f"`{self.f['comando'][0]}` no deja elegir el modelo por ACP: quita `:{self.f['modelo']}` y elígelo en su propia configuración")
                self._llamar("session/set_config_option", {"sessionId": s["sessionId"], "configId": op["id"], "value": self.f["modelo"]})
            self.sesion = s["sessionId"]
        except (RuntimeError, KeyError) as e:
            self._falla = str(e)

    def turno(self, texto, jpgs=()):
        t0, t1, dicho = time.monotonic(), None, ""
        if self.p:
            self._abre.join()
        if self._falla:
            yield "fin", {"error": self._falla, "total": 0, "primer_token": 0}
            return
        if not self._visto:  # ACP no tiene dónde poner las instrucciones del sistema: van delante de la primera orden
            texto = f"<instructions>\n{self.sistema}\n</instructions>\n\n{texto}"
        cont = [{"type": "image", "mimeType": "image/jpeg", "data": base64.b64encode(j).decode()} for j in jpgs]
        cont.append({"type": "text", "text": texto})
        self._n += 1
        n, self.ocupado, error = self._n, True, None
        self._enviar({"id": n, "method": "session/prompt", "params": {"sessionId": self.sesion, "prompt": cont}})
        try:
            while True:
                tipo, d = self.q.get()
                if tipo == "texto":
                    t1 = t1 or time.monotonic()
                    dicho += d
                    yield "texto", d
                elif tipo == "cierre":
                    error = f"`{self.f['comando'][0]}` se cerró: " + "".join(self._err)[-400:]
                    self.q.put(("cierre", None))
                    break
                elif d.get("id") == n:
                    if e := d.get("error"):
                        error = str(e.get("message"))
                    elif (d.get("result") or {}).get("stopReason") == "refusal":
                        error = "el modelo se negó a responder"
                    break
        finally:
            self.ocupado = False
        self._visto += _aprox(texto, len(jpgs)) + _aprox(dicho)
        yield "fin", {"error": error, "primer_token": (t1 or time.monotonic()) - t0, "total": time.monotonic() - t0,
                      "salida": _aprox(dicho), "cache": 0, "nuevo": self._usado or self._visto}

    def interrumpir(self):
        if self.ocupado and self.sesion:
            self._enviar({"method": "session/cancel", "params": {"sessionId": self.sesion}})

    def cerrar(self):
        if self.p:
            try:
                self.p.stdin.close()
                self.p.wait(3)
            except (OSError, subprocess.TimeoutExpired):
                self.p.kill()
        shutil.rmtree(self.dir, ignore_errors=True)
