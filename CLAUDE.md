# Paracaídas

Skydive de ChatGPT, pero para Linux y con la suscripción de Claude. Lee `README.md` antes de tocar código.

## Reglas
- **Nunca probar en el escritorio del usuario.** Todo corre con `banco/correr.sh`, en un GNOME aislado. El 2026-12-15
  una versión sin probar por la vía real le dejó teclas muertas en todos los teclados y tuvo que reiniciar.
- **Medir siempre por el permiso oficial (`SesionPortal`)**, que es el que se usa de verdad. `SesionMutter` es solo el "otro
  teclado" de las pruebas: es más rápida y esconde los fallos de orden.
- Todo cambio en `escritorio.py` o `manos.py` exige `estres.py`, `muerte.py` y `freno.py` en verde: 0 avisos de GNOME.
- Solo el CLI oficial `claude` con la sesión del usuario. No leer credenciales ni usar la API.
- Enviar mensajes: borrador y `ask` siempre. No quitar las reglas de seguridad de `SISTEMA`.

## Trampas de GNOME 48 ya resueltas
- El portal atiende las llamadas en paralelo: sin esperar respuesta, las teclas llegan en desorden y quedan hundidas.
- Una lectura fallida del portapapeles (vacío o propio) tumba `xdg-desktop-portal-gnome`.
- Las señales del portapapeles llegan mezcladas entre sesiones: filtrar por sesión.
- En pantalla quieta no llegan fotogramas: no usar eso como señal de corte.
- El teclado virtual descarta en silencio las tildes: se pegan.

## Interfaz
Copia de Skydive (emblema + pastilla arriba al centro) con una mascota pixel art en vez del logo. Un estado, una animación.
Mientras trabaja, los clics la atraviesan y el historial se oculta. El video ignora esa zona.

## Repo público
- `paracaidas/mascota_local.py` está en `.gitignore` a propósito: no subirla. Las reglas de Anthropic no permiten publicar
  elementos visuales que imiten los de Claude Code. La mascota pública es `mascota.py`.
- Nada personal en el código ni en los commits (correo `noreply` de GitHub).

## Pendiente
- Medir con voz real los despertares falsos de «Claude» (solo se probó con audio sintético).
- Primer uso real el 2026-12-15: 5 min, unas 18 tareas, 0 teclas trabadas, 3 frenos por el usuario. Falta uso prolongado.
- Medir la voz con su micrófono (`paracaidas --probar-voz`).
