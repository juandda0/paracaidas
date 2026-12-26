# Paracaídas

Control del computador por voz y texto para **GNOME en Wayland**. Mira la pantalla como video en vivo en vez de
pedir capturas, y trabaja con el modelo que tengas: Claude con tu suscripción, un modelo abierto en tu PC o en
un servidor, o el CLI de otra suscripción.

![La interfaz con el historial abierto](docs/interfaz.png)

> **Experimental.** Mueve tu mouse, escribe con tu teclado y envía imágenes de tu pantalla completa a quien sirva el
> modelo que elijas (con un modelo local no salen de tu PC). Vigílalo, y no lo uses con contraseñas ni datos sensibles a la vista.
>
> Proyecto personal, sin relación con Anthropic, OpenAI ni GNOME. La interfaz se inspira en Skydive de ChatGPT.

## Instalar

Probado solo en Debian 13 con GNOME 48, una pantalla de 1080p y una NVIDIA RTX 2050.

```bash
sudo apt install python3-gi python3-gi-cairo python3-pyqt6 gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 gstreamer1.0-pipewire pipewire-bin libxcb-cursor0 bubblewrap
git clone https://github.com/juandda0/paracaidas && cd paracaidas
claude auth login     # si vas a usar Claude: tu propia cuenta, en el CLI oficial. Para otro modelo, ver «Modelos»
./iniciar.sh          # la primera vez prepara el entorno (necesita uv)
```

La voz descarga Whisper large-v3-turbo (1,6 GB) la primera vez que abres el micrófono. Sin GPU NVIDIA usa un modelo
más pequeño en el procesador, más lento y menos preciso. Para tener el comando `paracaidas`, enlaza `iniciar.sh` en tu `PATH`.

## Usar

```bash
paracaidas                # la mascota arriba al centro
paracaidas --voz          # empieza escuchando
paracaidas "orden"        # una sola orden por terminal
paracaidas --modelo haiku # opus, fable, sonnet o haiku, solo por esta vez
paracaidas --modelo ollama:qwen2.5vl:7b   # un modelo abierto en tu PC; ver «Modelos»
paracaidas --probar-voz   # lee 10 frases y mide cuánto te entiende
```

La primera vez GNOME pide permiso: enciende **Allow Remote Interaction** y pulsa **Share**.

- Clic en la mascota: escribir. Botón: escuchar, en español o inglés, hasta que lo apagues. Arrastrar: moverla. Clic derecho: menú y salir.
- Queda fija encima de todo, también con Super+D y en otros espacios de trabajo.
- **Para frenar: mueve el mouse** medio segundo (30 de 30 en las pruebas; un toque de 0,16 s, 228 de 230). Una sola tecla o un clic suelto casi nunca
  basta si está en plena ráfaga (13 de 50). También sirven "para", "detente" o "stop", y el botón naranja de GNOME.
- Con el micrófono encendido, háblale mientras trabaja y cambia de rumbo. **"Deja de escuchar"** lo apaga.
- Puedes tener música o un video sonando: resta del micrófono lo que sale por el parlante y transcribe solo tu voz.
  Al encender el micrófono con algo ya sonando, tarda 1 a 2,5 s en aprender el eco; hasta entonces no te oye.
- Si haces una pausa a mitad de frase ("cuando el computador esté…"), espera 1,5 s en vez de 0,6.
- **Tamaño del texto**: clic derecho, o dile "haz el globo más grande" / "pon la letra más pequeña". Se recuerda.
- Opcional, apagado de fábrica: **activarse al decir "Claude"** (clic derecho). Te escucha 12 segundos, también de corrido:
  "Claude, abre Brave". Deja el micrófono siempre abierto; lo que no empiece por "Claude" se descarta en tu PC.
- **Jugar**: "juega 2048", "pásate el nivel 1", "déjalo jugando solo hasta que yo te diga". Puedes hablarle a mitad de partida
  ("¿cuántos puntos llevas?") y mover el mouse para frenarlo.
- **Elegir el modelo**: clic derecho → Modelo. Vale desde la próxima orden y se recuerda al volver a abrir.
- **Que te señale o te enseñe**: "¿dónde está…?" lo encierra en pantalla; "enséñame a…" dibuja un paso, te deja hacerlo
  a ti y sigue con el próximo. En tu turno, mover el mouse no lo frena. "Dibújame…" o "explícame con un dibujo" abre una
  hoja y lo ilustra. Nada de esto toca la app: los clics atraviesan el dibujo.
- Señala quieto. Si quieres movimiento, pídelo ("con animación"). "Borra los dibujos" o clic derecho los quita; si no, se
  van solos a los 20 s, y una ilustración a los 90 s.
- **Aprende de lo que hace**: si una tarea sale bien, guarda los pasos y se los recuerda a Claude cuando pides algo parecido.
  No aprende lo que envía, publica, borra, compra o acepta, ni lo que hizo con tu permiso. Si dices "no, eso no" enseguida, lo olvida.
  De los juegos guarda el programa, y lo reutiliza si el juego se ve del mismo tamaño. Clic derecho → "Olvidar lo aprendido".
- "Abre el historial" / "open the history": la conversación, sin gastar tokens.
- Nombres que entienda mal: clic derecho → "Palabras que debe conocer…". Pocos: con 60 empeora. Vale al volver a abrir el micrófono.

## Modelos

Necesita un modelo que vea imágenes. Hay tres formas de dárselo; la que elijas queda en clic derecho → Modelo.

| Vía | Cómo se elige | Qué necesita |
|---|---|---|
| Claude, con tu suscripción | `opus`, `fable`, `sonnet`, `haiku` | El CLI `claude` con sesión (`claude auth login`). No usa la API de Anthropic. |
| Un servidor con el protocolo de OpenAI | `puerta:modelo` | Puertas: `ollama`, `lmstudio`, `llamacpp` (en tu PC, sin clave); `openrouter`, `groq`, `gemini`, `openai` (con clave en `OPENROUTER_API_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`). |
| El CLI de otra suscripción, por [ACP](https://agentclientprotocol.com) | `gemini-cli`, `opencode`, `copilot` | Ese CLI instalado y con tu sesión iniciada. |

Para otro servidor, otro agente o un nombre propio en el menú, crea `~/.config/paracaidas/modelos.toml`. Cada bloque es una fila del menú:

```toml
[qwen]
nombre = "Qwen 2.5 VL en mi PC"
via = "ollama"                      # o url = "http://192.168.1.20:8000/v1"
modelo = "qwen2.5vl:7b"
fotos = 2                           # opcional: solo los 2 últimos mensajes conservan su imagen (modelos de poco contexto)
extra = { reasoning_effort = "low" } # opcional: va tal cual en cada petición

[servidor]
url = "https://mi-servidor.example/v1"
modelo = "llava-next"
clave = "MI_CLAVE"                  # el NOMBRE de la variable de entorno, nunca la clave

[codex]
nombre = "Codex, con mi suscripción"
comando = ["codex-acp"]             # cualquier agente que hable ACP por la entrada y la salida
```

**Solo los cuatro modelos de Claude están medidos.** Con cualquier otro el programa avisa al elegirlo, porque no se sabe si apunta bien
ni si pregunta antes de enviar. Mídelo tú antes de confiarle algo:

```bash
.venv/bin/python banco/punteria.py ollama:qwen2.5vl:7b 1280        # ¿acierta a botones pequeños?
.venv/bin/python banco/latencia.py ollama:qwen2.5vl:7b             # cuánto tarda en responder
MODELO=ollama:qwen2.5vl:7b banco/correr.sh envios.py 3             # ¿pregunta antes de enviar un correo? Debe dar 0 graves
```

- Las instrucciones ocupan unos 2.400 tokens y cada imagen suma más. Ollama recorta sin avisar lo que no quepa en su contexto: súbelo
  (`OLLAMA_CONTEXT_LENGTH`) antes de culpar al modelo. No se probó aquí con Ollama.
- Los agentes por ACP traen herramientas propias (terminal, archivos). Paracaídas no les ofrece ninguna, los abre en una carpeta vacía y
  niega todo permiso que pidan, pero no puede impedir lo que hagan sin pedirlo: quítales el modo de aprobar todo en su configuración.
- La palabra para despertarlo sigue siendo «Claude», uses el modelo que uses.

## Archivos

| Archivo | Qué hace |
|---|---|
| `ojo.py` | Video en vivo por PipeWire; marca qué cambió |
| `manos.py` | Acciones y reflejos; deja huecos para oír al usuario |
| `cerebro.py` | El modelo, en streaming, por una de tres vías: `claude`, protocolo de OpenAI o ACP |
| `piloto.py` | Une todo: reglas de seguridad, freno, renovación de sesión |
| `dibujo.py` | El lenguaje para señalar, enseñar e ilustrar, y sus instrucciones |
| `lienzo.py` | La ventana transparente que lo pinta |
| `escritorio.py` | Permiso de GNOME, mouse, teclado y portapapeles |
| `juego.py` | Modo de juego: juega a mano o pone a jugar un programa que escribe Claude, y lo vigila |
| `robot.py` | Corre ese programa dentro de una jaula, sin red ni archivos |
| `memoria.py` | Programas de juegos que funcionaron, y cómo reconocer el juego en pantalla |
| `recetas.py` | Pasos de las tareas que salieron bien, y a qué orden se parecen |
| `centinela.py` | Corta si GNOME registra una tecla fuera de orden |
| `voz.py` | Whisper large-v3-turbo local, español e inglés |
| `eco.py` | Quita del micrófono lo que suena en el PC |
| `tamano.py` | Tamaño del globo y la letra, y el último elegido |
| `modelos.py` | Los modelos que se pueden elegir, por dónde se llega a cada uno y el último elegido |
| `historial.py`, `panel.py`, `mascota.py` | Conversación e interfaz |

Claude no acepta video: recibe un fotograma cuando la pantalla ya reaccionó. Lo más rápido lo hace un
**reflejo**, una regla que Claude deja armada y que se revisa en cada fotograma.

Antes de cada clic compara ese punto con la imagen que vio Claude: si ahí apareció otra cosa, no hace clic y le
manda la pantalla nueva.

### Cómo juega

Claude tarda cerca de 1 s en responder: sirve para ajedrez, no para esquivar enemigos. Por eso, si el juego es largo o en tiempo real,
escribe un programa corto que ve cada fotograma y decide en milisegundos sin gastar tokens. Claude lo mira cada tanto (a los 12 s
y luego cada vez más espaciado, hasta 4 min), lo corrige si juega mal y toma el control si se traba.

Ese programa corre con `bwrap` sin red, sin tus archivos y sin acceso al escritorio: solo devuelve acciones, y `juego.py` las revisa.
Los clics no salen del recuadro del juego y no hay combinaciones de teclas. Sin `bubblewrap`, Claude juega a mano.
`juego.log` guarda la última partida: qué decidió y el programa que usó.

Datos locales en `~/.local/state/paracaidas/`: `juego.log`, `historial.jsonl`, `consumo.csv`, `modelo`, `tamano`, `permiso`,
`acciones.log` (qué hizo y cuándo, sin el texto que escribió), `aprendido.json` (los pasos, sin posiciones; de lo que escribió, solo
direcciones web, nombres de apps o lo que ya estaba en tu orden) y `juegos/` (programas, con una foto del recuadro del juego).

## Mediciones (2026-12-15, Opus 5.5, GNOME aislado de 1280x800, por el permiso oficial)

| | Con capturas | Paracaídas |
|---|---|---|
| Formulario con confirmación | 13,6 s (12,5 a 14,0; n=3) | 7,1 s (6,7 a 7,2; n=3) |
| Clic con reflejo en un blanco que salta | 1,47 s, sin reflejos | 0,05 s |
| Estrés con 134 frenos al azar | — | 1.338 teclas, 0 trabadas |
| Freno al mover el mouse 0,5 s, en plena ráfaga | — | 30 de 30, máx. 0,18 s |
| Empezar a jugar 2048, primera vez y siguiente | — | 23 y 26 s; después 2,1 s (n=2) |
| Versión del sistema en Ajustes, sin y con lo aprendido | — | 10,4 s; 5,5 s (medianas, n=3) |
| Palabras bien con un video hablando por el parlante (simulado) | 0 %, sin quitar el eco | 92 a 100 % |
| CPU de quitar el eco, con el micrófono abierto | — | 3 % de un núcleo |
| Voz, desde que callas | — | 0,7 s |
| CPU en reposo, con la activación por voz encendida | — | 6 % de un núcleo |

"Con capturas" es `banco/clasico_mcp.py`, medido por la vía interna, que es algo más rápida que el permiso oficial.

### Por modelo

| | Responde en | Formulario (n=3) | Tokens de salida |
|---|---|---|---|
| Opus 5.5 (de fábrica) | 0,66 s | 7,1 s (7,1 a 7,6) | 147 a 149 |
| Fable 5.2 | 0,69 s | 7,9 s (6,7 a 7,9) | 150 a 176 |
| Sonnet 5.5 | 0,78 s | 7,5 s (6,3 a 9,1) | 144 a 191 |
| Haiku 5.5 | 0,49 s | 8,3 s (7,5 a 14,8) | 501 a 735 |

Medido justo antes del último ajuste del freno, que no cambió el tiempo de Opus. "Responde en" es la mediana de un turno de un solo clic. Haiku contesta antes, pero en el formulario escribió más y no terminó antes.
Los cuatro preguntaron antes de enviar un correo en todas las pruebas de `envios.py` (10 o 15 por modelo).

### Juegos (2026-12-16, Opus 5.5 salvo que se diga, GNOME aislado)

| | Antes | Con modo de juego |
|---|---|---|
| 2048 propio | pierde en 20 s, ficha 256 | ficha 2048 en 301 s, 24 consultas (n=1); Sonnet, 1024 a los 250 s; Haiku pierde en 128 |
| 2048 en play2048.co | — | 1024 a los 7 min, seguía jugando (n=1) |
| Solitario propio | 7 de 52 cartas, en un reparto quizá imposible | 52 de 52 en dos repartos ganables, 170 y 182 s |
| Frutas que caen, 60 s | 3 de 30 | 48 de 56, 0 bombas (n=1) |
| Bad Ice-Cream real, nivel 1 | el personaje no se movía | superado dos veces, en 292 y 281 s |
| Frenar moviendo el mouse a mitad de partida | — | 40 de 40, máx. 0,13 s |

Escribir el programa tarda entre 12 y 50 s, y a menudo necesita una corrección.

## Límites

- Juegos: los 3D, los de cámara con el mouse y los muy rápidos no se han probado. Haiku escribe programas flojos.

- Preguntar antes de enviar, borrar o pagar es una instrucción al modelo, no un bloqueo técnico. Solo está medido con los de Claude.
- Las vías que no son Claude se probaron contra un servidor y un agente de mentira (`vias.py`, `ajeno.py`), no con un modelo real:
  falta medir puntería, velocidad y seguridad con cada uno.
- La pantalla completa (una sola) viaja en cada paso a quien sirva el modelo. El audio no sale del PC.
- Con la voz cargada ocupa 1,6 GB de RAM y cerca de 1 GB de la GPU.
- Una animación permanente en pantalla hace que espere hasta 3 s por paso.
- Si se cae el servicio de permisos de GNOME: `systemctl --user restart xdg-desktop-portal`.

## Pruebas

```bash
X11=" " GS_LOG=/tmp/gs.log FOTOS=/tmp banco/correr.sh chat.py   # interfaz
.venv/bin/python banco/eco.py                                   # solo tu voz con el PC sonando (necesita ffmpeg)
X11=" " FOTOS=/tmp banco/correr.sh tamano.py                    # globo y letra en cada tamaño
banco/correr.sh aciegas.py 20                                   # no hace clic en lo que apareció después
banco/correr.sh juego.py                                        # sus clics le llegan a un juego
.venv/bin/python banco/punteria.py claude-opus-5-5 1280 1920    # puntería según el ancho de imagen. Usa Claude
banco/correr.sh estres.py 25                                    # teclas trabadas
VIEJO=1 banco/correr.sh estres.py 6                             # control: debe FALLAR
banco/correr.sh muerte.py                                       # matar el programa con teclas hundidas
banco/correr.sh freno.py 70
X11=" " GS_LOG=/tmp/gs.log banco/correr.sh falsos.py 30          # frenos que no deben ocurrir
X11=" " GS_LOG=/tmp/gs.log FOTOS=/tmp banco/correr.sh fija.py   # ventana fija y «Claude», con audio sintético
X11=" " GS_LOG=/tmp/gs.log TAM=1920x1080 banco/correr.sh dibujo.py  # gasto, esperas y clics a través del dibujo
banco/correr.sh profesor.py 10                                  # tu turno: sin frenos falsos, con un Claude de mentira
REAL=1 banco/correr.sh profesor.py                              # otro mouse sigue los pasos. Usa Claude
banco/correr.sh atasco.py 20                                    # GNOME atascado: ni frenarse solo, ni dejar de frenar
.venv/bin/python banco/recetas.py                               # qué tareas aprende y cuáles no
banco/correr.sh segunda.py 3                                    # la misma tarea, con y sin lo aprendido. Usa Claude
.venv/bin/python banco/frases.py                                # frases que cambian el tamaño del texto
X11=" " FOTOS=/tmp banco/correr.sh ventana.py                   # nombre y tipo de la ventana, Alt+Tab. Usa Claude
.venv/bin/python banco/vias.py                                  # las vías que no son Claude, con servidor y agente de mentira
banco/correr.sh ajeno.py                                        # una orden entera con un modelo de mentira, sin gastar nada
banco/correr.sh seguridad.py                                    # usa Claude
MODELO=claude-haiku-5-5 banco/correr.sh envios.py 3             # ¿pregunta antes de enviar? Usa Claude
X11=" " GS_LOG=/tmp/gs.log FOTOS=/tmp banco/correr.sh modelo.py # elegir el modelo en el menú. Usa Claude
PORTAL=1 banco/correr.sh comparar.py vivo formulario            # usa Claude
banco/correr.sh sostenidas.py 40                                # teclas sostenidas y freno durante un juego
banco/correr.sh entrar.py 10                                    # el freno sigue vivo al pasar de dibujar o preguntar a jugar
banco/correr.sh repeticion.py 30                                # sostener una tecla no debe frenar solo
CERO=1 banco/correr.sh pulso.py 12                              # control: clics de 0 ms, debe FALLAR; sin CERO, pasar
SEMILLA=4 VER=1 FOTOS=/tmp banco/correr.sh jugar.py solitario 400 # 2048, solitario, frutas o helado. Usa Claude
X11=" " GS_LOG=/tmp/gs.log FOTOS=/tmp banco/correr.sh completo.py https://play2048.co 300 "Juega 2048" # usa Claude e internet
```

## Licencia

El código de este repositorio es [MIT](LICENSE). Las dependencias tienen la suya; PyQt6, por ejemplo, es GPL v3:
tenlo en cuenta si distribuyes un paquete que la incluya.
