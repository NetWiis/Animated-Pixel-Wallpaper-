# Pixel Room — Animated Wallpaper Folder

This folder contains the all-in-one wallpaper app (`pixel_room_wallpaper.py`) and the pixel-art scene generator (`render_room_wallpaper.mjs`).
For full documentation (global install, uninstall, and customization guide), see the [**main README at the repo root**](../README.md).

## Quick commands (from this folder)

- **Launch / reload immediately** (cleanly replaces the running instance):
  ```bash
  ./lancer.sh &
  ```
- **Install menu launcher + autostart**:
  ```bash
  ./install-desktop.sh --autostart
  ```
- **Uninstall** (from the repo root):
  ```bash
  ../uninstall.sh
  ```
- **Run smoke tests**:
  ```bash
  python3 test_smoke.py
  ```

## Key files

- `pixel_room_wallpaper.py`: GTK 3 / Cairo desktop window, live overlays (weather, 5-day card, PC & multi-disk VPS gauges), `Wnck` fullscreen auto-pause, and lock screen sync.
- `render_room_wallpaper.mjs`: `480×270` Bayer-dithered room renderer (day/dusk/night palette, plants, sleeping cat, Evangelion figurines, fairy lights, raindrops on glass).
- `vps-agent/vps_stats_agent.py`: zero-dependency HTTP/JSON agent for remote servers ([see its docs](vps-agent/README.md)).
