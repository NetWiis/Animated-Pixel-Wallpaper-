# Stats pixel — Widget Performances PC en Pixel Art 🖥️

Jumeau visuel du widget **Météo pixel** pour le bureau Linux Cinnamon (100 % natif GTK 3 + Cairo, lecture directe de `/proc` et `/sys`, sans moteur navigateur).

## Ce qu'il affiche en direct
- **Scène pixel-art animée** : bureau PC avec fenêtre sur le ciel (palette synchronisée à l'heure du jour comme Météo pixel), écran affichant la vraie courbe CPU en direct, routeur Wi-Fi clignotant, tasse fumante et tour vitrée dont les ventilateurs accélèrent avec la charge CPU.
- **CPU** : pourcentage d'utilisation, fréquence en GHz, température processeur (`°C`).
- **RAM & ZRAM** : mémoire vive utilisée / totale et état ZRAM/Swap.
- **Disque NVMe / SSD** : espace utilisé / total, température NVMe et débit de lecture en direct.
- **Réseau (Wi-Fi / Ethernet)** : débits descendants (`↓`) et montants (`↑`) en temps réel.
- **Batterie & Uptime** : niveau de charge et durée d'activité du PC.

## Commandes
- Lancer : `./lancer.sh`
- Installer au menu + démarrage automatique : `./install-desktop.sh --autostart`
