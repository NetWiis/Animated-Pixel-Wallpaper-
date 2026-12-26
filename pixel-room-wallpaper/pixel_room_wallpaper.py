#!/usr/bin/env python3
"""
Pixel Room — Fond d'écran animé tout-en-un en pixel-art (100% Natif GTK 3 + Cairo + Wnck)
Intègre dans une seule scène 1920x1080 (rendue en grille pixel-art 480x270 x4) :
- La vraie météo et le vrai paysage de ta localisation à travers la grande baie vitrée (moteur scene.mjs)
- Les vraies statistiques du PC en direct sur les deux écrans du bureau (CPU, RAM/ZRAM, SSD NVMe, Réseau Wi-Fi, Températures, Batterie)
- Pause automatique à 0,0 % CPU via Wnck dès qu'une fenêtre (navigateur, terminal…) est maximisée devant le bureau !
"""

from collections import deque
from datetime import datetime
import json
import math
import os
from pathlib import Path
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

if not os.environ.get("DISPLAY"):
    x11_dir = Path("/tmp/.X11-unix")
    if x11_dir.exists():
        sockets = sorted(p.name[1:] for p in x11_dir.glob("X*") if p.name[1:].isdigit())
        if sockets:
            os.environ["DISPLAY"] = f":{sockets[0]}"
    os.environ.setdefault("DISPLAY", ":0")

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo

try:
    gi.require_version("Wnck", "3.0")
    from gi.repository import Wnck
except Exception:
    Wnck = None

try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
except Exception:
    AppIndicator = None

APP_DIR = Path(__file__).resolve().parent
RENDER_SCRIPT = APP_DIR / "render_room_wallpaper.mjs"
ICON_PATH = APP_DIR / "icon.svg"
CONFIG_DIR = Path.home() / ".config" / "pixel-room-wallpaper"
CONFIG_FILE = CONFIG_DIR / "config.json"
PID_FILE = CONFIG_DIR / "wallpaper.pid"
LOCK_WALLPAPER_FILE = CONFIG_DIR / "lock_wallpaper.png"

# Importe les constantes météo & le collecteur système des deux widgets frères
METEO_DIR = APP_DIR.parent / "meteo-pixel-widget"
STATS_DIR = APP_DIR.parent / "pc-stats-pixel-widget"
sys.path.insert(0, str(METEO_DIR))
sys.path.insert(0, str(STATS_DIR))

import meteo_pixel_widget as mpw  # noqa: E402
import pc_stats_widget as psw     # noqa: E402

CREAM_RGB = (0xFF / 255.0, 0xF3 / 255.0, 0xD6 / 255.0)
GREEN_RGB = (0xA5 / 255.0, 0xC7 / 255.0, 0x64 / 255.0)
GOLD_RGB = (0xFF / 255.0, 0xD0 / 255.0, 0x5A / 255.0)
RED_RGB = (0xE8 / 255.0, 0x5D / 255.0, 0x4A / 255.0)

UI_TEXT = {
    "fr": {
        "gb": "Go", "tb": "To", "mb": "Mo",
        "today_short": "Auj.",
        "online": "en ligne", "offline": "hors ligne",
        "offline_last": "hors ligne (dernières valeurs)",
        "ext_monitor": "Écran externe", "laptop": "PC portable",
        "disks": "disques", "uptime": "Actif", "uptime_since": "Actif depuis",
        "zram_on": "ZRAM actif", "swap": "Swap",
        "ram_mem": "Mémoire RAM", "cpu_load": "Charge CPU",
        "disk_io": "Activité disque NVMe (Mo/s)", "net": "Réseau",
        "volumes": "Volumes",
        "ac": "Secteur", "bat": "Batterie",
        "now_suffix": "(actuel)",
        "btn_5d": "5 jours", "btn_locate": "Ma position",
        "btn_refresh": "Actualiser", "btn_settings": "Réglages",
        "menu_locate": "Ma position automatique",
        "menu_refresh": "Actualiser météo & stats",
        "menu_settings": "Réglages Pixel Room…",
        "menu_quit": "Quitter le fond animé",
        "dlg_title": "Réglages — Fond animé Pixel Room",
        "dlg_cancel": "Annuler", "dlg_apply": "Appliquer",
        "dlg_city": "Ville météo (vide = auto) :",
        "dlg_city_ph": "Ma position automatique",
        "dlg_decor": "Paysage par la fenêtre :",
        "dlg_lang": "Langue :",
        "dlg_lang_auto": "Automatique",
        "dlg_anim": "Animation pixel-art :",
        "dlg_anim_on": "Animée (6 FPS doux)",
        "dlg_anim_off": "Image fixe (0 % CPU)",
        "dlg_pause": "Pause auto si fenêtre plein écran :",
        "dlg_pause_on": "Activée (0 % CPU en travaillant)",
        "dlg_pause_off": "Désactivée",
        "dlg_vps_name": "Nom du VPS :",
        "dlg_vps_url": "URL API VPS :",
        "dlg_vps_url_ph": "http://IP_OU_DOMAINE:9107/stats",
        "dlg_vps_tok": "Token VPS (optionnel) :",
    },
    "en": {
        "gb": "GB", "tb": "TB", "mb": "MB",
        "today_short": "Today",
        "online": "online", "offline": "offline",
        "offline_last": "offline (last values)",
        "ext_monitor": "External monitor", "laptop": "Laptop",
        "disks": "disks", "uptime": "Up", "uptime_since": "Uptime",
        "zram_on": "ZRAM on", "swap": "Swap",
        "ram_mem": "RAM memory", "cpu_load": "CPU load",
        "disk_io": "NVMe disk activity (MB/s)", "net": "Network",
        "volumes": "Volumes",
        "ac": "AC", "bat": "Battery",
        "now_suffix": "(now)",
        "btn_5d": "5 days", "btn_locate": "My location",
        "btn_refresh": "Refresh", "btn_settings": "Settings",
        "menu_locate": "My automatic location",
        "menu_refresh": "Refresh weather & stats",
        "menu_settings": "Pixel Room settings…",
        "menu_quit": "Quit wallpaper",
        "dlg_title": "Settings — Pixel Room Wallpaper",
        "dlg_cancel": "Cancel", "dlg_apply": "Apply",
        "dlg_city": "Weather city (empty = auto):",
        "dlg_city_ph": "My automatic location",
        "dlg_decor": "Window scenery:",
        "dlg_lang": "Language:",
        "dlg_lang_auto": "Automatic",
        "dlg_anim": "Pixel-art animation:",
        "dlg_anim_on": "Animated (smooth 6 FPS)",
        "dlg_anim_off": "Static image (0% CPU)",
        "dlg_pause": "Auto-pause on fullscreen window:",
        "dlg_pause_on": "Enabled (0% CPU while working)",
        "dlg_pause_off": "Disabled",
        "dlg_vps_name": "VPS name:",
        "dlg_vps_url": "VPS API URL:",
        "dlg_vps_url_ph": "http://IP_OR_DOMAIN:9107/stats",
        "dlg_vps_tok": "VPS token (optional):",
    },
}

DECOR_LABELS_EN = {
    "auto": "Auto (my location)",
    "seignosse": "Seignosse beach",
    "mer": "Seaside",
    "campagne": "Countryside",
    "montagne": "Mountains",
    "ville": "Big city",
    "gare": "Train station",
    "aeroport": "Airport",
    "stade": "Stadium",
    "desert": "Desert",
    "londres": "London",
    "seoul": "Seoul",
    "barcelone": "Barcelona",
    "venise": "Venice",
    "athenes": "Athens",
    "moscou": "Moscow",
    "dubai": "Dubai",
    "lecaire": "Cairo",
    "pekin": "Beijing",
    "singapour": "Singapore",
}


def load_config() -> dict:
    default = {
        "settings": {
            "location": "",
            "option": "English",
            "decorOverride": "auto",
            "temperatureUnit": "celsius",
            "animated": True,
            "autoPauseOnMaximized": True,
            "syncLockWallpaper": True,
            "monitor1Graph": "cpu",  # cpu | ram | disk
            "monitor1Source": "pc",  # pc | vps
            "vpsUrl": "",
            "vpsToken": "",
            "vpsName": "VPS",
        }
    }
    try:
        if CONFIG_FILE.exists():
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                default["settings"].update(data.get("settings") or {})
    except Exception:
        pass
    return default


def save_config(cfg: dict) -> None:
    mpw.atomic_save_json(CONFIG_FILE, cfg)


def normalize_vps_url(raw_url: str) -> str:
    """Normalise l'URL VPS (ajoute http:// si absent) et refuse tout schéma non HTTP(S)."""
    u = (raw_url or "").strip()
    if not u:
        return ""
    if "://" not in u:
        u = f"http://{u}"
    parsed = urllib.parse.urlparse(u)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"URL VPS invalide ({parsed.scheme or 'sans hôte'})")
    return u


class PixelRoomWallpaperApp:
    # Grille native 480x270 (x4 exact sur 1920x1080)
    BASE_W = 480.0
    BASE_H = 270.0

    def __init__(self, config: dict):
        self.config = config
        self.collector = psw.SystemStatsCollector("/")

        self.weather_data = None
        self.weather_missing = False
        self.weather_loading = True
        self.pick_hour = None  # {"date": ..., "hour": ...}
        self.show_forecast = False
        self._fetch_lock = threading.Lock()
        self._fetching = False

        # État suivi VPS distant (mini API HTTP/JSON)
        self.vps_data = None
        self.vps_online = False
        self.vps_latency_ms = None
        self.vps_error = ""
        self._vps_fetching = False
        self._vps_timer_id = None
        self.vps_history = {
            "cpu": deque([0.0] * 24, maxlen=24),
            "ram": deque([0.0] * 24, maxlen=24),
            "disk": deque([0.0] * 24, maxlen=24),
        }

        self.frames: list[cairo.ImageSurface] = []
        self.frames_backing = None
        self.frame_idx = 0
        self.ground_int = 0x0B3350
        self.current_scene_key = ""
        self.rendering_scene_key = ""
        self._last_lock_sync_key = ""

        self.weather_num_key = ""
        self.weather_num_surf = None
        self.weather_num_buf = None
        self.weather_num_cols = 1

        self.pc_num_key = ""
        self.pc_num_surf = None
        self.pc_num_buf = None
        self.pc_num_cols = 1

        self.mouse_x = -1.0
        self.mouse_y = -1.0
        self.hovered = False
        self.hit_regions: list[tuple[str, object, float, float, float, float]] = []

        self.is_occluded = False
        self.anim_timer_id = None
        self.stats_timer_id = None
        self._tracked_wnck_windows: set[int] = set()

        display = Gdk.Display.get_default()
        mon = display.get_primary_monitor() or display.get_monitor(0)
        geom = mon.get_geometry()
        self.screen_x = geom.x
        self.screen_y = geom.y
        self.screen_w = geom.width
        self.screen_h = geom.height

        self.win = Gtk.Window(title="Pixel Room Wallpaper")
        self.win.set_decorated(False)
        self.win.set_resizable(False)
        self.win.set_app_paintable(True)
        self.win.set_skip_taskbar_hint(True)
        self.win.set_skip_pager_hint(True)
        self.win.set_accept_focus(False)
        self.win.set_type_hint(Gdk.WindowTypeHint.DOCK)
        if ICON_PATH.exists():
            try:
                self.win.set_icon_from_file(str(ICON_PATH))
            except Exception:
                pass

        self.win.set_size_request(self.screen_w, self.screen_h)
        self.win.resize(self.screen_w, self.screen_h)
        self.win.move(self.screen_x, self.screen_y)

        self.darea = Gtk.DrawingArea()
        self.darea.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.ENTER_NOTIFY_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
            | Gdk.EventMask.SCROLL_MASK
        )
        self.darea.connect("draw", self._on_draw)
        self.darea.connect("button-press-event", self._on_button_press)
        self.darea.connect("motion-notify-event", self._on_motion)
        self.darea.connect("enter-notify-event", self._on_enter)
        self.darea.connect("leave-notify-event", self._on_leave)
        self.darea.connect("scroll-event", self._on_scroll)

        self.win.add(self.darea)
        self.win.connect("destroy", lambda *_: Gtk.main_quit())

        self._setup_tray()
        self.win.show_all()
        self._enforce_desktop_layer()

        self._setup_wnck_occlusion_watcher()
        self._ensure_scene_frames()
        self.refresh_weather_async()
        self._sync_timers()

        GLib.timeout_add_seconds(5, self._boot_retry_tick)
        GLib.timeout_add_seconds(60, self._minute_tick)
        GLib.timeout_add_seconds(1800, lambda: (self.refresh_weather_async(), True)[1])

    def _enforce_desktop_layer(self):
        self.win.set_keep_above(False)
        self.win.set_keep_below(True)
        self.win.set_accept_focus(False)
        self.win.stick()
        gdk_win = self.win.get_window()
        if gdk_win:
            gdk_win.set_type_hint(Gdk.WindowTypeHint.DOCK)
            gdk_win.lower()

    # --- Détection automatique de fenêtre maximisée (0 % CPU quand le bureau est masqué) ---
    def _setup_wnck_occlusion_watcher(self):
        if Wnck is None:
            return
        try:
            self.wnck_screen = Wnck.Screen.get_default()
            self.wnck_screen.force_update()
            self.wnck_screen.connect("active-window-changed", lambda *_: self._recompute_occlusion())
            self.wnck_screen.connect("active-workspace-changed", lambda *_: self._recompute_occlusion())
            self.wnck_screen.connect("showing-desktop-changed", lambda *_: self._recompute_occlusion())
            self.wnck_screen.connect("window-opened", self._on_wnck_window_opened)
            self.wnck_screen.connect("window-closed", self._on_wnck_window_closed)
            for w in self.wnck_screen.get_windows():
                self._track_wnck_window(w)
            self._recompute_occlusion()
        except Exception as exc:
            print(f"[wnck] Surveillance désactivée: {exc}", file=sys.stderr)

    def _track_wnck_window(self, w):
        xid = w.get_xid()
        if xid not in self._tracked_wnck_windows:
            self._tracked_wnck_windows.add(xid)
            w.connect("state-changed", lambda *_: self._recompute_occlusion())
            w.connect("workspace-changed", lambda *_: self._recompute_occlusion())

    def _on_wnck_window_opened(self, _screen, w):
        self._track_wnck_window(w)
        self._recompute_occlusion()

    def _on_wnck_window_closed(self, _screen, w):
        self._tracked_wnck_windows.discard(w.get_xid())
        self._recompute_occlusion()

    def _recompute_occlusion(self):
        if not self.config["settings"].get("autoPauseOnMaximized", True) or Wnck is None:
            new_occ = False
        else:
            scr = getattr(self, "wnck_screen", None)
            if scr is None or scr.get_showing_desktop():
                new_occ = False
            else:
                ws = scr.get_active_workspace()
                new_occ = False
                for w in scr.get_windows():
                    wtype = w.get_window_type()
                    if wtype != Wnck.WindowType.NORMAL:
                        continue
                    if w.is_minimized():
                        continue
                    if ws is not None and not w.is_on_workspace(ws):
                        continue
                    if (w.is_maximized_horizontally() and w.is_maximized_vertically()) or w.is_fullscreen():
                        new_occ = True
                        break

        if new_occ != self.is_occluded:
            self.is_occluded = new_occ
            self._sync_timers()
            if not self.is_occluded:
                self.collector.sample()
                self.darea.queue_draw()

    def _sync_timers(self):
        if self.stats_timer_id is not None:
            GLib.source_remove(self.stats_timer_id)
        # Si le bureau est caché derrière Firefox/Terminal, échantillonne doucement toutes les 5 s SANS redessiner (0% CPU)
        stats_ms = 5000 if self.is_occluded else 2000
        self.stats_timer_id = GLib.timeout_add(stats_ms, self._on_stats_tick)

        want_anim = (
            bool(self.config["settings"].get("animated", True))
            and self.win.get_visible()
            and not self.is_occluded
        )
        if want_anim and self.anim_timer_id is None:
            # 6 FPS (165 ms) : animation pixel-art douce et très économe
            self.anim_timer_id = GLib.timeout_add(165, self._on_anim_tick)
        elif not want_anim and self.anim_timer_id is not None:
            GLib.source_remove(self.anim_timer_id)
            self.anim_timer_id = None

        if self._vps_timer_id is not None:
            GLib.source_remove(self._vps_timer_id)
            self._vps_timer_id = None
        if (self.config["settings"].get("vpsUrl") or "").strip():
            # 8 s quand visible, 30 s quand masqué derrière une fenêtre
            vps_ms = 30000 if self.is_occluded else 8000
            self._vps_timer_id = GLib.timeout_add(vps_ms, self._on_vps_tick)
            if self.vps_data is None and not self.vps_error:
                self.poll_vps_async()

    def _on_vps_tick(self) -> bool:
        if not (self.config["settings"].get("vpsUrl") or "").strip():
            self._vps_timer_id = None
            return False
        self.poll_vps_async()
        return True

    def poll_vps_async(self):
        url = (self.config["settings"].get("vpsUrl") or "").strip()
        if not url or self._vps_fetching:
            return
        self._vps_fetching = True
        token = (self.config["settings"].get("vpsToken") or "").strip()
        threading.Thread(target=self._poll_vps_worker, args=(url, token), daemon=True).start()

    def _poll_vps_worker(self, url: str, token: str):
        t0 = time.monotonic()
        try:
            safe_url = normalize_vps_url(url)
            headers = {"User-Agent": "PixelRoomWallpaper/1.2", "Accept": "application/json"}
            if token:
                headers["Authorization"] = f"Bearer {token}"
            req = urllib.request.Request(safe_url, headers=headers)
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            lat_ms = int(round((time.monotonic() - t0) * 1000.0))
            GLib.idle_add(self._on_vps_result, True, data, lat_ms, "")
        except Exception as exc:
            GLib.idle_add(self._on_vps_result, False, None, None, str(exc))
        finally:
            self._vps_fetching = False

    def _on_vps_result(self, ok: bool, data, lat_ms, err: str):
        self.vps_online = ok
        self.vps_latency_ms = lat_ms
        self.vps_error = err
        if ok and isinstance(data, dict):
            self.vps_data = data
            self.vps_history["cpu"].append(float(data.get("cpu_pct") or 0.0))
            self.vps_history["ram"].append(float(data.get("ram_pct") or 0.0))
            self.vps_history["disk"].append(float(data.get("disk_pct") or 0.0))
        if not self.is_occluded:
            self.darea.queue_draw()
        return False

    def _on_stats_tick(self) -> bool:
        self.collector.sample()
        if not self.is_occluded and self.win.get_visible():
            self._ensure_scene_frames()
            self.darea.queue_draw()
        return True

    def _on_anim_tick(self) -> bool:
        if self.is_occluded or not self.win.get_visible() or not self.config["settings"].get("animated", True):
            self.anim_timer_id = None
            return False
        if len(self.frames) > 1:
            cpu = self.collector.latest.get("cpu_pct", 0.0)
            step = 2 if cpu >= 60.0 else 1
            self.frame_idx = (self.frame_idx + step) % len(self.frames)
            self.darea.queue_draw()
        return True

    def _boot_retry_tick(self) -> bool:
        if self.weather_data is not None:
            return False
        if not self.weather_missing and not self._fetching:
            self.refresh_weather_async()
        return True

    def _minute_tick(self) -> bool:
        if not self.is_occluded:
            self._ensure_scene_frames()
            self.darea.queue_draw()
        return True

    # --- Météo & Géolocalisation ---
    def lang_of(self) -> str:
        opt = self.config["settings"].get("option", "English")
        if opt in mpw.LANGS:
            return mpw.LANGS[opt]
        sys_lang = (os.environ.get("LANG") or "en")[:2].lower()
        return sys_lang if sys_lang in mpw.SAY else "en"

    def t(self, key: str) -> str:
        return UI_TEXT["fr" if self.lang_of() == "fr" else "en"][key]

    def unit_symbol(self) -> str:
        return "F" if self.config["settings"].get("temperatureUnit") == "fahrenheit" else "C"

    def hour_label(self, h: int) -> str:
        return f"{h} h" if self.lang_of() == "fr" else f"{h}:00"

    def current_weather_view(self):
        d = self.weather_data
        if not d:
            return None
        try:
            now_dt = datetime.now(ZoneInfo(d["zone"]))
        except Exception:
            now_dt = datetime.now()
        now_date = now_dt.strftime("%Y-%m-%d")
        now_hour = now_dt.hour

        day_idx = next((i for i, x in enumerate(d["days"]) if x["date"] == now_date), len(d["days"]) - 1)
        date = d["days"][day_idx]["date"]
        hours = [h for h in d["hours"] if h["date"] == date]
        if not hours:
            return None

        hour = self.pick_hour["hour"] if (self.pick_hour and self.pick_hour.get("date") == date) else now_hour
        at = next((h for h in hours if h["hour"] == hour), hours[-1])

        rise_iso = d["days"][day_idx]["rise"]
        set_iso = d["days"][day_idx]["set"]
        rise = int(rise_iso[11:13]) + int(rise_iso[14:16]) / 60.0
        set_ = int(set_iso[11:13]) + int(set_iso[14:16]) / 60.0

        cond = mpw.cond_of(at["code"], at["wind"])
        phase = mpw.phase_of(at["hour"], rise, set_)
        lang = self.lang_of()
        say = mpw.SAY[lang]
        word = say[mpw.word_of(at["code"], cond, phase)]
        if at["hour"] == int(set_):
            sun = f"{say['set']} {set_iso[11:16]}"
        elif at["hour"] == int(rise):
            sun = f"{say['rise']} {rise_iso[11:16]}"
        else:
            sun = ""

        lh = mpw.look_hour(at["hour"], rise, set_)
        override = self.config["settings"].get("decorOverride", "auto")
        decor = override if (override and override != "auto") else d["autoDecor"]

        return {
            "d": d,
            "decor": decor,
            "say": say,
            "place": d["place"] or say["here"],
            "clock": self.hour_label(at["hour"]),
            "date": date,
            "hours": hours,
            "at": at,
            "now_hour": now_hour,
            "is_now": at["hour"] == now_hour,
            "cond": cond,
            "word": word,
            "sun": sun,
            "look_hour": lh,
            "temp": int(round(at["temp"])),
        }

    def refresh_weather_async(self):
        with self._fetch_lock:
            if self._fetching:
                return
            self._fetching = True
        self.weather_loading = True
        if not self.is_occluded:
            self.darea.queue_draw()
        threading.Thread(target=self._fetch_weather_worker, daemon=True).start()

    def _fetch_weather_worker(self):
        try:
            typed = (self.config["settings"].get("location") or "").strip()
            new_data = mpw.fetch_weather_bundle(
                typed,
                self.lang_of(),
                self.config["settings"].get("temperatureUnit", "celsius"),
                self.weather_data,
            )
            if new_data is None:
                GLib.idle_add(self._on_weather_missing)
                return
            GLib.idle_add(self._on_weather_loaded, new_data)
        except Exception as exc:
            print(f"[météo] {exc}", file=sys.stderr)
            GLib.idle_add(self._on_weather_error)
        finally:
            with self._fetch_lock:
                self._fetching = False

    def _on_weather_missing(self):
        self.weather_data = None
        self.weather_missing = True
        self.weather_loading = False
        self.darea.queue_draw()
        return False

    def _on_weather_error(self):
        self.weather_loading = False
        self.darea.queue_draw()
        return False

    def _on_weather_loaded(self, new_data: dict):
        self.weather_data = new_data
        self.weather_missing = False
        self.weather_loading = False
        self._ensure_scene_frames()
        if not self.is_occluded:
            self.darea.queue_draw()
        return False

    # --- Rendu de la scène 480x270 en arrière-plan via cjs ---
    def _load_mode(self) -> str:
        st = self.collector.latest
        if st.get("cpu_pct", 0.0) >= 85.0 or (st.get("cpu_temp") or 40.0) >= 82.0:
            return "hot"
        return "normal"

    def _ensure_scene_frames(self):
        wv = self.current_weather_view()
        if wv:
            place = wv["decor"]
            sky = wv["cond"]
            lh = wv["look_hour"]
        else:
            place = "campagne"
            sky = "partly"
            lh = datetime.now().hour

        load_mode = self._load_mode()
        n_frames = 12 if self.config["settings"].get("animated", True) else 1
        scene_key = f"{place}|{sky}|{lh}|{load_mode}|{n_frames}"
        if scene_key == self.current_scene_key or scene_key == self.rendering_scene_key:
            return
        self.rendering_scene_key = scene_key
        threading.Thread(
            target=self._render_frames_worker,
            args=(scene_key, place, sky, lh, load_mode, n_frames),
            daemon=True,
        ).start()

    def _render_frames_worker(self, scene_key: str, place: str, sky: str, lh: int, load_mode: str, n_frames: int):
        fd, tmp_path = tempfile.mkstemp(prefix="pixel_room_", suffix=".bin")
        os.close(fd)
        try:
            subprocess.run(
                [mpw.JS_RUNTIME, "-m", str(RENDER_SCRIPT), tmp_path, place, sky, str(lh), load_mode, str(n_frames)],
                cwd=str(APP_DIR),
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15,
            )
            raw = bytearray(Path(tmp_path).read_bytes())
            w, h, count, ground_int = struct.unpack_from("<IIII", raw, 0)
            stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
            frame_bytes = h * stride
            surfaces = []
            mv = memoryview(raw)
            for i in range(count):
                off = 16 + i * frame_bytes
                s = cairo.ImageSurface.create_for_data(mv[off : off + frame_bytes], cairo.FORMAT_ARGB32, w, h, stride)
                surfaces.append(s)
            GLib.idle_add(self._on_frames_ready, scene_key, surfaces, raw, ground_int)
        except Exception as exc:
            print(f"[rendu chambre] {exc}", file=sys.stderr)
            GLib.idle_add(self._clear_rendering_key, scene_key)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    def _clear_rendering_key(self, scene_key: str):
        if self.rendering_scene_key == scene_key:
            self.rendering_scene_key = ""
        return False

    def _on_frames_ready(self, scene_key: str, surfaces: list, backing: bytearray, ground_int: int):
        self.current_scene_key = scene_key
        if self.rendering_scene_key == scene_key:
            self.rendering_scene_key = ""
        self.frames = surfaces
        self.frames_backing = backing
        self.frame_idx = self.frame_idx % max(1, len(surfaces))
        self.ground_int = ground_int
        self.weather_num_key = ""
        self.pc_num_key = ""
        # Met à jour le fond d'écran système / écran verrouillé dès que la scène réelle change (jamais à chaque frame)
        if (
            self.config["settings"].get("syncLockWallpaper", True)
            and self.pick_hour is None
            and scene_key != self._last_lock_sync_key
            and surfaces
        ):
            self._last_lock_sync_key = scene_key
            s0 = surfaces[0]
            w0, h0, st0 = s0.get_width(), s0.get_height(), s0.get_stride()
            frame0_copy = bytes(backing[16 : 16 + h0 * st0])
            threading.Thread(
                target=self._export_lock_wallpaper_worker,
                args=(frame0_copy, w0, h0, st0),
                daemon=True,
            ).start()
        if not self.is_occluded:
            self.darea.queue_draw()
        return False

    def _export_lock_wallpaper_worker(self, frame0_bytes: bytes, w0: int, h0: int, stride0: int):
        """Exporte la scène Pixel Room courante (sans boutons) en 1920x1080 pour l'écran verrouillé Cinnamon."""
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            local_buf = bytearray(frame0_bytes)
            base_surface = cairo.ImageSurface.create_for_data(local_buf, cairo.FORMAT_ARGB32, w0, h0, stride0)
            W, H = self.screen_w, self.screen_h
            dst = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            cr = cairo.Context(dst)
            cr.scale(W / w0, H / h0)
            cr.set_source_surface(base_surface, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_NEAREST)
            cr.paint()

            tmp_png = CONFIG_DIR / "lock_wallpaper.tmp.png"
            dst.write_to_png(str(tmp_png))
            os.replace(tmp_png, LOCK_WALLPAPER_FILE)

            target_uri = f"file://{LOCK_WALLPAPER_FILE}"
            for schema in (
                "org.cinnamon.desktop.background",
                "org.gnome.desktop.background",
                "org.gnome.desktop.screensaver",
            ):
                res = subprocess.run(
                    ["gsettings", "get", schema, "picture-uri"],
                    capture_output=True,
                    text=True,
                )
                if res.returncode != 0:
                    continue
                if res.stdout.strip().strip("'") != target_uri:
                    subprocess.run(
                        ["gsettings", "set", schema, "picture-uri", target_uri],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    subprocess.run(
                        ["gsettings", "set", schema, "picture-uri-dark", target_uri],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    subprocess.run(
                        ["gsettings", "set", schema, "picture-options", "zoom"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
        except Exception as exc:
            print(f"[écran verrouillé] Export impossible: {exc}", file=sys.stderr)

    # --- Helpers de dessin Cairo ---
    def _ground_rgb_floats(self) -> tuple[float, float, float]:
        return (
            ((self.ground_int >> 16) & 0xFF) / 255.0,
            ((self.ground_int >> 8) & 0xFF) / 255.0,
            (self.ground_int & 0xFF) / 255.0,
        )

    def _draw_text(
        self,
        cr: cairo.Context,
        text: str,
        x: float,
        y: float,
        size_px: float,
        weight: int = 400,
        color: tuple = (*CREAM_RGB, 1.0),
        max_width: float = -1,
        align: str = "left",
        mono: bool = False,
        shadow: bool = True,
    ):
        layout = PangoCairo.create_layout(cr)
        desc = Pango.FontDescription()
        desc.set_family("JetBrains Mono, Ubuntu Mono, Monospace" if mono else "Nunito, Ubuntu, Cantarell, Sans")
        desc.set_absolute_size(int(size_px * Pango.SCALE))
        pw = (
            Pango.Weight.BOLD
            if weight >= 680
            else Pango.Weight.SEMIBOLD
            if weight >= 580
            else Pango.Weight.MEDIUM
            if weight >= 480
            else Pango.Weight.NORMAL
        )
        desc.set_weight(pw)
        layout.set_font_description(desc)
        layout.set_text(text, -1)
        if max_width > 0:
            layout.set_width(int(max_width * Pango.SCALE))
            layout.set_ellipsize(Pango.EllipsizeMode.END)
            layout.set_single_paragraph_mode(True)
            if align == "center":
                layout.set_alignment(Pango.Alignment.CENTER)
            elif align == "right":
                layout.set_alignment(Pango.Alignment.RIGHT)
        cr.save()
        if shadow:
            cr.set_source_rgba(0.03, 0.06, 0.12, 0.72)
            cr.move_to(x + 1.5, y + 1.5)
            PangoCairo.show_layout(cr, layout)
        cr.set_source_rgba(*color)
        cr.move_to(x, y)
        PangoCairo.show_layout(cr, layout)
        cr.restore()

    def _is_hit_hovered(self, x: float, y: float, w: float, h: float) -> bool:
        return self.hovered and (x <= self.mouse_x <= x + w) and (y <= self.mouse_y <= y + h)

    def _draw_pill_button(self, cr: cairo.Context, x: float, y: float, w: float, h: float, hovered: bool, alpha_base: float = 0.16):
        psw.rounded_rect_path(cr, x, y, w, h, h / 2.0)
        cr.set_source_rgba(*CREAM_RGB, alpha_base + 0.12 if hovered else alpha_base)
        cr.fill()

    def _draw_chevron(self, cr: cairo.Context, cx: float, cy: float, direction: int):
        cr.save()
        cr.set_source_rgba(*CREAM_RGB, 1.0)
        cr.set_line_width(2.2)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        dx = 2.5 * direction
        cr.move_to(cx - dx, cy - 4.5)
        cr.line_to(cx + dx, cy)
        cr.line_to(cx - dx, cy + 4.5)
        cr.stroke()
        cr.restore()

    def _bar_color(self, pct: float) -> tuple[float, float, float]:
        if pct >= 85.0:
            return RED_RGB
        if pct >= 65.0:
            return GOLD_RGB
        return CREAM_RGB

    def _on_draw(self, _widget, cr: cairo.Context):
        self.hit_regions.clear()
        W = float(self.screen_w)
        H = float(self.screen_h)
        sx = W / self.BASE_W
        sy = H / self.BASE_H
        gr, gg, gb = self._ground_rgb_floats()

        # 1. Toile pixel-art plein écran (480x270 -> 1920x1080 en plus-proche-voisin)
        if self.frames:
            surf = self.frames[self.frame_idx % len(self.frames)]
            cr.save()
            cr.scale(W / surf.get_width(), H / surf.get_height())
            cr.set_source_surface(surf, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_NEAREST)
            cr.paint()
            cr.restore()
        else:
            cr.set_source_rgb(gr, gg, gb)
            cr.paint()

        # 2. Horloge numérique rétro sur l'étagère murale (cellules x=346..384, y=30..42)
        clk_x, clk_y, clk_w, clk_h = 346 * sx, 30 * sy, 38 * sx, 12 * sy
        now_str = datetime.now().strftime("%H:%M")
        self._draw_text(cr, now_str, clk_x, clk_y + 4 * (sy / 4.0), 22.0 * (sy / 4.0), 700, (*GOLD_RGB, 0.96), clk_w, "center", mono=True)

        # 3. MÉTÉO EN DIRECT dans la grande baie vitrée (cellules x=30..252, y=22..162)
        wx0, wy0, ww, wh = 30 * sx, 22 * sy, 222 * sx, 140 * sy
        wv = self.current_weather_view()
        say = mpw.SAY[self.lang_of()]

        # Léger voile de contraste en haut de la vitre
        cr.save()
        cr.rectangle(wx0, wy0, ww, 30 * sy)
        grad = cairo.LinearGradient(0, wy0, 0, wy0 + 30 * sy)
        grad.add_color_stop_rgba(0.0, gr, gg, gb, 0.55)
        grad.add_color_stop_rgba(1.0, gr, gg, gb, 0.0)
        cr.set_source(grad)
        cr.fill()
        cr.restore()

        if wv:
            temp_str = f"{wv['temp']}°{self.unit_symbol()}"
            w_key = f"{temp_str}|{self.ground_int}"
            if w_key != self.weather_num_key or self.weather_num_surf is None:
                self.weather_num_surf, self.weather_num_buf, self.weather_num_cols, _ = psw.make_big_number_surface(temp_str, self.ground_int)
                self.weather_num_key = w_key
            th = 52.0 * (sy / 4.0)
            tw = (th / 21.0) * self.weather_num_cols
            tx = wx0 + ww - 22.0 - tw
            ty = wy0 + 16.0
            cr.save()
            cr.translate(tx, ty)
            cr.scale(tw / self.weather_num_cols, th / 21.0)
            cr.set_source_surface(self.weather_num_surf, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_NEAREST)
            cr.paint()
            cr.restore()

            self._draw_text(cr, wv["place"], wx0 + 22, wy0 + 14, 24.0 * (sy / 4.0), 700, (*CREAM_RGB, 1.0), tx - wx0 - 34, "left")
            self._draw_text(cr, wv["sun"] or wv["word"], wx0 + 22, wy0 + 46, 16.0 * (sy / 4.0), 500, (*CREAM_RGB, 0.95), tx - wx0 - 34, "left")
            # Panneau compact de prévisions 5 jours dans le bas gauche de la baie vitrée (au clic)
            if self.show_forecast:
                fx, fy, fw, fh = wx0 + 20, wy0 + wh - 156, 250, 140
                psw.rounded_rect_path(cr, fx, fy, fw, fh, 10)
                cr.set_source_rgba(0.04, 0.07, 0.13, 0.86)
                cr.fill()
                cr.set_source_rgba(*CREAM_RGB, 0.16)
                cr.set_line_width(1.0)
                psw.rounded_rect_path(cr, fx + 0.5, fy + 0.5, fw - 1, fh - 1, 10)
                cr.stroke()
                weekdays = mpw.WEEKDAYS_MAP.get(self.lang_of(), mpw.WEEKDAYS_FR)
                days = wv["d"]["days"][:5]
                for i_d, day in enumerate(days):
                    ry = fy + 10 + i_d * 24
                    if i_d == 0:
                        d_lbl = self.t("today_short")
                    else:
                        dt = datetime.strptime(day["date"], "%Y-%m-%d")
                        d_lbl = weekdays[dt.weekday()].capitalize()
                    cond_w = say[mpw.word_of(day["code"], mpw.cond_of(day["code"], 0), "day")]
                    t_lbl = f"{int(round(day['lo']))}° / {int(round(day['hi']))}°"
                    self._draw_text(cr, d_lbl, fx + 12, ry, 12.0, 600, (*CREAM_RGB, 1.0), 46, "left", mono=True, shadow=False)
                    self._draw_text(cr, cond_w, fx + 62, ry, 12.0, 400, (*CREAM_RGB, 0.85), 112, "left", mono=True, shadow=False)
                    self._draw_text(cr, t_lbl, fx + fw - 78, ry, 12.0, 600, (*(GOLD_RGB if i_d == 0 else CREAM_RGB), 0.96), 66, "right", mono=True, shadow=False)
                self.hit_regions.append(("toggle_forecast", None, fx, fy, fw, fh))
        else:
            msg = say["missing" if self.weather_missing else "loading"]
            self._draw_text(cr, msg, wx0 + 22, wy0 + 18, 18.0 * (sy / 4.0), 600, (*CREAM_RGB, 0.95), ww - 44, "left")

        # 4. GRAND SECOND ÉCRAN EXTERNE (cellules x=175..315, y=103..175 -> 560x288 px)
        st = self.collector.latest
        m1_x, m1_y, m1_w, m1_h = 175 * sx, 103 * sy, 140 * sx, 72 * sy
        vps_url_cfg = (self.config["settings"].get("vpsUrl") or "").strip()
        vps_name = (self.config["settings"].get("vpsName") or "VPS").strip()[:10] or "VPS"
        src_mode = self.config["settings"].get("monitor1Source", "pc")
        if not vps_url_cfg:
            src_mode = "pc"

        title_max_w = m1_w - (176.0 if vps_url_cfg else 66.0)
        if src_mode == "vps":
            lat_txt = f" · {self.vps_latency_ms} ms" if (self.vps_online and self.vps_latency_ms is not None) else ""
            status_lbl = f"{self.t('online')}{lat_txt}" if self.vps_online else self.t("offline")
            m1_title = f"{vps_name} · {status_lbl}"
        else:
            m1_title = f"{self.t('ext_monitor')} · {self.collector.cpu_model}"

        self._draw_text(
            cr,
            m1_title,
            m1_x + 56,
            m1_y + 4,
            12.0 * (sy / 4.0),
            600,
            (*CREAM_RGB, 0.95),
            title_max_w,
            "left",
            mono=True,
        )

        # Bouton bascule discret [PC | VPS] en haut à droite de l'écran 1 si un VPS est configuré
        if vps_url_cfg:
            sw_y = m1_y + 3
            sw_h = 18.0
            pc_w = 34.0
            vps_w = 50.0
            vx_btn = m1_x + m1_w - 8.0 - vps_w
            px_btn = vx_btn - 4.0 - pc_w
            # PC
            psw.rounded_rect_path(cr, px_btn, sw_y, pc_w, sw_h, 5)
            cr.set_source_rgba(*CREAM_RGB, 0.24 if src_mode == "pc" else 0.08)
            cr.fill()
            self._draw_text(cr, "PC", px_btn, sw_y + 2, 11.0 * (sy / 4.0), 600, (*(GOLD_RGB if src_mode == "pc" else CREAM_RGB), 1.0), pc_w, "center", mono=True, shadow=False)
            self.hit_regions.append(("m1_source", "pc", px_btn, sw_y, pc_w, sw_h))
            # VPS + point vert/rouge en ligne (libellé fixe "VPS", nom complet dans le titre)
            psw.rounded_rect_path(cr, vx_btn, sw_y, vps_w, sw_h, 5)
            cr.set_source_rgba(*CREAM_RGB, 0.24 if src_mode == "vps" else 0.08)
            cr.fill()
            dot_col = GREEN_RGB if self.vps_online else RED_RGB
            cr.arc(vx_btn + 9.0, sw_y + sw_h * 0.5, 3.0, 0, 2 * math.pi)
            cr.set_source_rgba(*dot_col, 1.0)
            cr.fill()
            self._draw_text(cr, "VPS", vx_btn + 14, sw_y + 2, 11.0 * (sy / 4.0), 600, (*(GOLD_RGB if src_mode == "vps" else CREAM_RGB), 1.0), vps_w - 16, "center", mono=True, shadow=False)
            self.hit_regions.append(("m1_source", "vps", vx_btn, sw_y, vps_w, sw_h))

        # 3 Jauges interactives sur la moitié haute de l'écran 1 (CPU, RAM, SSD)
        focus_graph = self.config["settings"].get("monitor1Graph", "cpu")
        if focus_graph not in ("cpu", "ram", "disk"):
            focus_graph = "cpu"

        pad_x = m1_x + 14
        inner_m1 = m1_w - 28
        rows_top = m1_y + 32
        row_step = 32.0 * (sy / 4.0)
        is_stale_vps = src_mode == "vps" and not self.vps_online
        bar_alpha = 0.35 if is_stale_vps else 0.95

        if src_mode == "vps":
            vd = self.vps_data or {}
            v_cpu = float(vd.get("cpu_pct") or 0.0)
            v_ram = float(vd.get("ram_pct") or 0.0)
            v_disk = float(vd.get("disk_pct") or 0.0)
            v_load = vd.get("load1", 0.0)
            v_up = vd.get("uptime") or "—"
            v_disks = vd.get("disks") or []
            _fmt_sz = lambda g: (f"{g / 1024.0:.1f} {self.t('tb')}".replace(".", "," if self.lang_of() == "fr" else ".") if g >= 1000.0 else f"{g:.0f} {self.t('gb')}")
            if len(v_disks) > 1:
                disk_txt = f"{_fmt_sz(float(vd.get('disk_used_gib') or 0))} / {_fmt_sz(float(vd.get('disk_tot_gib') or 0))} · {len(v_disks)} {self.t('disks')}"
            else:
                disk_txt = f"{_fmt_sz(float(vd.get('disk_used_gib') or 0))} / {_fmt_sz(float(vd.get('disk_tot_gib') or 0))} · {self.t('uptime')} {v_up}"
            m1_rows = [
                ("cpu", "CPU", v_cpu, f"{int(round(v_cpu))}% · load {v_load}".replace(".", "," if self.lang_of() == "fr" else ".")),
                ("ram", "RAM", v_ram, f"{float(vd.get('ram_used_gib') or 0):.1f}/{float(vd.get('ram_tot_gib') or 0):.1f} {self.t('gb')} ({int(round(v_ram))}%)".replace(".", "," if self.lang_of() == "fr" else ".")),
                ("disk", "SSD", v_disk, disk_txt),
            ]
            active_hist = list(self.vps_history[focus_graph])
        else:
            zram_note = f"{self.t('swap')} {int(round(st['swap_used_mib']))} {self.t('mb')}" if st["swap_used_mib"] >= 8 else self.t("zram_on")
            dec = "," if self.lang_of() == "fr" else "."
            m1_rows = [
                ("cpu", "CPU", st["cpu_pct"], f"{int(round(st['cpu_pct']))}% · {st['freq_ghz']:.1f} GHz · {int(round(st['cpu_temp'] or 0))}°C".replace(".", dec)),
                ("ram", "RAM", st["ram_pct"], f"{st['ram_used_gib']:.1f}/{st['ram_tot_gib']:.1f} {self.t('gb')} ({int(round(st['ram_pct']))}%) · {zram_note}".replace(".", dec)),
                ("disk", "SSD", st["disk_pct"], f"{st['disk_used_gib']:.0f}/{st['disk_tot_gib']:.0f} {self.t('gb')} ({int(round(st['disk_pct']))}%) · R {psw.format_rate_short(st['disk_read_bps'])}" if self.lang_of() != "fr" else f"{st['disk_used_gib']:.0f}/{st['disk_tot_gib']:.0f} {self.t('gb')} ({int(round(st['disk_pct']))}%) · L {psw.format_rate_short(st['disk_read_bps'])}"),
            ]
            active_hist = list(self.collector.history[focus_graph])

        for idx, (gkey, lbl, pct, r_txt) in enumerate(m1_rows):
            ry = rows_top + idx * row_step
            is_sel = focus_graph == gkey
            is_hov = self._is_hit_hovered(pad_x - 4, ry, inner_m1 + 8, row_step - 2)
            if is_sel or is_hov:
                psw.rounded_rect_path(cr, pad_x - 4, ry, inner_m1 + 8, row_step - 4, 6)
                cr.set_source_rgba(*CREAM_RGB, 0.13 if is_sel else 0.07)
                cr.fill()

            self._draw_text(cr, lbl, pad_x + 2, ry + 6, 12.0 * (sy / 4.0), 600, (*(GOLD_RGB if is_sel else CREAM_RGB), 0.55 if is_stale_vps else 1.0), 46, "left", mono=True)

            bx = pad_x + 50
            bw = 160.0 * (sx / 4.0)
            by = ry + 11.0 * (sy / 4.0)
            bh = 8.0 * (sy / 4.0)
            cr.rectangle(bx, by, bw, bh)
            cr.set_source_rgba(*CREAM_RGB, 0.16)
            cr.fill()
            cr.rectangle(bx, by, max(2.0, (max(0.0, min(100.0, pct)) / 100.0) * bw), bh)
            cr.set_source_rgba(*self._bar_color(pct), bar_alpha)
            cr.fill()

            self._draw_text(cr, r_txt, bx + bw + 10, ry + 6, 12.0 * (sy / 4.0), 600 if is_sel else 400, (*CREAM_RGB, 0.48 if is_stale_vps else 0.95), inner_m1 - (50 + bw + 12), "right", mono=True)
            self.hit_regions.append(("m1_graph", gkey, pad_x - 4, ry, inner_m1 + 8, row_step - 2))

        # Moitié basse de l'écran 1 : Graphique 24 barres en direct + Gros chiffre pixel à droite !
        g_top = rows_top + 3 * row_step + 8 * (sy / 4.0)
        g_h = (m1_y + m1_h - 12) - g_top

        if src_mode == "vps":
            vd = self.vps_data or {}
            if focus_graph == "ram":
                p_hero = f"{int(round(float(vd.get('ram_pct') or 0)))}%"
                g_label = f"{self.t('ram_mem')} · {vps_name}"
            elif focus_graph == "disk":
                p_hero = f"{int(round(float(vd.get('disk_pct') or 0)))}%"
                v_disks = vd.get("disks") or []
                if len(v_disks) > 1:
                    g_label = " · ".join(f"{d.get('path', '/')} {float(d.get('used_gib') or 0):.0f}/{float(d.get('tot_gib') or 0):.0f} {self.t('gb')}" for d in v_disks)
                else:
                    g_label = f"{self.t('net')} {vps_name}: ↓ {psw.format_rate_short(float(vd.get('net_down_bps') or 0))}  ↑ {psw.format_rate_short(float(vd.get('net_up_bps') or 0))}"
            else:
                p_hero = f"{int(round(float(vd.get('cpu_pct') or 0)))}%"
                g_label = f"{self.t('cpu_load')} · {vps_name}"
            if not self.vps_online:
                p_hero = "--"
                g_label = f"{vps_name} {self.t('offline_last')}"
        else:
            if focus_graph == "ram":
                p_hero = f"{int(round(st['ram_pct']))}%"
                g_label = f"{self.t('ram_mem')} (48 s)"
            elif focus_graph == "disk":
                p_hero = f"{int(round(st['disk_pct']))}%"
                g_label = self.t("disk_io")
            else:
                p_hero = f"{int(round(st['cpu_pct']))}%"
                g_label = f"{self.t('cpu_load')} (48 s)"

        p_key = f"{p_hero}|{self.ground_int}"
        if p_key != self.pc_num_key or self.pc_num_surf is None:
            self.pc_num_surf, self.pc_num_buf, self.pc_num_cols, _ = psw.make_big_number_surface(p_hero, self.ground_int)
            self.pc_num_key = p_key

        ph = 38.0 * (sy / 4.0)
        pw_num = (ph / 21.0) * self.pc_num_cols
        px_num = pad_x + inner_m1 - pw_num
        py_num = g_top + (g_h - ph) * 0.5 + 4
        cr.save()
        cr.translate(px_num, py_num)
        cr.scale(pw_num / self.pc_num_cols, ph / 21.0)
        cr.set_source_surface(self.pc_num_surf, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_NEAREST)
        cr.paint()
        cr.restore()

        chart_w = max(120.0, inner_m1 - pw_num - 22.0)
        vps_multi_disks = (src_mode == "vps" and focus_graph == "disk" and len((self.vps_data or {}).get("disks") or []) > 1)
        if vps_multi_disks:
            _fmt_sz = lambda g: (f"{g / 1024.0:.1f} {self.t('tb')}".replace(".", "," if self.lang_of() == "fr" else ".") if g >= 1000.0 else f"{g:.0f} {self.t('gb')}")
            v_disks = (self.vps_data or {}).get("disks") or []
            self._draw_text(cr, f"{self.t('volumes')} · {vps_name}", pad_x, g_top, 11.0 * (sy / 4.0), 600, (*CREAM_RGB, 0.72), chart_w, "left", mono=True)
            shown = v_disks[:4]
            d_top = g_top + 22.0
            d_step = max(24.0, min(36.0, (g_h - 24.0) / max(1, len(shown))))
            lbl_w = 88.0 * (sx / 4.0)
            val_w = 132.0 * (sx / 4.0)
            d_bw = max(60.0, chart_w - lbl_w - val_w - 16.0)
            for i_d, dinfo in enumerate(shown):
                dy = d_top + i_d * d_step
                d_path = str(dinfo.get("path") or "/")
                d_pct = max(0.0, min(100.0, float(dinfo.get("pct") or 0.0)))
                d_used = float(dinfo.get("used_gib") or 0.0)
                d_tot = float(dinfo.get("tot_gib") or 0.0)
                self._draw_text(cr, d_path, pad_x, dy + 2, 11.5 * (sy / 4.0), 600, (*CREAM_RGB, 0.52 if is_stale_vps else 0.95), lbl_w, "left", mono=True)
                dbx = pad_x + lbl_w + 6.0
                dby = dy + 7.0
                dbh = 8.0 * (sy / 4.0)
                cr.rectangle(dbx, dby, d_bw, dbh)
                cr.set_source_rgba(*CREAM_RGB, 0.16)
                cr.fill()
                cr.rectangle(dbx, dby, max(2.0, (d_pct / 100.0) * d_bw), dbh)
                cr.set_source_rgba(*self._bar_color(d_pct), bar_alpha)
                cr.fill()
                d_val = f"{_fmt_sz(d_used)}/{_fmt_sz(d_tot)} ({int(round(d_pct))}%)"
                self._draw_text(cr, d_val, dbx + d_bw + 8.0, dy + 2, 11.0 * (sy / 4.0), 400, (*CREAM_RGB, 0.48 if is_stale_vps else 0.92), val_w, "right", mono=True)
        else:
            self._draw_text(cr, g_label, pad_x, g_top, 11.0 * (sy / 4.0), 600, (*CREAM_RGB, 0.72), chart_w, "left", mono=True)
            fixed_100 = (focus_graph in ("cpu", "ram")) or (src_mode == "vps")
            self._draw_mini_bars(cr, active_hist, fixed_100, pad_x, g_top + 20, chart_w, max(24.0, g_h - 24), GOLD_RGB if focus_graph == "cpu" else GREEN_RGB, dimmed=is_stale_vps)

        # 5. ÉCRAN DU PC PORTABLE À DROITE (cellules x=338..432, y=122..177 -> 376x220 px)
        m2_x, m2_y, m2_w, m2_h = 338 * sx, 122 * sy, 94 * sx, 55 * sy
        self._draw_text(cr, f"{self.t('laptop')} · {st['active_iface']}", m2_x + 54, m2_y + 4, 12.0 * (sy / 4.0), 600, (*CREAM_RGB, 0.95), m2_w - 60, "left", mono=True)

        p2_x = m2_x + 16
        in2_w = m2_w - 32
        y2 = m2_y + 28
        self._draw_text(cr, f"↓ {psw.format_rate_short(st['net_down_bps'])}", p2_x, y2, 13.0 * (sy / 4.0), 600, (*GREEN_RGB, 1.0), in2_w * 0.52, "left", mono=True)
        self._draw_text(cr, f"↑ {psw.format_rate_short(st['net_up_bps'])}", p2_x + in2_w * 0.48, y2, 13.0 * (sy / 4.0), 600, (*GOLD_RGB, 1.0), in2_w * 0.52, "right", mono=True)

        # Courbe de barres débit réseau sur l'écran du portable
        self._draw_mini_bars(cr, list(self.collector.history["net"]), False, p2_x, y2 + 24, in2_w, 32 * (sy / 4.0), GREEN_RGB)

        # Séparateur fin + Températures & Batterie du portable
        sep_y = y2 + 64 * (sy / 4.0)
        cr.rectangle(p2_x, sep_y, in2_w, 1)
        cr.set_source_rgba(*CREAM_RGB, 0.16)
        cr.fill()

        ct = f"{int(round(st['cpu_temp']))}°C" if st.get("cpu_temp") is not None else "—"
        nt = f"{int(round(st['nvme_temp']))}°C" if st.get("nvme_temp") is not None else "—"
        wt = f"{int(round(st['wifi_temp']))}°C" if st.get("wifi_temp") is not None else "—"
        self._draw_text(cr, f"CPU {ct}  ·  NVMe {nt}  ·  Wi-Fi {wt}", p2_x, sep_y + 8, 11.0 * (sy / 4.0), 600, (*CREAM_RGB, 0.94), in2_w, "left", mono=True)

        if st.get("bat_pct") is not None:
            b_state = self.t("ac") if st.get("bat_charging") else self.t("bat")
            b_line = f"{self.t('bat')} {st['bat_pct']}% ({b_state}) · {self.t('uptime')} {st['uptime']}"
        else:
            b_line = f"{self.t('uptime_since')} {st['uptime']}"
        self._draw_text(cr, b_line, p2_x, sep_y + 28, 11.0 * (sy / 4.0), 600, (*(GOLD_RGB if st.get("bat_charging") else CREAM_RGB), 0.92), in2_w, "left", mono=True)
        if vps_url_cfg:
            if self.vps_online and self.vps_data:
                vps_line = f"{vps_name} : CPU {int(round(float(self.vps_data.get('cpu_pct') or 0)))}% · RAM {int(round(float(self.vps_data.get('ram_pct') or 0)))}% · {self.vps_latency_ms} ms"
                vps_col = GREEN_RGB
            else:
                vps_line = f"{vps_name} : {self.t('offline')}"
                vps_col = RED_RGB
            self._draw_text(cr, vps_line, p2_x, sep_y + 48, 11.0 * (sy / 4.0), 600, (*vps_col, 0.92), in2_w, "left", mono=True)
        else:
            dec = "," if self.lang_of() == "fr" else "."
            self._draw_text(cr, f"Session ↓ {st['net_rx_tot_gib']:.1f} {self.t('gb')}  ·  ↑ {st['net_tx_tot_gib']:.1f} {self.t('gb')}".replace(".", dec), p2_x, sep_y + 48, 11.0 * (sy / 4.0), 400, (*CREAM_RGB, 0.80), in2_w, "left", mono=True)

        # 6. BANDEAU SOMBRE SOUS LE BUREAU (grille verticale 4 px) :
        if wv:
            bar_x = wx0
            bar_w = 520.0 * (sx / 4.0)
            bar_y = 244 * sy
            self._draw_weather_bars(cr, wv, bar_x, bar_y, bar_w, 28.0 * (sy / 4.0))

            tick_y = bar_y + 32.0 * (sy / 4.0)
            for i_t, h_t in enumerate((0, 6, 12, 18)):
                self._draw_text(cr, self.hour_label(h_t), bar_x + i_t * (bar_w / 4.0), tick_y, 12.0 * (sy / 4.0), 400, (*CREAM_RGB, 0.82))

            # Boutons capsules < Heure > juste à droite de la courbe 24h
            nav_x = bar_x + bar_w + 24.0
            nav_y = 248 * sy
            if wv["at"]["hour"] > 0:
                self._draw_pill_button(cr, nav_x, nav_y, 48, 36, self._is_hit_hovered(nav_x, nav_y, 48, 36))
                self._draw_chevron(cr, nav_x + 24, nav_y + 18, -1)
                self.hit_regions.append(("prev_hour", None, nav_x, nav_y, 48, 36))

            h_lbl = wv["clock"] if wv["is_now"] else f"{wv['clock']} {self.t('now_suffix')}"
            hx_btn, hw_btn = nav_x + 56, 104.0
            if self._is_hit_hovered(hx_btn, nav_y, hw_btn, 36):
                psw.rounded_rect_path(cr, hx_btn, nav_y, hw_btn, 36, 18)
                cr.set_source_rgba(*CREAM_RGB, 0.12)
                cr.fill()
            self._draw_text(cr, h_lbl, hx_btn, nav_y + 8, 13.0, 600, (*CREAM_RGB, 1.0), hw_btn, "center")
            self.hit_regions.append(("now_hour", None, hx_btn, nav_y, hw_btn, 36))

            rx_btn = hx_btn + hw_btn + 8
            if wv["at"]["hour"] < 23:
                self._draw_pill_button(cr, rx_btn, nav_y, 48, 36, self._is_hit_hovered(rx_btn, nav_y, 48, 36))
                self._draw_chevron(cr, rx_btn + 24, nav_y + 18, 1)
                self.hit_regions.append(("next_hour", None, rx_btn, nav_y, 48, 36))

        # À droite sous le bureau : boutons épurés sans emojis, alignés à la même hauteur
        ctrl_y = 248 * sy
        btns = [
            ("toggle_forecast", self.t("btn_5d"), 78.0),
            ("locate", self.t("btn_locate"), 104.0),
            ("refresh", self.t("btn_refresh"), 96.0),
            ("settings", self.t("btn_settings"), 92.0),
        ]
        cur_rx = W - 48.0
        for act, label, bw in reversed(btns):
            cur_rx -= bw
            hov = self._is_hit_hovered(cur_rx, ctrl_y, bw, 36)
            is_on = act == "toggle_forecast" and self.show_forecast
            self._draw_pill_button(cr, cur_rx, ctrl_y, bw, 36, hov, alpha_base=0.22 if is_on else 0.10)
            txt_col = GOLD_RGB if is_on else CREAM_RGB
            self._draw_text(cr, label, cur_rx, ctrl_y + 9, 13.0, 600, (*txt_col, 0.98 if (hov or is_on) else 0.72), bw, "center")
            self.hit_regions.append((act, None, cur_rx, ctrl_y, bw, 36))
            cur_rx -= 8.0

        return False

    def _draw_mini_bars(self, cr: cairo.Context, vals: list, fixed_100: bool, x0: float, y0: float, w: float, h: float, active_rgb: tuple, dimmed: bool = False):
        n = len(vals)
        if not n:
            return
        hi = 100.0 if fixed_100 else max(10.0, max(vals) * 1.15)
        col_w = w / n
        for i, val in enumerate(vals):
            cx = x0 + i * col_w
            bx = cx + col_w * 0.14
            bw = max(2.0, col_w * 0.72)
            pct = max(0.08, min(1.0, val / hi))
            bh = pct * h
            by = y0 + h - bh
            if i == n - 1:
                cr.set_source_rgba(*active_rgb, 0.35 if dimmed else 0.98)
            else:
                cr.set_source_rgba(*CREAM_RGB, 0.16 if dimmed else 0.34)
            cr.rectangle(bx, by, bw, bh)
            cr.fill()

    def _draw_weather_bars(self, cr: cairo.Context, wv: dict, x0: float, y0: float, w: float, h: float):
        hours = wv["hours"]
        n = len(hours)
        if not n:
            return
        temps = [item["temp"] for item in hours]
        lo = min(temps) - 3.0
        span = max(1.0, max(temps) - lo)
        col_w = w / n
        for i, item in enumerate(hours):
            cx = x0 + i * col_w
            bx = cx + col_w * 0.15
            bw = max(2.0, col_w * 0.70)
            pct = max(0.08, (item["temp"] - lo) / span)
            bh = pct * h
            by = y0 + h - bh
            is_active = item["hour"] == wv["at"]["hour"]
            is_hov = self._is_hit_hovered(cx, y0, col_w, h)
            alpha = 1.0 if is_active else (0.72 if is_hov else 0.34)
            cr.rectangle(bx, by, bw, bh)
            cr.set_source_rgba(*CREAM_RGB, alpha)
            cr.fill()
            self.hit_regions.append(("pick_hour", item["hour"], cx, y0, col_w, h))

    # --- Interactions souris ---
    def _step_hour(self, delta: int):
        wv = self.current_weather_view()
        if not wv:
            return
        to = max(0, min(23, wv["at"]["hour"] + delta))
        self.pick_hour = None if to == wv["now_hour"] else {"date": wv["date"], "hour": to}
        self._ensure_scene_frames()
        self.darea.queue_draw()

    def _on_button_press(self, _widget, event: Gdk.EventButton):
        if event.button == 3:
            self._build_menu().popup_at_pointer(event)
            return True
        if event.button != 1:
            return False
        for act, arg, x, y, w, h in reversed(self.hit_regions):
            if x <= event.x <= x + w and y <= event.y <= y + h:
                self._handle_action(act, arg)
                return True
        return False

    def _handle_action(self, act: str, arg):
        if act == "prev_hour":
            self._step_hour(-1)
        elif act == "next_hour":
            self._step_hour(1)
        elif act == "now_hour":
            self.pick_hour = None
            self._ensure_scene_frames()
            self.darea.queue_draw()
        elif act == "pick_hour":
            wv = self.current_weather_view()
            if wv:
                self.pick_hour = None if arg == wv["now_hour"] else {"date": wv["date"], "hour": int(arg)}
                self._ensure_scene_frames()
                self.darea.queue_draw()
        elif act == "m1_graph":
            self.config["settings"]["monitor1Graph"] = str(arg)
            save_config(self.config)
            self.pc_num_key = ""
            self.darea.queue_draw()
        elif act == "m1_source":
            self.config["settings"]["monitor1Source"] = str(arg)
            save_config(self.config)
            self.pc_num_key = ""
            if arg == "vps":
                self.poll_vps_async()
            self.darea.queue_draw()
        elif act == "locate":
            self.config["settings"]["location"] = ""
            self.config["settings"]["decorOverride"] = "auto"
            save_config(self.config)
            self.pick_hour = None
            self.refresh_weather_async()
        elif act == "refresh":
            self.pick_hour = None
            self.collector.sample()
            self.poll_vps_async()
            self.refresh_weather_async()
        elif act == "settings":
            self._open_settings_dialog()
        elif act == "toggle_forecast":
            self.show_forecast = not self.show_forecast
            self.darea.queue_draw()

    def _on_motion(self, _widget, event: Gdk.EventMotion):
        prev_any = any(x <= self.mouse_x <= x + w and y <= self.mouse_y <= y + h for _, _, x, y, w, h in self.hit_regions)
        self.mouse_x = event.x
        self.mouse_y = event.y
        self.hovered = True
        now_any = any(x <= self.mouse_x <= x + w and y <= self.mouse_y <= y + h for _, _, x, y, w, h in self.hit_regions)
        if prev_any or now_any:
            self.darea.queue_draw()
        return False

    def _on_enter(self, _widget, event: Gdk.EventCrossing):
        self.hovered = True
        self.mouse_x = event.x
        self.mouse_y = event.y
        return False

    def _on_leave(self, _widget, _event: Gdk.EventCrossing):
        self.hovered = False
        self.mouse_x = -1.0
        self.mouse_y = -1.0
        self.darea.queue_draw()
        return False

    def _on_scroll(self, _widget, event: Gdk.EventScroll):
        # Molette sur la baie vitrée / courbe météo -> change l'heure météo
        if event.x < self.screen_w * 0.52:
            if event.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.LEFT):
                self._step_hour(-1)
            elif event.direction in (Gdk.ScrollDirection.DOWN, Gdk.ScrollDirection.RIGHT):
                self._step_hour(1)
        return True

    # --- Menu barre système & Réglages ---
    def _build_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()

        it_loc = Gtk.MenuItem(label=self.t("menu_locate"))
        it_loc.connect("activate", lambda *_: self._handle_action("locate", None))
        menu.append(it_loc)

        it_ref = Gtk.MenuItem(label=self.t("menu_refresh"))
        it_ref.connect("activate", lambda *_: self._handle_action("refresh", None))
        menu.append(it_ref)

        it_set = Gtk.MenuItem(label=self.t("menu_settings"))
        it_set.connect("activate", lambda *_: self._open_settings_dialog())
        menu.append(it_set)

        menu.append(Gtk.SeparatorMenuItem())

        it_quit = Gtk.MenuItem(label=self.t("menu_quit"))
        it_quit.connect("activate", lambda *_: Gtk.main_quit())
        menu.append(it_quit)

        menu.show_all()
        return menu

    def _setup_tray(self):
        if AppIndicator is None:
            return
        icon_name = str(ICON_PATH) if ICON_PATH.exists() else "preferences-desktop-wallpaper"
        self.indicator = AppIndicator.Indicator.new(
            "pixel-room-wallpaper",
            icon_name,
            AppIndicator.IndicatorCategory.APPLICATION_STATUS,
        )
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.indicator.set_title("Pixel Room")
        self.indicator.set_menu(self._build_menu())

    def _open_settings_dialog(self):
        dlg = Gtk.Dialog(title=self.t("dlg_title"), transient_for=None, flags=0)
        dlg.set_position(Gtk.WindowPosition.CENTER)
        dlg.set_keep_above(True)
        dlg.add_buttons(self.t("dlg_cancel"), Gtk.ResponseType.CANCEL, self.t("dlg_apply"), Gtk.ResponseType.OK)
        dlg.set_default_size(380, -1)

        box = dlg.get_content_area()
        box.set_spacing(10)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(14)
        box.set_margin_end(14)

        grid = Gtk.Grid(column_spacing=10, row_spacing=10)
        box.add(grid)
        s = self.config["settings"]

        grid.attach(Gtk.Label(label=self.t("dlg_city"), xalign=0), 0, 0, 1, 1)
        cbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        entry_city = Gtk.Entry()
        entry_city.set_placeholder_text(self.t("dlg_city_ph"))
        entry_city.set_text(s.get("location") or "")
        entry_city.set_hexpand(True)
        btn_auto = Gtk.Button(label="Auto")
        cbox.pack_start(entry_city, True, True, 0)
        cbox.pack_start(btn_auto, False, False, 0)
        grid.attach(cbox, 1, 0, 1, 1)

        grid.attach(Gtk.Label(label=self.t("dlg_decor"), xalign=0), 0, 1, 1, 1)
        combo_decor = Gtk.ComboBoxText()
        use_en = self.lang_of() != "fr"
        for k, lbl in mpw.DECOR_CHOICES:
            combo_decor.append(k, DECOR_LABELS_EN.get(k, lbl) if use_en else lbl)
        combo_decor.set_active_id(s.get("decorOverride", "auto"))
        grid.attach(combo_decor, 1, 1, 1, 1)

        grid.attach(Gtk.Label(label=self.t("dlg_lang"), xalign=0), 0, 2, 1, 1)
        combo_lang = Gtk.ComboBoxText()
        for opt_id, lbl in (
            ("Automatique", self.t("dlg_lang_auto")),
            ("Français", "Français"),
            ("English", "English"),
            ("Español", "Español"),
            ("Deutsch", "Deutsch"),
            ("Italiano", "Italiano"),
            ("Português", "Português"),
        ):
            combo_lang.append(opt_id, lbl)
        combo_lang.set_active_id(s.get("option", "Automatique"))
        grid.attach(combo_lang, 1, 2, 1, 1)

        grid.attach(Gtk.Label(label=self.t("dlg_anim"), xalign=0), 0, 3, 1, 1)
        combo_anim = Gtk.ComboBoxText()
        combo_anim.append("1", self.t("dlg_anim_on"))
        combo_anim.append("0", self.t("dlg_anim_off"))
        combo_anim.set_active_id("1" if s.get("animated", True) else "0")
        grid.attach(combo_anim, 1, 3, 1, 1)

        grid.attach(Gtk.Label(label=self.t("dlg_pause"), xalign=0), 0, 4, 1, 1)
        combo_pause = Gtk.ComboBoxText()
        combo_pause.append("1", self.t("dlg_pause_on"))
        combo_pause.append("0", self.t("dlg_pause_off"))
        combo_pause.set_active_id("1" if s.get("autoPauseOnMaximized", True) else "0")
        grid.attach(combo_pause, 1, 4, 1, 1)

        grid.attach(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), 0, 5, 2, 1)

        grid.attach(Gtk.Label(label=self.t("dlg_vps_name"), xalign=0), 0, 6, 1, 1)
        entry_vps_name = Gtk.Entry()
        entry_vps_name.set_placeholder_text("VPS")
        entry_vps_name.set_text(s.get("vpsName") or "VPS")
        grid.attach(entry_vps_name, 1, 6, 1, 1)

        grid.attach(Gtk.Label(label=self.t("dlg_vps_url"), xalign=0), 0, 7, 1, 1)
        entry_vps_url = Gtk.Entry()
        entry_vps_url.set_placeholder_text(self.t("dlg_vps_url_ph"))
        entry_vps_url.set_text(s.get("vpsUrl") or "")
        grid.attach(entry_vps_url, 1, 7, 1, 1)

        grid.attach(Gtk.Label(label=self.t("dlg_vps_tok"), xalign=0), 0, 8, 1, 1)
        entry_vps_token = Gtk.Entry()
        entry_vps_token.set_visibility(False)
        entry_vps_token.set_placeholder_text("Bearer token")
        entry_vps_token.set_text(s.get("vpsToken") or "")
        grid.attach(entry_vps_token, 1, 8, 1, 1)

        btn_auto.connect("clicked", lambda *_: (entry_city.set_text(""), combo_decor.set_active_id("auto")))

        dlg.show_all()
        resp = dlg.run()
        if resp == Gtk.ResponseType.OK:
            prev_city = s.get("location") or ""
            prev_opt = s.get("option") or "English"
            prev_vps_url = s.get("vpsUrl") or ""
            s["location"] = entry_city.get_text().strip()
            s["decorOverride"] = combo_decor.get_active_id() or "auto"
            s["option"] = combo_lang.get_active_id() or "English"
            s["animated"] = (combo_anim.get_active_id() or "1") == "1"
            s["autoPauseOnMaximized"] = (combo_pause.get_active_id() or "1") == "1"
            s["vpsName"] = entry_vps_name.get_text().strip() or "VPS"
            raw_vps = entry_vps_url.get_text().strip()
            try:
                s["vpsUrl"] = normalize_vps_url(raw_vps)
            except ValueError:
                s["vpsUrl"] = ""
            s["vpsToken"] = entry_vps_token.get_text().strip()
            save_config(self.config)
            if hasattr(self, "indicator"):
                self.indicator.set_menu(self._build_menu())
            self._recompute_occlusion()
            self._sync_timers()
            if s["vpsUrl"] and s["vpsUrl"] != prev_vps_url:
                self.poll_vps_async()
            if s["location"] != prev_city or s["option"] != prev_opt or not self.weather_data:
                self.refresh_weather_async()
            else:
                self._ensure_scene_frames()
                self.darea.queue_draw()
        dlg.destroy()


def stop_previous_and_standalone_widgets():
    """Arrête une éventuelle instance précédente ainsi que les 2 widgets séparés pour ne pas les superposer."""
    killed = False
    for pfile, script_name in (
        (PID_FILE, "pixel_room_wallpaper.py"),
        (Path.home() / ".config" / "meteo-pixel-widget" / "widget.pid", "meteo_pixel_widget.py"),
        (Path.home() / ".config" / "pc-stats-pixel-widget" / "widget.pid", "pc_stats_widget.py"),
    ):
        if mpw.safe_kill_pidfile(pfile, script_name):
            killed = True
    if killed:
        time.sleep(0.25)
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    stop_previous_and_standalone_widgets()
    config = load_config()
    PixelRoomWallpaperApp(config)
    try:
        Gtk.main()
    finally:
        try:
            if PID_FILE.exists() and int(PID_FILE.read_text().strip()) == os.getpid():
                PID_FILE.unlink()
        except Exception:
            pass


if __name__ == "__main__":
    main()
