# Pixel Room — Animated Pixel-Art Wallpaper for Linux (Weather + PC & VPS Stats)

[**Watch the 20 s live demo video (10 cities, weather, PC & VPS stats)**](assets/pixel-room-showcase.mp4)

| Kyoto · Dusk (Clear) | Seoul · Night (Clear) |
| --- | --- |
| ![Kyoto dusk preview](assets/preview-dusk.png) | ![Seoul night preview](assets/preview-night.png) |

| Osaka · Day (Sunny) | Paris · Golden Hour (Partly Cloudy) |
| --- | --- |
| ![Osaka day preview](assets/preview-osaka-day.png) | ![Paris sunset preview](assets/preview-paris-sunset.png) |

| Mont-Saint-Michel · Rain | Mountains · Snow |
| --- | --- |
| ![Mont-Saint-Michel rain preview](assets/preview-msm-rain.png) | ![Mountains snow preview](assets/preview-mountain-snow.png) |

A **100% native, ultra-lightweight** animated pixel-art desktop wallpaper (`Python 3` + `GTK 3` + `Cairo` + `GJS/CJS`).
Uses **~1% CPU** when the desktop is visible and automatically drops to **0.0% CPU** as soon as a window is maximized or fullscreen.

## Contents

1. [Features](#features)
2. [Compatibility](#compatibility)
3. [Install, update, and uninstall](#install-update-and-uninstall)
4. [Daily usage](#daily-usage)
5. [Customize and edit the wallpaper](#customize-and-edit-the-wallpaper)
6. [Optional: monitor a remote VPS / server](#optional-monitor-a-remote-vps--server)
7. [Standalone floating widgets](#standalone-floating-widgets)
8. [Troubleshooting (FAQ)](#troubleshooting-faq)

---

## Features

A `480×270` pixel-art scene scaled cleanly `×4` (pixel-perfect `1920×1080`, adapts to any resolution):
- **Live weather bay window**:
  - **34 landscapes and cities** (Tokyo, Osaka, Kyoto, Seoul, Mont-Saint-Michel, Paris, New York, London, Rome, seaside, mountains, countryside, train station, airport…) synced to your location or chosen city via Open-Meteo (no API key needed).
  - Real lighting cycle (dawn, day, dusk, night), raindrops sliding on the glass when raining, sunlit dust motes on clear days, and a collapsible **5-day forecast** card.
- **Cozy desk & real-time system monitor**:
  - **External monitor**: clickable **CPU**, **RAM / ZRAM**, **SSD** gauges + live bar chart, and a `[PC | VPS]` toggle to monitor a remote server (supports multiple mounted disks such as `/` + `/mnt/data`).
  - **Open laptop**: live network throughput (`↓` / `↑`), hardware temperatures, battery/AC status, and uptime.
  - **Living decor**: sleeping ginger cat breathing gently (`z Z`), steaming coffee mug, retro digital clock (`HH:MM`), shelf of Evangelion figurines (`Eva-02`, `Eva-01`, `Eva-00`), flickering candle, and fairy lights at night.
- **Power saving & lock screen**:
  - Automatic pause at **0% CPU** via `Wnck` whenever a window covers the desktop.
  - Automatic sync of the current scene to your system lock screen (Cinnamon & GNOME).

---

## Compatibility

- **Distributions**: Linux Mint, Ubuntu, Debian, Pop!_OS, Fedora, Arch / Manjaro.
- **Display server**: **X11 / Xorg** (Cinnamon, GNOME on Xorg, XFCE, MATE). *On the login screen, pick an Xorg/X11 session instead of Wayland so desktop layering and `Wnck` fullscreen detection work properly.*
- **Zero `pip` or `npm` dependencies**: uses standard system packages only.

---

## Install, update, and uninstall

### Install (one block)

`install.sh` detects your package manager (`apt`, `dnf`, or `pacman`), automatically installs any missing system packages (`python3`, `GTK 3`, `Cairo`, `Pango`, `Wnck`, `gjs`/`cjs`), enables autostart, and launches **Pixel Room**:

```bash
git clone https://github.com/NetWiis/Animated-Pixel-Wallpaper-.git
cd Animated-Pixel-Wallpaper-
chmod +x install.sh uninstall.sh
./install.sh
```

Useful install flags:
- `./install.sh --no-autostart`: add to the app menu **without** launching at login.
- `./install.sh --deps`: force checking/reinstalling system packages.

### Update

```bash
cd Animated-Pixel-Wallpaper-
git pull
./install.sh
```

### Uninstall cleanly

Stops the wallpaper, removes autostart and menu launchers, and resets your system wallpaper if Pixel Room set it:

```bash
./uninstall.sh
```

To **also** delete saved settings (`~/.config/pixel-room-wallpaper`):

```bash
./uninstall.sh --purge
```

*(You can then delete the `Animated-Pixel-Wallpaper-` folder.)*

---

## Daily usage

- **Browse weather hour by hour**: click any of the 24 bars under the desk on the left, click `<` / `>`, or scroll the **mouse wheel** over the window. Click the center clock to jump back to live weather.
- **Bottom-right buttons**:
  - `5 days`: toggle the 5-day forecast card (clicking the card also closes it).
  - `My location`: switch back to automatic geolocation.
  - `Refresh`: force an immediate weather + PC/VPS stats refresh.
  - `Settings`: open the graphical settings dialog.
- **External monitor**: click `CPU`, `RAM`, or `SSD` to switch the bottom chart, or `[PC | VPS]` when a VPS is configured.
- **Right-click anywhere on the wallpaper** (or the tray icon): quick menu with *Settings* and *Quit*.

---

## Customize and edit the wallpaper

After editing any `.py` or `.mjs` file, simply reload:

```bash
./pixel-room-wallpaper/lancer.sh &
```
*(The previous instance is stopped cleanly and replaced immediately.)*

### 1. Configuration file (`~/.config/pixel-room-wallpaper/config.json`)

Editable from **Settings** or directly in `~/.config/pixel-room-wallpaper/config.json`:

| Key | Possible values | Effect |
| --- | --- | --- |
| `location` | `""` (auto) or `"Kyoto"`, `"Moscow"`… | Weather city (`""` uses automatic location) |
| `decorOverride` | `"auto"`, `"kyoto"`, `"osaka"`, `"seoul"`, `"montsaintmichel"`, `"paris"`, `"mer"`, `"montagne"`… | Force the window scenery (34 options) |
| `temperatureUnit` | `"celsius"` or `"fahrenheit"` | Temperature unit (`°C` / `°F`) |
| `option` | `"English"`, `"Français"`, `"Español"`, `"Deutsch"`, `"Italiano"`, `"Português"`, `"Automatique"` | Interface & weather language (defaults to English) |
| `animated` | `true` / `false` | `false` freezes the scene at permanent 0% CPU |
| `autoPauseOnMaximized` | `true` / `false` | Auto-pause when a window is maximized |
| `syncLockWallpaper` | `true` / `false` | Update the lock screen wallpaper with time/weather |
| `monitor1Source` | `"pc"` or `"vps"` | Source shown on the external monitor |
| `vpsName` / `vpsUrl` / `vpsToken` | Text | VPS label, `http://IP:9107/stats` URL, and Bearer token |

### 2. Change animation speed (FPS)

In [`pixel-room-wallpaper/pixel_room_wallpaper.py`](pixel-room-wallpaper/pixel_room_wallpaper.py), look for `GLib.timeout_add(165, self._on_anim_tick)`:
- `165` ms = **6 FPS** (default: smooth and very light).
- `125` ms = **8 FPS** (faster) or `250` ms = **4 FPS** (slower).
- Frame count per loop is set in `_ensure_scene_frames` (`n_frames = 12`).

### 3. Edit or replace the shelf figurines

In [`pixel-room-wallpaper/render_room_wallpaper.mjs`](pixel-room-wallpaper/render_room_wallpaper.mjs) (near the bottom of `renderFullRoomFrame`), the 3 figurines (`eva02`, `eva01`, `eva00`) are drawn from simple **ASCII grids** (`.` = transparent, each letter maps to a `#RRGGBB` color in `eva01Pal`, etc.):
- Edit the character rows to draw your own pixel-art characters or objects.
- To remove the mini-shelf and figurines, delete or comment out the `// Mini-étagère de collection` block and the 3 `drawSprite(...)` calls.

### 4. Change the room wall & lighting colors

In [`pixel-room-wallpaper/render_room_wallpaper.mjs`](pixel-room-wallpaper/render_room_wallpaper.mjs), `buildRoomPalette(hour, sky)` defines the 5 base hex tones:
- `dayInks`: daytime palette (shadows → warm beige wall → highlights)
- `duskInks`: golden/amber sunrise and sunset palette
- `nightInks`: cozy night-blue palette
- Followed by 6 accent color groups (terracotta, ginger/gold cat, warm LED, oak wood, green plants, cyan tech reflections).

### 5. Add a new city to the window (3 steps)

1. Add its ID (e.g. `"lisbon"`) to `PLACES` in [`meteo-pixel-widget/web/engine/formats.mjs`](meteo-pixel-widget/web/engine/formats.mjs).
2. Add `export function lisbon(e) { ... }` to [`meteo-pixel-widget/web/engine/cities.mjs`](meteo-pixel-widget/web/engine/cities.mjs), modeled on `kyoto` or `paris`.
3. Add `("lisbon", "Lisbon")` to `DECOR_CHOICES` (and its GPS coordinates to `CITIES` for auto-detection) in [`meteo-pixel-widget/meteo_pixel_widget.py`](meteo-pixel-widget/meteo_pixel_widget.py).

---

## Optional: monitor a remote VPS / server

A single-file Python agent (**zero external dependencies**) is included at:
[`pixel-room-wallpaper/vps-agent/vps_stats_agent.py`](pixel-room-wallpaper/vps-agent/vps_stats_agent.py)

It works over **any network setup** (**Tailscale is not required**):
- **Public VPS IP** (`http://203.0.113.10:9107/stats` or behind a `https://...` Nginx/Caddy reverse proxy) — just allow port `9107/tcp` in your firewall and keep `--token` enabled.
- **Home LAN / Homelab / Raspberry Pi / NAS** (`http://192.168.1.50:9107/stats`).
- **Private VPN** (WireGuard, Tailscale, ZeroTier, OpenVPN) binding only to the VPN IP.
- **SSH tunnel** with zero open ports (`--bind 127.0.0.1` on the server, then `ssh -N -L 9107:127.0.0.1:9107 user@SERVER_IP` locally → URL `http://127.0.0.1:9107/stats`).

### Quick setup on the remote server

1. Copy [`pixel-room-wallpaper/vps-agent/vps_stats_agent.py`](pixel-room-wallpaper/vps-agent/vps_stats_agent.py) to your server:
   ```bash
   scp pixel-room-wallpaper/vps-agent/vps_stats_agent.py USER@SERVER_IP:/tmp/vps_stats_agent.py
   ```
2. Over SSH on the server, install the systemd service (listens on `0.0.0.0:9107` protected by a random Bearer token; change `BIND_IP="0.0.0.0"` to a VPN IP or `127.0.0.1` to restrict it):
   ```bash
   sudo mkdir -p /opt/vps-stats-agent
   sudo mv /tmp/vps_stats_agent.py /opt/vps-stats-agent/vps_stats_agent.py

   BIND_IP="0.0.0.0"
   TOKEN=$(openssl rand -hex 16)
   PUBLIC_IP=$(hostname -I | awk '{print $1}')
   echo "URL for Pixel Room   : http://${PUBLIC_IP}:9107/stats"
   echo "Token for Pixel Room : ${TOKEN}"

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
   *(If connecting over a public IP with UFW active: `sudo ufw allow 9107/tcp` — or restrict to your home IP with `sudo ufw allow from YOUR_HOME_IP to any port 9107 proto tcp`.)*
3. In **Pixel Room**, open **Settings** and paste the **URL** and **Token**.

- **Multiple disks**: `/mnt/data` is auto-detected when mounted separately; for other mount points, pass `--disk /,/mnt/data,/mnt/backup`.
- Full guide (HTTPS reverse proxy, multi-disk, uninstalling the agent): [`pixel-room-wallpaper/vps-agent/README.md`](pixel-room-wallpaper/vps-agent/README.md).

---

## Standalone floating widgets

If you prefer keeping your own wallpaper and using draggable pixel-art widgets instead:

1. Disable the full wallpaper autostart: `./uninstall.sh`
2. Launch or install either widget:
   - **Weather widget only**: `./meteo-pixel-widget/install-desktop.sh --autostart` then `./meteo-pixel-widget/lancer.sh &` ([docs](meteo-pixel-widget/README.md))
   - **PC stats widget only**: `./pc-stats-pixel-widget/install-desktop.sh --autostart` then `./pc-stats-pixel-widget/lancer.sh &` ([docs](pc-stats-pixel-widget/README.md))

---

## Troubleshooting (FAQ)

- **The wallpaper opens like a normal window or covers my apps:**
  You are likely running a **Wayland** session (which blocks desktop-layer positioning). Log out and choose **Ubuntu on Xorg** / **GNOME on Xorg** / **Cinnamon (X11)** at the login screen.
- **No tray icon appears:**
  It is optional (right-clicking anywhere on the wallpaper opens the same menu). On Ubuntu/Debian, install `sudo apt install gir1.2-ayatanaappindicator3-0.1`.
- **My VPS shows `offline`:**
  Test from your PC: `curl -H "Authorization: Bearer YOUR_TOKEN" "http://SERVER_IP:9107/stats"`. When using a public IP, make sure port `9107/tcp` is allowed in the server firewall / cloud security group. After updating `vps_stats_agent.py`, run `sudo systemctl restart vps-stats-agent.service`.
- **Run smoke tests after editing the code:**
  ```bash
  python3 pixel-room-wallpaper/test_smoke.py
  ```

---

## Credits & License

- Licensed under the **MIT License** ([`LICENSE`](LICENSE)).
- The dithered pixel-art outdoor weather engine (`meteo-pixel-widget/web/engine/`) is based on [**meteo-pixel-widget**](https://github.com/AxelCorral/meteo-pixel-widget) by Axel Corral.
