# Stats pixel — Widget Performances PC autonome

Jumeau visuel du widget **Météo pixel** pour surveiller ton PC Linux en direct (`GTK 3` + `Cairo` + lecture directe `/proc` et `/sys`, < 0,3 % CPU).

> *Note : Si tu utilises le fond d'écran complet [`pixel-room-wallpaper`](../README.md), toutes ces statistiques sont déjà affichées sur les deux écrans du bureau.*

## Ce qu'il affiche

- **Scène bureau PC en pixel-art** synchronisée à l'heure du jour (écran avec courbe CPU en direct, routeur clignotant, tasse fumante et ventilateurs qui accélèrent selon la charge).
- **5 vues cliquables** : **CPU** (`%`, `GHz`, `°C`), **RAM & ZRAM**, **Disque SSD/NVMe** (espace, débit, `°C`), **Réseau** (`↓` / `↑`), **Températures & Batterie/Uptime**.

## Lancer, installer ou désinstaller

- **Lancer** :
  ```bash
  ./lancer.sh
  ```
- **Ajouter au menu + démarrage automatique** :
  ```bash
  ./install-desktop.sh --autostart
  ```
- **Désinstaller** :
  ```bash
  rm -f ~/.local/share/applications/pc-stats-pixel-widget.desktop ~/.config/autostart/pc-stats-pixel-widget.desktop
  # Optionnel : supprimer aussi ses réglages
  rm -rf ~/.config/pc-stats-pixel-widget
  ```
