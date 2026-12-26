#!/usr/bin/env bash
set -euo pipefail

PURGE=0

usage() {
  cat <<'EOF'
Usage: ./uninstall.sh [OPTIONS]

Stops Pixel Room (and any standalone Weather/Stats widgets), removes menu and autostart
entries, and resets the system wallpaper if Pixel Room set it.

Options:
  --purge     Also delete configuration folders (~/.config/pixel-room-wallpaper, etc.)
  -h, --help  Show this help message
EOF
}

for arg in "$@"; do
  case "$arg" in
    --purge) PURGE=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $arg"; usage; exit 1 ;;
  esac
done

echo "-> Stopping Pixel Room / widget processes..."
python3 - <<'PY'
import os, signal
from pathlib import Path

targets = ("pixel_room_wallpaper.py", "meteo_pixel_widget.py", "pc_stats_widget.py")
my_pid = os.getpid()
for entry in Path("/proc").iterdir():
    if not entry.name.isdigit():
        continue
    pid = int(entry.name)
    if pid <= 1 or pid == my_pid:
        continue
    try:
        cmd = (entry / "cmdline").read_bytes().replace(b"\x00", b" ").decode("utf-8", errors="replace")
        if any(t in cmd for t in targets):
            os.kill(pid, signal.SIGTERM)
            print(f"   Stopped: PID {pid}")
    except Exception:
        pass
PY

echo "-> Removing app menu launchers and autostart entries..."
for app in pixel-room-wallpaper meteo-pixel-widget pc-stats-pixel-widget; do
  rm -f "$HOME/.local/share/applications/${app}.desktop"
  rm -f "$HOME/.config/autostart/${app}.desktop"
done

if command -v gsettings >/dev/null 2>&1; then
  for schema in org.cinnamon.desktop.background org.gnome.desktop.background org.gnome.desktop.screensaver; do
    cur="$(gsettings get "$schema" picture-uri 2>/dev/null || true)"
    if [[ "$cur" == *"pixel-room-wallpaper/lock_wallpaper.png"* ]]; then
      gsettings reset "$schema" picture-uri 2>/dev/null || true
      gsettings reset "$schema" picture-uri-dark 2>/dev/null || true
      echo "   Reset wallpaper on $schema"
    fi
  done
fi

if [[ "$PURGE" -eq 1 ]]; then
  echo "-> Removing configuration files (--purge)..."
  rm -rf "$HOME/.config/pixel-room-wallpaper" \
         "$HOME/.config/meteo-pixel-widget" \
         "$HOME/.config/pc-stats-pixel-widget"
else
  echo "   (Configuration kept in ~/.config/pixel-room-wallpaper — run './uninstall.sh --purge' to remove it.)"
fi

echo "Uninstall complete."
