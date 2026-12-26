#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPS_DIR="$HOME/.local/share/applications"
AUTOSTART_DIR="$HOME/.config/autostart"
mkdir -p "$APPS_DIR"

DESKTOP_CONTENT="[Desktop Entry]
Type=Application
Name=Stats pixel
Comment=Widget pixel-art des performances PC (CPU, RAM, Disque, Réseau)
Exec=/usr/bin/python3 \"$DIR/pc_stats_widget.py\"
Icon=$DIR/icon.svg
Terminal=false
Categories=System;Monitor;
StartupNotify=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=4
X-Cinnamon-Autostart-Delay=4
"

printf "%s" "$DESKTOP_CONTENT" > "$APPS_DIR/pc-stats-pixel-widget.desktop"
chmod +x "$APPS_DIR/pc-stats-pixel-widget.desktop"

if [[ "${1:-}" == "--autostart" ]]; then
  mkdir -p "$AUTOSTART_DIR"
  printf "%s" "$DESKTOP_CONTENT" > "$AUTOSTART_DIR/pc-stats-pixel-widget.desktop"
  echo "Démarrage automatique activé dans $AUTOSTART_DIR/pc-stats-pixel-widget.desktop"
fi

echo "Lanceur installé dans le menu d'applications : Stats pixel"
