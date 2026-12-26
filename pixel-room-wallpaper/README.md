# Pixel Room — Fond d'écran animé Pixel-Art Tout-en-un (Météo + Stats PC & VPS)

Unifie en **un seul processus ultra-léger** (GTK 3 + Cairo + `Wnck`) :
1. **Grande baie vitrée météo panoramique** :
   - 34 décors pixel-art (dont Tokyo, Osaka, Kyoto, Séoul, Mont-Saint-Michel, Paris…) avec éclairage réel de l'heure et météo en direct.
   - Effets vitre : gouttes glissant sous la pluie/orage, poussières au soleil par temps clair.
   - Carte **prévisions 5 jours** repliable (bouton `5 jours` ou clic sur la carte).
2. **Bureau PC interactif (PC portable + second écran externe)** :
   - **Grand écran externe** : bascule `[PC | VPS]`, jauges cliquables CPU, RAM + ZRAM, SSD (multi-volumes sur VPS, ex. `/` + `/mnt/data`) et graphique 24 barres.
   - **Écran du PC portable ouvert** : débits Réseau (`↓` / `↑`), courbe réseau, températures capteurs, batterie/secteur et durée d'activité.
   - **Décor** : horloge numérique rétro (`HH:MM`), mini-étagère de figurines Evangelion (`Eva-02`, `Eva-01`, `Eva-00`), guirlande lumineuse et bougie nocturnes, chat roux endormi qui respire (`z Z`), tasse fumante et plantes vertes.
3. **Mode 0 % CPU & Écran verrouillé** :
   - Pause automatique à **0 % CPU** via `Wnck` dès qu'une fenêtre est maximisée ou plein écran.
   - Synchronisation automatique de la scène courante sur l'écran verrouillé Cinnamon (`lock_wallpaper.png`).

## Commandes
- Lancer : `./lancer.sh`
- Activer au démarrage automatique : `./install-desktop.sh --autostart`
- Lancer les tests smoke : `python3 test_smoke.py`
