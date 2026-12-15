# Paracaídas

Control del computador por voz y texto para **GNOME en Wayland**. Mira la pantalla como video en vivo en vez de
pedir capturas, y usa el CLI oficial `claude` que cada quien tenga instalado, con su propia sesión.

![La interfaz con el historial abierto](docs/interfaz.png)

> **Experimental.** Mueve tu mouse, escribe con tu teclado y envía imágenes de tu pantalla completa a Anthropic.
> Vigílalo, y no lo uses con contraseñas ni datos sensibles a la vista.
>
> Proyecto personal, sin relación con Anthropic, OpenAI ni GNOME. La interfaz se inspira en Skydive de ChatGPT.

## Instalar

Probado solo en Debian 13 con GNOME 48, una pantalla de 1080p y una NVIDIA RTX 2050.

```bash
sudo apt install python3-gi python3-gi-cairo python3-pyqt6 gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 gstreamer1.0-pipewire pipewire-bin libxcb-cursor0
git clone https://github.com/juandda0/paracaidas && cd paracaidas
claude auth login     # tu propia cuenta, en el CLI oficial
./iniciar.sh          # la primera vez prepara el entorno (necesita uv)
```

La voz descarga Whisper large-v3-turbo (1,6 GB) la primera vez que abres el micrófono. Sin GPU NVIDIA usa un modelo
más pequeño en el procesador, más lento y menos preciso. Para tener el comando `paracaidas`, enlaza `iniciar.sh` en tu `PATH`.

## Usar

```bash
paracaidas                # la mascota arriba al centro
paracaidas --voz          # empieza escuchando
paracaidas "orden"        # una sola orden por terminal
paracaidas --probar-voz   # lee 10 frases y mide cuánto te entiende
```

La primera vez GNOME pide permiso: enciende **Allow Remote Interaction** y pulsa **Share**.

- **Di "Claude"** y te escucha 12 segundos, en español o inglés. También de corrido: "Claude, abre Brave".
  Para eso el micrófono queda abierto: lo que no empiece por "Claude" se descarta en tu PC. Se apaga con clic derecho.
- Clic en la mascota: escribir. Botón: escuchar sin parar. Arrastrar: moverla. Clic derecho: menú y salir.
- Queda fija encima de todo, también con Super+D y en otros espacios de trabajo.
- **Para frenar: mueve el mouse** (siempre funciona). Una sola tecla o un clic suelto puede no bastar si
  está en plena ráfaga. También sirven "para", "detente" o "stop", y el botón naranja de GNOME.
- Para cambiar de rumbo mientras trabaja: "Claude, mejor…".
- "Abre el historial" / "open the history": la conversación, sin gastar tokens.
- Nombres que entienda mal: agrégalos en `~/.config/paracaidas/palabras.txt`. Pocos: con 60 empeora.

Necesita `claude` con sesión de suscripción (`claude auth login`). No usa la API.

## Archivos

| Archivo | Qué hace |
|---|---|
| `ojo.py` | Video en vivo por PipeWire; marca qué cambió |
| `manos.py` | Acciones y reflejos; deja huecos para oír al usuario |
| `cerebro.py` | Un proceso `claude` siempre abierto, en streaming |
| `piloto.py` | Une todo: reglas de seguridad, freno, renovación de sesión |
| `escritorio.py` | Permiso de GNOME, mouse, teclado y portapapeles |
| `centinela.py` | Corta si GNOME registra una tecla fuera de orden |
| `voz.py` | Whisper large-v3-turbo local, español e inglés |
| `historial.py`, `panel.py`, `mascota.py` | Conversación e interfaz |

Claude no acepta video: recibe un fotograma cuando la pantalla ya reaccionó. Lo más rápido lo hace un
**reflejo**, una regla que Claude deja armada y que se revisa en cada fotograma.

Datos locales en `~/.local/state/paracaidas/`: `historial.jsonl`, `consumo.csv` y `permiso`.

## Mediciones (2026-12-15, Opus 5.5, GNOME aislado de 1280x800, por el permiso oficial)

| | Con capturas | Paracaídas |
|---|---|---|
| Formulario con confirmación | 17,6 s (n=3) | 7,3 s (n=3) |
| Clic con reflejo en un blanco que salta | 1,47 s, sin reflejos | 0,05 s |
| Estrés con frenos al azar | — | 4.653 teclas, 0 trabadas |
| Freno al mover el mouse, en plena ráfaga | — | 25 de 25, máx. 0,12 s |
| Voz, desde que callas | — | 0,7 s |
| CPU en reposo, con micrófono abierto | — | 6 % de un núcleo |

"Con capturas" es `banco/clasico_mcp.py`, medido por la vía interna, que es algo más rápida que el permiso oficial.

## Límites

- Preguntar antes de enviar, borrar o pagar es una instrucción a Claude, no un bloqueo técnico.
- La pantalla completa (una sola) viaja a Anthropic en cada paso. El audio no sale del PC.
- Con la voz cargada ocupa 1,6 GB de RAM y cerca de 1 GB de la GPU.
- Una animación permanente en pantalla hace que espere hasta 3 s por paso.
- Si se cae el servicio de permisos de GNOME: `systemctl --user restart xdg-desktop-portal`.

## Pruebas

```bash
X11=" " GS_LOG=/tmp/gs.log FOTOS=/tmp banco/correr.sh chat.py   # interfaz
banco/correr.sh estres.py 25                                    # teclas trabadas
VIEJO=1 banco/correr.sh estres.py 6                             # control: debe FALLAR
banco/correr.sh muerte.py                                       # matar el programa con teclas hundidas
banco/correr.sh freno.py
X11=" " GS_LOG=/tmp/gs.log FOTOS=/tmp banco/correr.sh fija.py   # ventana fija y «Claude», con audio sintético
banco/correr.sh seguridad.py                                    # usa Claude
PORTAL=1 banco/correr.sh comparar.py vivo formulario            # usa Claude
```

## Licencia

El código de este repositorio es [MIT](LICENSE). Las dependencias tienen la suya; PyQt6, por ejemplo, es GPL v3:
tenlo en cuenta si distribuyes un paquete que la incluya.
