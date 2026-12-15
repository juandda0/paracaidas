#!/usr/bin/env bash
# Corre un comando dentro de un GNOME invisible, con su propio bus, HOME y PipeWire
# compartido. No toca tu escritorio ni tu configuración.
set -euo pipefail
CASA=$(mktemp -d); export REAL_HOME="$HOME"
trap 'for m in doc gvfs; do fusermount3 -uq "$CASA/run/$m" 2>/dev/null || true; done; rm -rf --one-file-system "$CASA"' EXIT
mkdir -p "$CASA/run" "$CASA/.config/glib-2.0/settings"; chmod 700 "$CASA/run"
ln -s "$XDG_RUNTIME_DIR/pipewire-0" "$CASA/run/pipewire-0"
cat > "$CASA/.config/glib-2.0/settings/keyfile" <<'K'
[org/gnome/shell]
welcome-dialog-last-shown-version='9999'
[org/gnome/desktop/session]
idle-delay=uint32 0
K
export PARACAIDAS_AISLADO=1
export GS_LOG="${GS_LOG:-$CASA/gnome.log}"; export PARACAIDAS_LOG_GNOME="$GS_LOG"; : > "$GS_LOG"
export PARACAIDAS_CLAUDE="${PARACAIDAS_CLAUDE:-$(command -v claude || ls -v "$HOME"/.config/Claude/claude-code/*/*/claude | tail -1)}"
env -u DISPLAY -u WAYLAND_DISPLAY HOME="$CASA" XDG_CONFIG_HOME="$CASA/.config" XDG_DATA_HOME="$CASA/.local/share" \
  XDG_STATE_HOME="$CASA/.local/state" XDG_CACHE_HOME="$CASA/.cache" GSETTINGS_BACKEND=keyfile XDG_RUNTIME_DIR="$CASA/run" GIO_USE_VFS=local GVFS_DISABLE_FUSE=1 \
  dbus-run-session -- bash -c '
  gnome-shell --headless --virtual-monitor ${TAM:-1280x800}@60 --wayland-display=paracaidas-$$ ${X11:---no-x11} >"${GS_LOG:-/dev/null}" 2>&1 &
  G=$!; trap "kill $G 2>/dev/null; wait $G 2>/dev/null || true" EXIT
  for _ in $(seq 60); do busctl --user status org.gnome.Mutter.ScreenCast >/dev/null 2>&1 && break; sleep .25; done
  sleep 2; export WAYLAND_DISPLAY=paracaidas-$$ GDK_BACKEND=wayland
  if [ "${X11:-}" = " " ]; then
    export DISPLAY=$(grep -oE "X11 display :[0-9]+" "$GS_LOG" | grep -oE ":[0-9]+" | head -1) XAUTHORITY=$(ls "$XDG_RUNTIME_DIR"/.mutter-Xwaylandauth.* | head -1)
  fi
  "$@"' _ "$@" 2> >(grep -v "dbus-daemon\[" >&2)
