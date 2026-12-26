# Pixel Room — Fond d'écran animé Pixel-Art pour Linux (Météo + Stats PC & VPS)

![Aperçu crépuscule Kyoto](assets/preview-dusk.png)
![Aperçu nuit Séoul](assets/preview-night.png)

Fond d'écran animé en pixel-art **100 % natif et ultra-léger** (`Python 3` + `GTK 3` + `Cairo` + `GJS/CJS`, ~1 % CPU visible et **0,0 % CPU** dès qu'une fenêtre est maximisée).

Il réunit en une seule scène `480×270` (mise à l'échelle pixel-perfect `×4` en `1920×1080`) :
- **Grande baie vitrée météo en direct** :
  - **34 paysages et villes** (Tokyo, Osaka, Kyoto, Séoul, Mont-Saint-Michel, Paris, New York, Londres, montagne, mer, gare, aéroport…) synchronisés avec ta position ou la ville choisie via Open-Meteo.
  - Éclairage dynamique (aube, jour, crépuscule, nuit), gouttes de pluie sur la vitre, poussières dorées au soleil et **prévisions 5 jours** en un clic (`5 jours`).
- **Setup PC cosy & monitoring temps réel** :
  - **Écran externe** : jauges interactives **CPU**, **RAM / ZRAM**, **SSD** + graphique temps réel, avec bascule `[PC | VPS]` pour surveiller un serveur distant (support multi-volumes ex. `/` + `/mnt/data`).
  - **PC portable ouvert** : débits réseau (`↓` / `↑`), températures capteurs, batterie et uptime.
  - **Décor vivant** : chat roux endormi qui respire (`z Z`), tasse fumante, horloge rétro en direct, mini-étagère de figurines (`Eva-02`, `Eva-01`, `Eva-00`), plantes, bougie et guirlande lumineuse nocturne.
- **Pause intelligente & Écran verrouillé** :
  - Pause automatique à **0 % CPU** via `Wnck` quand une application (navigateur, terminal, jeu…) est maximisée ou en plein écran.
  - Synchronisation automatique de la scène courante avec le fond d'écran système / écran verrouillé (Cinnamon & GNOME).

---

## Compatibilité

- **Environnements X11** : Linux Mint (Cinnamon), Ubuntu / Debian / Fedora / Arch (GNOME sur Xorg, XFCE, MATE).
- Zéro paquet `pip` ni `npm` requis — uniquement les bibliothèques système standard.

---

## Installation rapide (2 commandes)

```bash
git clone https://github.com/NetWiis/Animated-Pixel-Wallpaper-.git
cd Animated-Pixel-Wallpaper-
chmod +x install.sh && ./install.sh --deps
```

*(Si les paquets GTK3 / GJS sont déjà présents, `./install.sh` suffit. Le fond d'écran est automatiquement ajouté au menu d'applications et au démarrage de session.)*

---

## Utilisation

- **Sous le bureau (à gauche)** : courbe de température sur 24 h — clique sur une barre (ou utilise la molette sur la fenêtre) pour explorer la météo heure par heure.
- **Sous le bureau (à droite)** :
  - `5 jours` : affiche/masque les prévisions à 5 jours dans la baie vitrée.
  - `Ma position` : revient à la géolocalisation automatique.
  - `Actualiser` : rafraîchit immédiatement météo et stats.
  - `Réglages` : ville, paysage forcé, langue, FPS / image fixe, pause plein écran et connexion VPS.
- **Sur l'écran externe** : clique sur `CPU`, `RAM` ou `SSD` pour changer le graphique détaillé, ou sur `[PC | VPS]` si un VPS est configuré.

---

## Optionnel : surveiller un VPS distant (via Tailscale / WireGuard)

Un mini-agent Python **sans aucune dépendance** est fourni dans [`pixel-room-wallpaper/vps-agent/`](pixel-room-wallpaper/vps-agent/README.md) :
- Écoute sur l'IP privée Tailscale (`:9107/stats`) avec authentification `Authorization: Bearer <TOKEN>`.
- Agrège automatiquement plusieurs volumes montés (ex. `/` et `/mnt/data` ou `--disk /,/mnt/volume`).

---

## Widgets autonomes inclus

Le dépôt contient aussi les deux widgets de bureau indépendants si tu préfères garder ton propre fond d'écran :
- [`meteo-pixel-widget/`](meteo-pixel-widget/README.md) — Widget météo pixel-art déplaçable.
- [`pc-stats-pixel-widget/`](pc-stats-pixel-widget/README.md) — Widget stats PC pixel-art déplaçable.

---

## Tests

```bash
python3 pixel-room-wallpaper/test_smoke.py
```

---

## Crédits & Licence

- Licence **MIT** ([`LICENSE`](LICENSE)).
- Le moteur de paysages météo extérieurs en pixel-art tramé (`meteo-pixel-widget/web/engine/`) est basé sur le projet original [**meteo-pixel-widget**](https://github.com/AxelCorral/meteo-pixel-widget) d'Axel Corral.
