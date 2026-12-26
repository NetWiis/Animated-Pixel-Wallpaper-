# Météo pixel — Widget Bureau Linux autonome

Adaptation native ultra-légère (`GTK 3` + `Cairo` + `GJS/CJS`, sans navigateur embarqué) du widget **Météo pixel** ([`AxelCorral/meteo-pixel-widget`](https://github.com/AxelCorral/meteo-pixel-widget)), avec 34 paysages/villes en pixel-art animé et détection automatique de la position.

> *Note : Si tu utilises le fond d'écran complet [`pixel-room-wallpaper`](../README.md), la météo y est déjà intégrée dans la baie vitrée.*

## Lancer, installer ou désinstaller

- **Lancer** :
  ```bash
  ./lancer.sh
  ```
- **Ajouter au menu d'applications** :
  ```bash
  ./install-desktop.sh
  ```
- **Activer aussi au démarrage de la session** :
  ```bash
  ./install-desktop.sh --autostart
  ```
- **Désinstaller** :
  ```bash
  rm -f ~/.local/share/applications/meteo-pixel-widget.desktop ~/.config/autostart/meteo-pixel-widget.desktop
  # Optionnel : supprimer aussi ses réglages
  rm -rf ~/.config/meteo-pixel-widget
  ```

## Utilisation

- **Déplacer le widget** : clique-glisse n'importe où sur le paysage (position mémorisée dans `~/.config/meteo-pixel-widget/config.json`).
- **Explorer les heures** : boutons `‹` / `›`, flèches clavier `←` / `→` ou clic sur l'une des 24 barres de température.
- **Barre d'actions au survol** (en haut à droite) : position auto, actualiser, réglages (ville, format *Petit / Moyen / Grand / 5 jours*, choix parmi les **34 décors**, langue, `°C`/`°F`, animation ON/OFF, niveau de fenêtre *Sur le bureau / Normale / Premier plan*) et fermer.
