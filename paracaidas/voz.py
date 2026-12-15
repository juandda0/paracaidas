"""Voz local: micrófono -> detección de habla -> Whisper. El audio no sale del PC.

Español e inglés, decidido en cada frase. El vocabulario sale de las apps instaladas.
"""
import os
import re
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

HZ = 16000
# PARACAIDAS_MIC permite a las pruebas usar audio sintético en vez del micrófono.
MICROFONO = os.environ["PARACAIDAS_MIC"].split("|") if os.environ.get("PARACAIDAS_MIC") else [
    "pw-record", "--rate", str(HZ), "--channels", "1", "--format", "s16", "--latency", "30ms", "-"]
MODELO = "mobiuslabsgmbh/faster-whisper-large-v3-turbo"
GUIA = {
    "es": "Órdenes para el computador: abre Brave, haz clic en Guardar, escribe un correo, baja un poco, cierra la pestaña, abre el historial, detente.",
    "en": "Commands for the computer: open Brave, click Save, write an email, scroll down a bit, close the tab, open the history, stop.",
}
ALTO = re.compile(r"^\W*(para|alto|detente|det[eé]n(te)?|frena|stop|basta|cancela|cancel|halt|wait|espera)\W*$", re.I)
# La palabra que lo despierta. Whisper a veces oye «cloud» o «clod»: esas solo valen si van solas,
# para que «cloud storage…» en un video no lo active.
_SALUDO = r"^\W*(?:(?:hey|oye|ey|ok|okay|hola)\W+)?"
LLAMADA = re.compile(_SALUDO + r"(?:claude|claud|klaude|cloude|clode)\b[\W_]*(.*)$|" + _SALUDO + r"(?:cloud|clod|klaud|clot|clau|glaude)\W*$", re.I | re.S)
# Con silencio o ruido, Whisper inventa frases de subtítulos.
FANTASMAS = re.compile(r"^\W*(subt[ií]tulos.*|.*amara\.org.*|gracias por ver.*|suscr[ií]bete.*|thanks for watching.*|thank you\.?|you\.?|gracias\.?)\W*$", re.I)


def _cargar_cuda():
    """Las librerías de CUDA vienen en el entorno de Python; hay que cargarlas a mano."""
    import ctypes
    import importlib.util
    for paq, patron in (("nvidia.cublas", "libcublas.so.*"), ("nvidia.cudnn", "libcudnn*.so.*")):
        esp = importlib.util.find_spec(paq)
        for lib in sorted(Path(next(iter(esp.submodule_search_locations))).glob(f"lib/{patron}")):
            ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)


# Una lista corta ayuda; una larga empeora (con 60 nombres bajó de 94 % a 73 %).
COMUNES = "Brave, Excalidraw, Obsidian, WhatsApp, Gmail, YouTube, GitHub, Claude, Firebase, Spotify"
PALABRAS = Path.home() / ".config/paracaidas/palabras.txt"


def vocabulario(maximo=25):
    """Nombres propios que dices seguido. Se editan en palabras.txt, separados por comas."""
    try:
        t = PALABRAS.read_text()
    except OSError:
        PALABRAS.parent.mkdir(parents=True, exist_ok=True)
        PALABRAS.write_text(t := COMUNES + "\n")
    return ", ".join(dict.fromkeys(["Claude", *[q.strip() for q in re.split(r"[,\n]", t) if q.strip()]][:maximo]))


class Voz:
    def __init__(self, al_oir, modelo=MODELO, estado=lambda s: None):
        self.al_oir, self.estado, self._p = al_oir, estado, None
        self.ms, self.idioma, self.seguridad = [], "es", 0.0
        self.claves = vocabulario()
        try:
            _cargar_cuda()
            self._abrir(modelo, device="cuda", compute_type="int8_float16")
            self.donde = "GPU"
        except Exception as e:  # sin GPU libre sigue funcionando, más lento y menos preciso
            self._abrir("small", device="cpu", compute_type="int8", cpu_threads=6)
            self.donde = f"CPU ({e})"
        self.ms.clear()

    def _abrir(self, modelo, **op):
        from faster_whisper import WhisperModel
        from faster_whisper.tokenizer import Tokenizer
        self.w = WhisperModel(modelo, **op)
        self._tok = {i: Tokenizer(self.w.hf_tokenizer, True, task="transcribe", language=i) for i in GUIA}
        self.transcribir(np.random.default_rng(0).normal(0, .01, HZ).astype(np.float32))  # calentar

    def transcribir(self, audio):
        """Detecta el idioma y transcribe en una sola pasada. faster-whisper hace dos, y
        siempre sobre 30 s de audio aunque hables dos: así baja de 1.000 a unos 130 ms."""
        t = time.monotonic()
        # Un micrófono bajito pierde consonantes: se sube el volumen antes de reconocer.
        pico = float(np.abs(audio).max())
        if 0.01 < pico < 0.7:
            audio = audio * (0.7 / pico)
        f = self.w.feature_extractor(audio)
        n, marco = f.shape[-1], min(3000, max(1000, f.shape[-1] + 200))
        x = np.full((f.shape[0], marco), f.min(), np.float32)
        x[:, :min(n, marco)] = f[:, :marco]
        cod = self.w.encode(x)
        p = {k[2:-2]: v for k, v in self.w.model.detect_language(cod)[0]}
        es = sum(p.get(k, 0) for k in ("es", "gl", "pt", "ca"))  # una frase corta en español parece cualquiera
        ingles = p["en"] / max(p["en"] + es, 1e-9)
        idioma = "en" if ingles > (0.6 if self.idioma == "en" else 0.95) else "es"
        tok = self._tok[idioma]
        guia = self.w.get_prompt(tok, tok.encode(f" {GUIA['es']} {GUIA['en']}"), without_timestamps=True, hotwords=self.claves)
        g = self.w.model.generate(cod, [guia], beam_size=5, max_length=len(guia) + 120, return_scores=True)[0]
        txt = tok.decode(g.sequences_ids[0]).strip()
        # En frases cortas a veces repite: «Haz clic en Guardar, haz clic en Guardar.»
        if r := re.fullmatch(r"\W*(.{3,}?)[\W_]+\1\W*", txt, re.I | re.S):
            txt = r[1]
        self.seguridad = g.scores[0]
        self.ms.append((time.monotonic() - t) * 1000)
        if ALTO.match(txt):  # frenar pasa siempre, aunque haya dudas
            return txt
        if FANTASMAS.match(txt) or not re.search(r"\w", txt):
            return ""
        if self.seguridad < -0.95:  # mejor pedir que repita que ejecutar algo inventado
            return ""
        self.idioma = idioma
        return txt

    # -- escucha
    @property
    def escuchando(self):
        return self._p is not None

    def empezar(self):
        if not self._p:
            self._p = subprocess.Popen(MICROFONO, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            threading.Thread(target=self._oir, args=(self._p,), daemon=True).start()

    def parar(self):
        if self._p:
            self._p.terminate()
            self._p = None

    def _trozos(self, p):
        while d := p.stdout.read(HZ // 10 * 2):  # 100 ms
            yield np.frombuffer(d[:len(d) // 2 * 2], np.int16).astype(np.float32) / 32768

    def _oir(self, p):
        for txt in self.frases(self._trozos(p)):
            if self._p is not p:
                return
            self.al_oir(txt)

    def frases(self, trozos, silencio=0.6):
        """Corta por silencios. Transcribe al primer hueco de 0,25 s, por adelantado, y
        entrega el texto a los 0,6 s si de verdad terminaste de hablar."""
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        op = VadOptions(threshold=0.45, min_speech_duration_ms=150, min_silence_duration_ms=200, speech_pad_ms=0)
        buf, previo, hablando = np.zeros(0, np.float32), None, False
        for tr in trozos:
            buf = np.concatenate([buf, tr])
            if np.abs(tr).max() < 0.004 and not hablando:
                buf = buf[-HZ // 2:]
                continue
            hs = get_speech_timestamps(buf, op)
            if not hs:
                buf, hablando = buf[-HZ // 2:], False
                continue
            if not hablando:
                hablando = True
                self.estado("oyendo")
            hueco = (len(buf) - hs[-1]["end"]) / HZ
            if hueco < 0.2:
                previo = None
            elif previo is None:
                previo = {}

                def adelantar(a=buf.copy(), c=previo):
                    c["txt"] = self.transcribir(a)
                previo["h"] = threading.Thread(target=adelantar, daemon=True)
                previo["h"].start()
            if (hueco >= silencio and previo) or len(buf) > HZ * 28:
                if previo:
                    previo["h"].join()
                txt = previo["txt"] if previo else self.transcribir(buf)
                buf, previo, hablando = np.zeros(0, np.float32), None, False
                self.estado("listo")
                if txt:
                    yield txt
                elif self.seguridad < -0.95:
                    self.estado("dudoso")


def probar():
    """Mide el reconocimiento con tu voz y tu micrófono."""
    import difflib
    frases = ["Abre Brave y busca vuelos a Bogotá", "Haz clic en Guardar", "Escribe un correo para Andrea, pero no lo envíes",
              "Abre el historial", "Baja un poco y cierra la pestaña", "Detente",
              "Open Brave and search for flights to Bogota", "Scroll down and click on Save", "Open the history", "Stop"]
    print("Cargando el modelo…", flush=True)
    v = Voz(None)
    v._p = subprocess.Popen(MICROFONO, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    norm = lambda x: re.sub(r"[^\w ]", "", x.lower()).split()
    oido, bien, total = v.frases(v._trozos(v._p)), 0, 0
    v.estado = lambda e: print("   no te entendí, repite") if e == "dudoso" else None
    print(f"Reconoce en: {v.donde}. Lee en voz alta cada frase (Ctrl+C para salir).")
    try:
        for f in frases:
            print(f"\n» {f}", flush=True)
            r = next(oido)
            m = sum(q.size for q in difflib.SequenceMatcher(None, norm(f), norm(r)).get_matching_blocks())
            bien, total = bien + m, total + len(norm(f))
            print(f"  {r}   [{v.idioma}, {v.ms[-1]:.0f} ms, {m}/{len(norm(f))} palabras]")
    except KeyboardInterrupt:
        pass
    finally:
        v.parar()
    if total:
        print(f"\n{100 * bien / total:.0f} % de palabras bien. Nombres que falle: agrégalos en {PALABRAS}")
