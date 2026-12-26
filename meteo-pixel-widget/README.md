# Météo pixel — Version Bureau Linux 🌅

Reproduction fidèle sur ordinateur Linux (GTK 3 + WebKit2) du widget **Météo pixel** (`AxelCorral/meteo-pixel-widget`), avec l'animation pixel-art en temps réel de la vidéo et détection automatique de la localisation.

## Lancer le widget

```bash
./lancer.sh
```

ou depuis le menu d'applications **Météo pixel** (après installation du lanceur).

## Installer dans le menu d'applications (et démarrage automatique)

- Ajouter au menu d'applications :
  ```bash
  ./install-desktop.sh
  ```
- Ajouter aussi au démarrage de la session Linux :
  ```bash
  ./install-desktop.sh --autostart
  ```

## Utilisation

- **Déplacer le widget** : clique-glisse n'importe où sur le paysage. La position est mémorisée automatiquement.
- **Explorer les heures** : clique sur **‹** et **›** (ou flèches clavier `←` / `→`), ou directement sur l'une des 24 barres de température. Clique sur l'heure centrale pour revenir à maintenant.
- **Barre au survol** (en haut à droite quand la souris passe sur le widget) :
  - `📍` Revenir à ta position automatique
  - `↻` Actualiser la météo
  - `⚙` Ouvrir les réglages (ville personnalisée, format *Petit / Moyen / Grand / 5 jours*, décor auto ou parmi les 30 paysages, langue, `°C`/`°F`, animation vidéo ON/OFF, position fenêtre *Premier plan / Sur le bureau / Normale*)
  - `✕` Fermer le widget
- **Icône dans la barre système** : permet d'afficher/masquer le widget, d'ouvrir les réglages ou de quitter.
