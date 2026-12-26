#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPS_DIR="$HOME/.local/share/applications"
AUTOSTART_DIR="$HOME/.config/autostart"
mkdir -p "$APPS_DIR"

DESKTOP_CONTENT="[Desktop Entry]
Type=Application
Name=Pixel Room (Fond animé Météo & Stats)
Comment=Fond d'écran animé pixel-art intégrant météo locale et statistiques PC
Exec=/usr/bin/python3 \"$DIR/pixel_room_wallpaper.py\"
Icon=$DIR/icon.svg
Terminal=false
Categories=Utility;
StartupNotify=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=3
X-Cinnamon-Autostart-Delay=3
"

printf "%s" "$DESKTOP_CONTENT" > "$APPS_DIR/pixel-room-wallpaper.desktop"
chmod +x "$APPS_DIR/pixel-room-wallpaper.desktop"

if [[ "${1:-}" == "--autostart" ]]; then
  mkdir -p "$AUTOSTART_DIR"
  # Désactive le démarrage simultané des 2 widgets séparés pour éviter les doublons en RAM
  rm -f "$AUTOSTART_DIR/meteo-pixel-widget.desktop" "$AUTOSTART_DIR/pc-stats-pixel-widget.desktop"
  printf "%s" "$DESKTOP_CONTENT" > "$AUTOSTART_DIR/pixel-room-wallpaper.desktop"
  echo "Démarrage automatique activé pour Pixel Room (et widgets séparés désactivés du démarrage)"
fi

echo "Lanceur installé dans le menu d'applications : Pixel Room (Fond animé Météo & Stats)"
