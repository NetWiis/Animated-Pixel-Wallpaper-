#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

install_deps() {
  if command -v apt-get >/dev/null 2>&1; then
    echo "Installation des paquets système (Debian / Ubuntu / Linux Mint)..."
    sudo apt-get update
    sudo apt-get install -y python3 python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 gjs || \
    sudo apt-get install -y python3 python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 cjs
  elif command -v dnf >/dev/null 2>&1; then
    echo "Installation des paquets système (Fedora)..."
    sudo dnf install -y python3 python3-gobject python3-cairo gtk3 libwnck3 gjs
  elif command -v pacman >/dev/null 2>&1; then
    echo "Installation des paquets système (Arch Linux)..."
    sudo pacman -Sy --needed python python-gobject python-cairo gtk3 libwnck3 gjs
  else
    echo "Gestionnaire de paquets non reconnu. Installe manuellement : python3-gi, cairo, gtk3, libwnck3 et gjs (ou cjs)."
  fi
}

if [[ "${1:-}" == "--deps" ]]; then
  install_deps
  shift
fi

if ! command -v cjs >/dev/null 2>&1 && ! command -v gjs >/dev/null 2>&1; then
  echo "Erreur : ni 'cjs' ni 'gjs' n'est installé. Lance : ./install.sh --deps"
  exit 1
fi

if ! python3 -c "import gi, cairo; gi.require_version('Gtk', '3.0')" >/dev/null 2>&1; then
  echo "Erreur : dépendances Python GTK3/Cairo manquantes. Lance : ./install.sh --deps"
  exit 1
fi

bash "$ROOT/pixel-room-wallpaper/install-desktop.sh" --autostart

echo "Lancement de Pixel Room..."
nohup python3 "$ROOT/pixel-room-wallpaper/pixel_room_wallpaper.py" >/dev/null 2>&1 &
echo "Pixel Room est installé et lancé sur ton bureau."
