# Pixel Room — Dossier du fond d'écran animé

Ce dossier contient l'application tout-en-un (`pixel_room_wallpaper.py`) et le générateur de scène pixel-art (`render_room_wallpaper.mjs`).
Pour la documentation complète (installation globale, désinstallation et guide de personnalisation), consulte le [**README principal à la racine du dépôt**](../README.md).

## Commandes rapides (depuis ce dossier)

- **Lancer / recharger immédiatement** (remplace proprement l'instance en cours) :
  ```bash
  ./lancer.sh &
  ```
- **Installer le lanceur menu + démarrage automatique** :
  ```bash
  ./install-desktop.sh --autostart
  ```
- **Désinstaller** (depuis la racine du dépôt) :
  ```bash
  ../uninstall.sh
  ```
- **Exécuter les tests smoke** :
  ```bash
  python3 test_smoke.py
  ```

## Fichiers principaux

- `pixel_room_wallpaper.py` : fenêtre bureau GTK 3 / Cairo, superposition temps réel (météo, 5 jours, jauges PC & VPS multi-volumes), pause plein écran `Wnck` et synchro écran verrouillé.
- `render_room_wallpaper.mjs` : rendu pixel-art `480×270` tramé Bayer 8×8 de la chambre (palette jour/crépuscule/nuit, plantes, chat endormi, figurines Evangelion, guirlande, pluie sur vitre).
- `vps-agent/vps_stats_agent.py` : mini-agent HTTP/JSON sans dépendance à installer sur un VPS distant ([voir sa doc](vps-agent/README.md)).
