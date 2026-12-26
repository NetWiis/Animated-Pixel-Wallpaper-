#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AUTOSTART=1
LAUNCH=1
FORCE_DEPS=0

usage() {
  cat <<'EOF'
Usage : ./install.sh [OPTIONS]

Installe et lance Pixel Room (fond d'écran animé météo + stats PC/VPS).
Si des paquets système manquent (GTK3, Cairo, Wnck, GJS/CJS), ils sont installés automatiquement.

Options :
  --deps          Forcer la vérification/installation des paquets système
  --no-autostart  Installer dans le menu d'applications sans lancement au démarrage du PC
  --no-launch     Ne pas démarrer le fond d'écran immédiatement après l'installation
  -h, --help      Afficher cette aide
EOF
}

for arg in "$@"; do
  case "$arg" in
    --deps) FORCE_DEPS=1 ;;
    --no-autostart) AUTOSTART=0 ;;
    --no-launch) LAUNCH=0 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Option inconnue : $arg"; usage; exit 1 ;;
  esac
done

install_deps() {
  if command -v apt-get >/dev/null 2>&1; then
    echo "-> Installation des paquets système (Debian / Ubuntu / Linux Mint)..."
    sudo apt-get update
    sudo apt-get install -y python3 python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 gir1.2-ayatanaappindicator3-0.1 gjs || \
    sudo apt-get install -y python3 python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 cjs
  elif command -v dnf >/dev/null 2>&1; then
    echo "-> Installation des paquets système (Fedora)..."
    sudo dnf install -y python3 python3-gobject python3-cairo gtk3 libwnck3 libayatana-appindicator-gtk3 gjs
  elif command -v pacman >/dev/null 2>&1; then
    echo "-> Installation des paquets système (Arch Linux)..."
    sudo pacman -Sy --needed python python-gobject python-cairo gtk3 libwnck3 libayatana-appindicator gjs
  else
    echo "Gestionnaire de paquets non reconnu."
    echo "Installe manuellement : python3-gi, python3-cairo, gtk3, libwnck3 et gjs (ou cjs)."
    exit 1
  fi
}

needs_deps() {
  if ! command -v python3 >/dev/null 2>&1; then
    return 0
  fi
  if ! command -v cjs >/dev/null 2>&1 && ! command -v gjs >/dev/null 2>&1; then
    return 0
  fi
  if ! python3 -c "import gi, cairo; gi.require_version('Gtk', '3.0'); gi.require_version('Pango', '1.0'); gi.require_version('PangoCairo', '1.0'); gi.require_version('Wnck', '3.0'); from gi.repository import Gtk, Pango, PangoCairo, Wnck" >/dev/null 2>&1; then
    return 0
  fi
  return 1
}

if [[ "$FORCE_DEPS" -eq 1 ]] || needs_deps; then
  install_deps
fi

if [[ "$AUTOSTART" -eq 1 ]]; then
  bash "$ROOT/pixel-room-wallpaper/install-desktop.sh" --autostart
else
  bash "$ROOT/pixel-room-wallpaper/install-desktop.sh"
fi

if [[ "$LAUNCH" -eq 1 ]]; then
  echo "-> Démarrage de Pixel Room..."
  nohup python3 "$ROOT/pixel-room-wallpaper/pixel_room_wallpaper.py" >/dev/null 2>&1 &
  echo "Terminé ! Pixel Room tourne sur ton bureau (clique sur 'Réglages' en bas à droite pour le personnaliser)."
else
  echo "Terminé ! Tu peux lancer Pixel Room avec : ./pixel-room-wallpaper/lancer.sh"
fi
