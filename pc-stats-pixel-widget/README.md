# Pixel Stats — Standalone PC Performance Widget

Visual twin of **Pixel Weather** for monitoring your Linux PC live (`GTK 3` + `Cairo` + direct `/proc` and `/sys` reads, < 0.3% CPU).

> *Note: If you use the full [`pixel-room-wallpaper`](../README.md), all these stats are already shown on the two desk monitors.*

## What it displays

- **Animated pixel-art PC desk scene** synced to time of day (live CPU chart on the monitor, blinking router, steaming mug, and fans that speed up with CPU load).
- **5 clickable views**: **CPU** (`%`, `GHz`, `°C`), **RAM & ZRAM**, **SSD/NVMe Disk** (usage, speed, `°C`), **Network** (`↓` / `↑`), and **Temperatures & Battery/Uptime**.

## Run, install, or uninstall

- **Run**:
  ```bash
  ./lancer.sh
  ```
- **Add to app menu + autostart**:
  ```bash
  ./install-desktop.sh --autostart
  ```
- **Uninstall**:
  ```bash
  rm -f ~/.local/share/applications/pc-stats-pixel-widget.desktop ~/.config/autostart/pc-stats-pixel-widget.desktop
  # Optional: remove saved settings
  rm -rf ~/.config/pc-stats-pixel-widget
  ```
