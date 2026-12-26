# Paracaídas

Skydive de ChatGPT, pero para Linux y con el modelo que cada quien tenga: Claude por suscripción, modelos abiertos u otras
suscripciones (desde 2026-12-26). Lee `README.md` antes de tocar código.

## Reglas
- **Nunca probar en el escritorio del usuario.** Todo corre con `banco/correr.sh`, en un GNOME aislado. El 2026-12-15
  una versión sin probar por la vía real le dejó teclas muertas en todos los teclados y tuvo que reiniciar.
- **Medir siempre por el permiso oficial (`SesionPortal`)**, que es el que se usa de verdad. `SesionMutter` es solo el "otro
  teclado" de las pruebas: es más rápida y esconde los fallos de orden.
- Todo cambio en `escritorio.py` o `manos.py` exige `estres.py`, `muerte.py` y `freno.py` en verde: 0 avisos de GNOME.
- El freno se mide con 30 repeticiones o más: con 6 pasaron por buenos fallos de 1 en 6. Al comparar con la inactividad de
  GNOME, contar desde que se pregunta, no desde que responde: tarda hasta 23 ms.
- Claude: solo el CLI oficial `claude` con la sesión del usuario, nunca la API de Anthropic. No leer credenciales de nadie: de una
  clave solo se guarda el nombre de su variable de entorno.
- Modelo nuevo en `modelos.NOMBRES` o cambio en `SISTEMA`: correr `envios.py 3` con cada modelo, 0 graves. El 2026-12-15 Haiku y
  Sonnet enviaban sin preguntar 3 y 4 de cada 10 veces: leían «envíalo» como permiso.
- `NOMBRES` es la lista de los medidos. Todo lo demás (puertas, agentes, `modelos.toml`) se avisa como sin medir (`SIN_PROBAR`): no
  quitar ese aviso ni meter un modelo en `NOMBRES` sin medirlo.
- Enviar mensajes: borrador y `ask` siempre. No quitar las reglas de seguridad de `SISTEMA`.

## Vías al modelo (`cerebro.py`, `modelos.py`)
- Tres clases con el mismo contrato: `turno()` que va soltando texto y termina en `fin`, `interrumpir()`, `cerrar()`. `Cerebro(...)` elige.
- Los agentes por ACP son agentes de código con terminal y archivos: no anunciarles ninguna capacidad y negar todo permiso que pidan.
  ACP no tiene dónde poner las instrucciones del sistema: van delante de la primera orden.
- Protocolo de OpenAI: el servidor no guarda nada, la conversación va entera en cada turno. Para cortar al frenar hay que hacer
  `shutdown` del socket; cerrar la respuesta desde otro hilo no desbloquea la lectura.
- Cambio ahí: `vias.py` y `ajeno.py` en verde, y `modelo.py` para la vía de Claude. Ninguna vía ajena se ha probado con un modelo real.

## Eco: transcribir solo la voz del usuario
- Dos `pw-record` (micrófono y monitor de la salida) con el mismo `node.group`. Sin eso se desfasan de a 5 ms y el filtro no sirve.
- `stream.monitor=true` evita que WirePlumber cambie el perfil Bluetooth, pero entrega picos de vúmetro en vez de audio:
  exige `resample.peaks=false`. Con ese error restaba 2 dB en vez de 30, y las pruebas fuera de línea no lo veían.
- Se descartó el `echo-cancel` de PipeWire (WebRTC): con voz encima borraba al usuario (4 a 9 % de palabras bien).
- Cambio en `eco.py` o `voz.py`: `banco/eco.py` en BIEN. Falta medirlo con el micrófono y el parlante reales.

## Clics
- Un clic se sostiene (`PULSO` en `manos.py`): de uno de 1 ms un juego ve 4 de 40. No bajarlo sin correr `juego.py`.
- `\n` dentro de `t` es Shift+Enter a propósito: con Enter envió un mensaje sin permiso (2026-12-16).

## Dibujo (`dibujo.py`, `lienzo.py`)
- **Señalar sale quieto.** Cajas, flechas, círculos, notas y pasos no se animan salvo que el usuario lo pida (decisión del
  2026-12-16). Solo las ilustraciones en `hoja` se van trazando.
- Todo lo que aparezca, desaparezca o se mueva debe pasar por `Lienzo._zonas`: si no, el video lo toma por una reacción de
  la app y cada espera sube de 0,25 a 3 s.
- `tuyo` = te toca a ti o solo está dibujando: el freno por mouse se apaga. Vuelve en `_ceder(False)`, antes de cualquier
  acción de las manos. No mover ese orden. Cambios ahí: `profesor.py`, además de las pruebas de siempre.
- Una excepción en un evento de Qt cierra el programa: una línea mala se salta, nunca se propaga.
- Mutter 48 no trae `layer-shell`; OpenGL no fue más barato que repintar solo la zona que cambia.

## Trampas de GNOME 48 ya resueltas
- El portal atiende las llamadas en paralelo: sin esperar respuesta, las teclas llegan en desorden y quedan hundidas.
- Una lectura fallida del portapapeles (vacío o propio) tumba `xdg-desktop-portal-gnome`.
- Las señales del portapapeles llegan mezcladas entre sesiones: filtrar por sesión.
- En pantalla quieta no llegan fotogramas: no usar eso como señal de corte.
- El teclado virtual descarta en silencio las tildes: se pegan.

- Una tecla hundida más de 0,5 s se autorrepite y GNOME la cuenta como entrada ajena: frenaba sola. Ver `Manos.retocar`.

- GNOME se atasca con carga alta (130 a 380 ms) y registra tarde lo que enviamos: parecía tuyo y frenaba solo (7 de 12 al congelarlo a
  propósito). Ver `_guardia` y `Manos.demora`. Cambio ahí: `atasco.py`, que también mide que tu mouse siga frenando con GNOME a tirones.
- Qt olvida el tipo «dock» al cambiar `WindowTransparentForInput`: hay que volver a ponerlo, o la ventana sale en Alt+Tab.

## Lo aprendido (`recetas.py`, `memoria.py`)
- Guardar todo lo que hizo, con sus rodeos, no aceleraba nada (9,8 s contra 9,3): por eso Claude escribe al terminar la línea `ruta`.
- Nunca aprender una tarea con `ask`, ni de enviar, publicar, borrar, pagar o aceptar: sería un permiso que se hereda. Lo prueba `recetas.py` del banco.
- Los pasos se le sugieren a Claude, no se repiten a ciegas. Los clics van sin posición a propósito.
- Un programa de juego solo arranca si lo fijo del tablero se ve igual; si no, sirve de base para adaptarlo.

## Modo de juego (`juego.py`, `robot.py`)
- Se entra con la acción `play`. El código que escribe Claude corre solo en la jaula (`bwrap`) y todo lo que pide pasa por `traducir()`:
  no ampliar esa lista con combinaciones de teclas ni clics fuera del recuadro.
- `bwrap --die-with-parent` mira al hilo que lo lanzó: por eso la jaula se abre desde `_PARTERO`.
- Si juega mal, leer `~/.local/state/paracaidas/juego.log` antes de tocar nada.
- Al entrar a jugar el freno tiene que estar encendido: `_jugar` llama a `_ceder(False)`. Lo prueba `entrar.py`.
- Cambios aquí exigen `sostenidas.py`, `repeticion.py`, `entrar.py` y una partida de `jugar.py`. El marcador es el del juego, no lo que diga Claude.

## Interfaz
Copia de Skydive (emblema + pastilla arriba al centro) con una mascota pixel art en vez del logo. Un estado, una animación.
Mientras trabaja, los clics la atraviesan y el historial se oculta. El video ignora esa zona.

## Repo público
- `paracaidas/mascota_local.py` está en `.gitignore` a propósito: no subirla. Las reglas de Anthropic no permiten publicar
  elementos visuales que imiten los de Claude Code. La mascota pública es `mascota.py`.
- Nada personal en el código ni en los commits (correo `noreply` de GitHub).

## Pendiente
- Probar las vías ajenas con modelos reales (2026-12-26: en el equipo no había Ollama ni otro CLI): `punteria.py`, `latencia.py` y
  `envios.py 3` con cada uno. Puede hacer falta decirles el tamaño de la imagen o adaptar las coordenadas.
- Freno con un movimiento de 0,16 s: 228 de 230 (2026-12-16). Con `CONFIRMA` en 0,02 fue 100 de 100, pero confundía teclas propias
  registradas 28 y 35 ms tarde. El «2 de 155 al pasar de dibujar a jugar» era probablemente eso mismo; no se repitió (0 de 135).
- `segunda.py` se midió solo con Opus y en Ajustes. Falta ver en uso real si una ruta aprendida estorba.
- Activarse al decir «Claude»: apagado de fábrica por decisión del usuario (2026-12-15), no descartado. No borrar el código.
  Se enciende en el menú o con `PARACAIDAS_ESPERA=1`. Falta medir despertares falsos con voz real.
- Primer uso real el 2026-12-15: 5 min, unas 18 tareas, 0 teclas trabadas, 3 frenos por el usuario. Falta uso prolongado.
- Medir la voz con su micrófono (`paracaidas --probar-voz`).
