#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPS_DIR="$HOME/.local/share/applications"
AUTOSTART_DIR="$HOME/.config/autostart"
mkdir -p "$APPS_DIR"

DESKTOP_CONTENT="[Desktop Entry]
Type=Application
Name=Météo pixel
Comment=Widget météo en pixel art adapté à votre localisation
Exec=/usr/bin/python3 \"$DIR/meteo_pixel_widget.py\"
Icon=$DIR/icon.svg
Terminal=false
Categories=Utility;
StartupNotify=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=3
X-Cinnamon-Autostart-Delay=3
"

printf "%s" "$DESKTOP_CONTENT" > "$APPS_DIR/meteo-pixel-widget.desktop"
chmod +x "$APPS_DIR/meteo-pixel-widget.desktop"

if [[ "${1:-}" == "--autostart" ]]; then
  mkdir -p "$AUTOSTART_DIR"
  printf "%s" "$DESKTOP_CONTENT" > "$AUTOSTART_DIR/meteo-pixel-widget.desktop"
  echo "Démarrage automatique activé dans $AUTOSTART_DIR/meteo-pixel-widget.desktop"
fi

echo "Lanceur installé dans le menu d'applications : Météo pixel"
