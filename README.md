# Pixel Room — Fond d'écran animé Pixel-Art pour Linux (Météo + Stats PC & VPS)

![Aperçu crépuscule Kyoto](assets/preview-dusk.png)
![Aperçu nuit Séoul](assets/preview-night.png)

Fond d'écran animé en pixel-art **100 % natif et ultra-léger** (`Python 3` + `GTK 3` + `Cairo` + `GJS/CJS`).
Consomme **~1 % CPU** quand le bureau est visible et tombe automatiquement à **0,0 % CPU** dès qu'une fenêtre est maximisée ou en plein écran.

## Sommaire

1. [Fonctionnalités](#fonctionnalités)
2. [Compatibilité](#compatibilité)
3. [Installation, mise à jour et désinstallation](#installation-mise-à-jour-et-désinstallation)
4. [Utilisation au quotidien](#utilisation-au-quotidien)
5. [Personnaliser et modifier le fond d'écran](#personnaliser-et-modifier-le-fond-décran)
6. [Optionnel : afficher les stats d'un VPS / serveur distant](#optionnel--afficher-les-stats-dun-vps--serveur-distant)
7. [Utiliser uniquement les petits widgets flottants](#utiliser-uniquement-les-petits-widgets-flottants)
8. [Dépannage (FAQ)](#dépannage-faq)

---

## Fonctionnalités

Une scène `480×270` mise à l'échelle pixel-perfect `×4` (`1920×1080`, et adaptable à toute résolution) :
- **Baie vitrée météo en direct** :
  - **34 paysages et villes** (Tokyo, Osaka, Kyoto, Séoul, Mont-Saint-Michel, Paris, New York, Londres, Rome, mer, montagne, campagne, gare, aéroport…) synchronisés avec ta position ou la ville de ton choix via Open-Meteo (sans clé API).
  - Cycle lumineux réel (aube, jour, crépuscule, nuit), gouttes glissant sur la vitre par temps de pluie, poussières au soleil par temps clair et panneau **prévisions 5 jours** repliable.
- **Bureau cosy & monitoring système temps réel** :
  - **Grand écran externe** : jauges cliquables **CPU**, **RAM / ZRAM**, **SSD** + graphique temps réel, et bouton `[PC | VPS]` pour basculer sur un serveur distant (support multi-disques ex. `/` + `/mnt/data`).
  - **PC portable ouvert** : débits réseau (`↓` / `↑`), températures capteurs, batterie/secteur et durée d'activité.
  - **Décor animé** : chat roux endormi qui respire (`z Z`), tasse de café fumante, horloge numérique rétro (`HH:MM`), étagère de figurines (`Eva-02`, `Eva-01`, `Eva-00`), bougie scintillante et guirlande lumineuse nocturne.
- **Économie d'énergie & Écran verrouillé** :
  - Pause automatique à **0 % CPU** via `Wnck` dès qu'une fenêtre couvre le bureau.
  - Synchronisation automatique de la scène courante avec l'écran verrouillé (Cinnamon & GNOME).

---

## Compatibilité

- **Distributions** : Linux Mint, Ubuntu, Debian, Pop!_OS, Fedora, Arch / Manjaro.
- **Session graphique** : **X11 / Xorg** (Cinnamon, GNOME sur Xorg, XFCE, MATE). *Sur l'écran de connexion, choisis la session Xorg/X11 plutôt que Wayland pour que la couche bureau et la détection plein écran `Wnck` fonctionnent.*
- **Zéro dépendance `pip` ou `npm`** : utilise uniquement les paquets système standard.

---

## Installation, mise à jour et désinstallation

### Installer (en 1 bloc)

`install.sh` détecte ta distribution (`apt`, `dnf` ou `pacman`), installe automatiquement les paquets système s'il en manque, ajoute **Pixel Room** au démarrage de ta session et le lance :

```bash
git clone https://github.com/NetWiis/Animated-Pixel-Wallpaper-.git
cd Animated-Pixel-Wallpaper-
chmod +x install.sh uninstall.sh
./install.sh
```

Options utiles à l'installation :
- `./install.sh --no-autostart` : installe dans le menu d'applications **sans** lancement automatique au démarrage du PC.
- `./install.sh --deps` : force la réinstallation/vérification des paquets système.

### Mettre à jour

```bash
cd Animated-Pixel-Wallpaper-
git pull
./install.sh
```

### Désinstaller proprement

Pour arrêter le fond d'écran, supprimer le démarrage automatique, retirer les raccourcis du menu et rétablir ton fond d'écran système :

```bash
./uninstall.sh
```

Pour supprimer **aussi** tes réglages enregistrés (`~/.config/pixel-room-wallpaper`) :

```bash
./uninstall.sh --purge
```

*(Tu peux ensuite supprimer le dossier `Animated-Pixel-Wallpaper-`.)*

---

## Utilisation au quotidien

- **Explorer la météo heure par heure** : clique sur l'une des 24 barres en bas à gauche sous le bureau, sur `<` / `>`, ou utilise la **molette de la souris** au-dessus de la baie vitrée. Clique sur l'heure centrale pour revenir au direct.
- **Boutons en bas à droite** :
  - `5 jours` : ouvre/ferme la carte des prévisions à 5 jours (cliquer sur la carte la referme aussi).
  - `Ma position` : réactive la géolocalisation automatique.
  - `Actualiser` : force une mise à jour météo + stats PC/VPS.
  - `Réglages` : ouvre la fenêtre de configuration graphique.
- **Écran externe du bureau** : clique sur `CPU`, `RAM` ou `SSD` pour changer la courbe affichée en bas de l'écran, ou sur `[PC | VPS]` lorsqu'un VPS est configuré.
- **Clic droit n'importe où sur le fond** (ou icône dans la barre système) : menu rapide avec *Réglages* et *Quitter*.

---

## Personnaliser et modifier le fond d'écran

Après toute modification d'un fichier `.py` ou `.mjs`, relance simplement :

```bash
./pixel-room-wallpaper/lancer.sh &
```
*(L'ancienne instance est arrêtée proprement et remplacée aussitôt.)*

### 1. Fichier de configuration (`~/.config/pixel-room-wallpaper/config.json`)

Modifiable via le bouton **Réglages** ou directement dans `~/.config/pixel-room-wallpaper/config.json` :

| Clé | Valeurs possibles | Effet |
| --- | --- | --- |
| `location` | `""` (auto) ou `"Kyoto"`, `"Lyon"`… | Ville météo (`""` utilise ta position IP/locale) |
| `decorOverride` | `"auto"`, `"kyoto"`, `"osaka"`, `"seoul"`, `"montsaintmichel"`, `"paris"`, `"mer"`, `"montagne"`… | Force le paysage visible par la fenêtre (34 choix) |
| `temperatureUnit` | `"celsius"` ou `"fahrenheit"` | Unité des températures (`°C` / `°F`) |
| `option` | `"Automatique"`, `"Français"`, `"English"`, `"Español"`, `"Deutsch"`, `"Italiano"`, `"Português"` | Langue de l'interface météo |
| `animated` | `true` / `false` | `false` fige l'image pixel-art à 0 % CPU permanent |
| `autoPauseOnMaximized` | `true` / `false` | Pause automatique quand une fenêtre est maximisée |
| `syncLockWallpaper` | `true` / `false` | Met à jour le fond de l'écran verrouillé selon l'heure/météo |
| `monitor1Source` | `"pc"` ou `"vps"` | Source affichée sur l'écran externe |
| `vpsName` / `vpsUrl` / `vpsToken` | Texte | Nom, URL `http://IP:9107/stats` et token `Bearer` du VPS |

### 2. Changer la vitesse d'animation (FPS)

Dans [`pixel-room-wallpaper/pixel_room_wallpaper.py`](pixel-room-wallpaper/pixel_room_wallpaper.py), cherche `GLib.timeout_add(165, self._on_anim_tick)` :
- `165` ms = **6 FPS** (défaut : fluide et ultra-économe).
- `125` ms = **8 FPS** (plus rapide) ou `250` ms = **4 FPS** (très lent).
- Le nombre d'images du cycle se règle dans `_ensure_scene_frames` (`n_frames = 12`).

### 3. Modifier ou remplacer les figurines sur la mini-étagère

Dans [`pixel-room-wallpaper/render_room_wallpaper.mjs`](pixel-room-wallpaper/render_room_wallpaper.mjs) (tout en bas de `renderFullRoomFrame`), les 3 figurines (`eva02`, `eva01`, `eva00`) sont dessinées en **grille ASCII** très simple (`.` = transparent, chaque lettre correspond à une couleur `#RRGGBB` de sa palette `eva01Pal`, etc.) :
- Modifie les chaînes de caractères pour dessiner tes propres personnages/objets pixel-art.
- Pour retirer la mini-étagère et les figurines, supprime ou commente le bloc `// Mini-étagère de collection` et les 3 appels `drawSprite(...)`.

### 4. Changer les couleurs des murs et de la chambre

Dans [`pixel-room-wallpaper/render_room_wallpaper.mjs`](pixel-room-wallpaper/render_room_wallpaper.mjs), la fonction `buildRoomPalette(hour, sky)` définit les 5 teintes de base en hexadécimal :
- `dayInks` : palette de jour (ombres → mur beige-sable éclairé → reflets clairs)
- `duskInks` : palette dorée/ambrée au lever et coucher du soleil
- `nightInks` : palette bleu nuit cosy
- Suivies des 6 accents colorés (terre cuite, roux/or du chat, LED chaude, bois chêne, plantes vertes, reflets tech).

### 5. Ajouter une nouvelle ville par la fenêtre (en 3 étapes)

1. Ajoute son identifiant (ex. `"lisbonne"`) dans `PLACES` de [`meteo-pixel-widget/web/engine/formats.mjs`](meteo-pixel-widget/web/engine/formats.mjs).
2. Crée `export function lisbonne(e) { ... }` dans [`meteo-pixel-widget/web/engine/cities.mjs`](meteo-pixel-widget/web/engine/cities.mjs) en prenant exemple sur `kyoto` ou `paris`.
3. Ajoute `("lisbonne", "Lisbonne")` dans `DECOR_CHOICES` (et ses coordonnées GPS dans `CITIES` pour la détection auto) de [`meteo-pixel-widget/meteo_pixel_widget.py`](meteo-pixel-widget/meteo_pixel_widget.py).

---

## Optionnel : afficher les stats d'un VPS / serveur distant

Le fichier de l'agent Python (1 seul script **sans aucune dépendance**) est inclus dans le dépôt ici :
[`pixel-room-wallpaper/vps-agent/vps_stats_agent.py`](pixel-room-wallpaper/vps-agent/vps_stats_agent.py)

Il fonctionne avec **n'importe quel type d'accès réseau** (**Tailscale n'est pas obligatoire**) :
- **IP publique classique d'un VPS** (`http://203.0.113.10:9107/stats` ou derrière un domaine `https://...` Nginx/Caddy) — pense simplement à ouvrir le port `9107/tcp` dans ton pare-feu et à garder le `--token` actif.
- **Serveur sur ton réseau local / Homelab / Raspberry Pi / NAS** (`http://192.168.1.50:9107/stats`).
- **VPN privé** (WireGuard, Tailscale, ZeroTier, OpenVPN) en écoutant uniquement sur l'IP du VPN.
- **Tunnel SSH** sans ouvrir aucun port (`--bind 127.0.0.1` sur le VPS, puis `ssh -N -L 9107:127.0.0.1:9107 user@IP_VPS` sur ton PC -> URL `http://127.0.0.1:9107/stats`).

### Installation rapide de l'agent sur le serveur distant

1. Copie [`pixel-room-wallpaper/vps-agent/vps_stats_agent.py`](pixel-room-wallpaper/vps-agent/vps_stats_agent.py) sur ton serveur :
   ```bash
   scp pixel-room-wallpaper/vps-agent/vps_stats_agent.py USER@IP_SERVEUR:/tmp/vps_stats_agent.py
   ```
2. En SSH sur le serveur, lance ce bloc (écoute par défaut sur `0.0.0.0:9107` protégé par un token aléatoire ; remplace `BIND_IP="0.0.0.0"` par une IP VPN ou `127.0.0.1` si tu préfères restreindre l'interface) :
   ```bash
   sudo mkdir -p /opt/vps-stats-agent
   sudo mv /tmp/vps_stats_agent.py /opt/vps-stats-agent/vps_stats_agent.py

   BIND_IP="0.0.0.0"
   TOKEN=$(openssl rand -hex 16)
   PUBLIC_IP=$(hostname -I | awk '{print $1}')
   echo "URL à mettre dans Pixel Room   : http://${PUBLIC_IP}:9107/stats"
   echo "Token à mettre dans Pixel Room : ${TOKEN}"

   sudo tee /etc/systemd/system/vps-stats-agent.service >/dev/null <<EOF
   [Unit]
   Description=VPS Stats Agent (Pixel Room)
   After=network-online.target
   Wants=network-online.target

   [Service]
   Type=simple
   ExecStart=/usr/bin/python3 /opt/vps-stats-agent/vps_stats_agent.py --bind ${BIND_IP} --port 9107 --token ${TOKEN} --disk /
   Restart=always
   RestartSec=5
   User=nobody
   NoNewPrivileges=true

   [Install]
   WantedBy=multi-user.target
   EOF

   sudo systemctl daemon-reload
   sudo systemctl enable --now vps-stats-agent.service
   ```
   *(Si tu utilises l'IP publique du VPS avec un pare-feu UFW actif : `sudo ufw allow 9107/tcp` — ou `sudo ufw allow from IP_DE_TON_PC to any port 9107 proto tcp` pour n'autoriser que chez toi.)*
3. Dans **Pixel Room**, clique sur **Réglages** en bas à droite et colle l'**URL** et le **Token**.

- **Plusieurs disques** : `/mnt/data` est détecté automatiquement s'il est monté ; pour d'autres volumes, ajoute `--disk /,/mnt/data,/mnt/backup`.
- Guide détaillé (reverse-proxy HTTPS, multi-disques, désinstallation de l'agent) : [`pixel-room-wallpaper/vps-agent/README.md`](pixel-room-wallpaper/vps-agent/README.md).

---

## Utiliser uniquement les petits widgets flottants

Si tu préfères conserver ta propre photo de fond d'écran et poser uniquement des widgets pixel-art déplaçables :

1. Désactive l'autostart du fond complet : `./uninstall.sh`
2. Lance ou installe au choix :
   - **Widget Météo seul** : `./meteo-pixel-widget/install-desktop.sh --autostart` puis `./meteo-pixel-widget/lancer.sh &` ([doc](meteo-pixel-widget/README.md))
   - **Widget Stats PC seul** : `./pc-stats-pixel-widget/install-desktop.sh --autostart` puis `./pc-stats-pixel-widget/lancer.sh &` ([doc](pc-stats-pixel-widget/README.md))

---

## Dépannage (FAQ)

- **Le fond d'écran s'ouvre comme une fenêtre normale ou passe devant mes applications :**
  Tu es probablement sur une session **Wayland** (qui interdit aux applications de se placer sur la couche bureau). Déconnecte-toi et sélectionne **Ubuntu on Xorg** / **GNOME on Xorg** / **Cinnamon (X11)** sur l'écran de connexion.
- **L'icône dans la barre système (systray) n'apparaît pas :**
  Elle est optionnelle (le clic droit directement sur le fond d'écran ouvre le même menu). Sur Ubuntu/Debian, installe `sudo apt install gir1.2-ayatanaappindicator3-0.1`.
- **Mon VPS affiche `hors ligne` :**
  Vérifie depuis ton PC : `curl -H "Authorization: Bearer TON_TOKEN" "http://IP_DU_SERVEUR:9107/stats"`. Si tu passes par l'IP publique du VPS, vérifie que le port `9107/tcp` est ouvert dans le pare-feu du VPS (UFW / Security Group hébergeur). Si tu as mis à jour `vps_stats_agent.py`, relance `sudo systemctl restart vps-stats-agent.service` sur le serveur.
- **Vérifier que tout fonctionne après une modification du code :**
  ```bash
  python3 pixel-room-wallpaper/test_smoke.py
  ```

---

## Crédits & Licence

- Distribué sous licence **MIT** ([`LICENSE`](LICENSE)).
- Le moteur de paysages météo extérieurs en pixel-art tramé (`meteo-pixel-widget/web/engine/`) est basé sur [**meteo-pixel-widget**](https://github.com/AxelCorral/meteo-pixel-widget) d'Axel Corral.
