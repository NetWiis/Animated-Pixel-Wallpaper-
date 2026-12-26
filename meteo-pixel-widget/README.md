# Pixel Weather — Standalone Linux Desktop Widget

Ultra-lightweight native adaptation (`GTK 3` + `Cairo` + `GJS/CJS`, no embedded browser) of **meteo-pixel-widget** ([`AxelCorral/meteo-pixel-widget`](https://github.com/AxelCorral/meteo-pixel-widget)), featuring 34 animated pixel-art landscapes/cities and automatic location detection.

> *Note: If you use the full [`pixel-room-wallpaper`](../README.md), weather is already built into the bay window.*

## Run, install, or uninstall

- **Run**:
  ```bash
  ./lancer.sh
  ```
- **Add to the app menu**:
  ```bash
  ./install-desktop.sh
  ```
- **Enable autostart on login**:
  ```bash
  ./install-desktop.sh --autostart
  ```
- **Uninstall**:
  ```bash
  rm -f ~/.local/share/applications/meteo-pixel-widget.desktop ~/.config/autostart/meteo-pixel-widget.desktop
  # Optional: remove saved settings
  rm -rf ~/.config/meteo-pixel-widget
  ```

## Usage

- **Move the widget**: click and drag anywhere on the scene (position saved in `~/.config/meteo-pixel-widget/config.json`).
- **Browse hours**: use `‹` / `›`, arrow keys `←` / `→`, or click any of the 24 temperature bars.
- **Hover actions** (top right): auto location, refresh, settings (city, size *Small / Medium / Large / 5 days*, **34 scenes**, language, `°C`/`°F`, animation ON/OFF, window layer *Desktop / Normal / Above*), and close.
