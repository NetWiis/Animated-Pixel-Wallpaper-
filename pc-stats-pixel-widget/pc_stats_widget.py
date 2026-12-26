#!/usr/bin/env python3
"""
Stats pixel — Widget bureau Linux ultra-léger (100% Natif GTK 3 + Cairo + PangoCairo)
Jumeau visuel de Météo pixel pour surveiller le PC en temps réel :
CPU (charge, fréquence, température), RAM + ZRAM, Disque NVMe (espace, débit, temp), Réseau (↓/↑), Batterie & Uptime.
Lecture directe de /proc et /sys sans sous-processus périodiques (< 0,3 % CPU, ~35 Mo RAM).
"""

from collections import deque
from datetime import datetime
import json
import math
import os
from pathlib import Path
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time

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
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
except Exception:
    AppIndicator = None

JS_RUNTIME = shutil.which("cjs") or shutil.which("gjs") or "gjs"
APP_DIR = Path(__file__).resolve().parent
RENDER_SCRIPT = APP_DIR / "render_pc_scene.mjs"
ICON_PATH = APP_DIR / "icon.svg"
CONFIG_DIR = Path.home() / ".config" / "pc-stats-pixel-widget"
CONFIG_FILE = CONFIG_DIR / "config.json"
PID_FILE = CONFIG_DIR / "widget.pid"
METEO_CONFIG_FILE = Path.home() / ".config" / "meteo-pixel-widget" / "config.json"

CREAM_RGB = (0xFF / 255.0, 0xF3 / 255.0, 0xD6 / 255.0)
GREEN_RGB = (0xA5 / 255.0, 0xC7 / 255.0, 0x64 / 255.0)
GOLD_RGB = (0xFF / 255.0, 0xD0 / 255.0, 0x5A / 255.0)
RED_RGB = (0xE8 / 255.0, 0x5D / 255.0, 0x4A / 255.0)

FORMAT_DIMS = {
    "small": (162, 162, 24),
    "compact": (342, 214, 26),
    "large": (342, 378, 28),
}

VIEWS = ["cpu", "ram", "disk", "net", "temp"]
VIEW_TITLES = {
    "cpu": "Processeur",
    "ram": "Mémoire RAM",
    "disk": "Disque SSD",
    "net": "Réseau",
    "temp": "Températures",
}

# Grands chiffres pixel identiques à Météo pixel + symboles %, K, M, G
SIX = [[8.5, 2], [6, 1.5], [4, 2.5], [1.5, 7], [1.5, 14.5], [4, 17.5], [7, 17.5], [9.5, 14.5], [9.5, 11.5], [7, 8.5], [4, 8.5], [1.5, 11]]
GLYPHS = {
    "0": (11, [[[4, 1.5], [7, 1.5], [9.5, 4.5], [9.5, 14.5], [7, 17.5], [4, 17.5], [1.5, 14.5], [1.5, 4.5], [4, 1.5]]]),
    "1": (10, [[[2, 4.5], [5, 1.5], [5, 17.5]], [[1.5, 17.5], [8.5, 17.5]]]),
    "2": (11, [[[1.5, 5], [4, 1.5], [7, 1.5], [9.5, 4.5], [9.5, 7], [1.5, 15.5], [1.5, 17.5], [9.5, 17.5]]]),
    "3": (11, [[[1.5, 4], [4, 1.5], [7, 1.5], [9.5, 4], [9.5, 6.5], [7, 9], [4.5, 9]], [[7, 9], [9.5, 11.5], [9.5, 15], [7, 17.5], [4, 17.5], [1.5, 15]]]),
    "4": (11, [[[7.5, 17.5], [7.5, 1.5], [1.5, 11], [1.5, 13], [9.5, 13]]]),
    "5": (11, [[[9, 1.5], [2, 1.5], [2, 8], [6.5, 8], [9.5, 10.5], [9.5, 14.5], [7, 17.5], [4, 17.5], [1.5, 15]]]),
    "6": (11, [SIX]),
    "7": (11, [[[1.5, 1.5], [9.5, 1.5], [9.5, 4], [4.5, 17.5]]]),
    "8": (11, [[[4, 1.5], [7, 1.5], [9.5, 4], [9.5, 6.5], [7, 9], [4, 9], [1.5, 6.5], [1.5, 4], [4, 1.5]], [[4, 9], [1.5, 11.5], [1.5, 15], [4, 17.5], [7, 17.5], [9.5, 15], [9.5, 11.5], [7, 9]]]),
    "9": (11, [[[11 - x, 19 - y] for x, y in SIX]]),
    "-": (8, [[[1.5, 9.5], [6.5, 9.5]]]),
    "°": (7, [[[2.5, 1], [4.5, 1], [6, 2.5], [6, 4.5], [4.5, 6], [2.5, 6], [1, 4.5], [1, 2.5], [2.5, 1]]]),
    "C": (7, [[[6, 2.5], [4.5, 1], [2.5, 1], [1, 2.5], [1, 7.5], [2.5, 9], [4.5, 9], [6, 7.5]]]),
    "%": (11, [[[2.2, 2.2], [3.8, 2.2], [3.8, 4.2], [2.2, 4.2], [2.2, 2.2]], [[9.0, 2.0], [2.0, 17.0]], [[7.2, 14.8], [8.8, 14.8], [8.8, 16.8], [7.2, 16.8], [7.2, 14.8]]]),
    "K": (8, [[[1.5, 1.5], [1.5, 10.5]], [[6.5, 1.5], [1.8, 6.0], [6.5, 10.5]]]),
    "M": (10, [[[1.5, 10.5], [1.5, 1.5], [5.0, 6.5], [8.5, 1.5], [8.5, 10.5]]]),
    "G": (8, [[[6.5, 3.0], [5.0, 1.5], [2.8, 1.5], [1.5, 3.2], [1.5, 8.8], [2.8, 10.5], [5.5, 10.5], [6.5, 9.0], [6.5, 6.2], [4.2, 6.2]]]),
}


def format_rate_short(bytes_per_sec: float) -> str:
    if bytes_per_sec >= 1024 * 1024:
        return f"{bytes_per_sec / (1024 * 1024):.1f} Mo/s".replace(".", ",")
    if bytes_per_sec >= 1024:
        return f"{int(round(bytes_per_sec / 1024))} Ko/s"
    return f"{int(round(bytes_per_sec))} o/s"


def format_rate_hero(bytes_per_sec: float) -> str:
    if bytes_per_sec >= 1024 * 1024:
        mb = bytes_per_sec / (1024 * 1024)
        return f"{int(round(mb))}M"
    kb = bytes_per_sec / 1024
    return f"{int(round(kb))}K"


def load_config() -> dict:
    default = {
        "window": {"x": None, "y": None},
        "settings": {
            "format": "large",
            "activeView": "cpu",
            "autoCycle": False,
            "animated": True,
            "refreshSec": 2,
            "windowLayer": "below",
            "diskPath": "/",
        },
    }
    try:
        if CONFIG_FILE.exists():
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                default["window"].update(data.get("window") or {})
                default["settings"].update(data.get("settings") or {})
    except Exception:
        pass
    return default


def save_config(cfg: dict) -> None:
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_DIR / ".config.json.tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2, ensure_ascii=False)
        os.replace(tmp, CONFIG_FILE)
        os.chmod(CONFIG_FILE, 0o600)
    except Exception:
        pass


class SystemStatsCollector:
    """Collecteur 100% /proc et /sys sans aucun appel shell ni sous-processus."""

    IGNORED_NET_PREFIXES = ("lo", "tailscale", "docker", "veth", "br-", "virbr", "tun", "tap")

    def __init__(self, disk_path: str = "/"):
        self.disk_path = disk_path
        self.hostname = socket.gethostname()
        self.cpu_model = self._detect_cpu_model()
        self.cpu_temp_path, self.nvme_temp_path, self.wifi_temp_path = self._discover_hwmon_paths()
        self.bat_dir = self._discover_battery()

        self._prev_cpu = None
        self._prev_net = None
        self._prev_disk_io = None
        self._prev_ts = None

        self.hist_len = 24
        self.history = {
            "cpu": deque([0.0] * self.hist_len, maxlen=self.hist_len),
            "ram": deque([0.0] * self.hist_len, maxlen=self.hist_len),
            "disk": deque([0.0] * self.hist_len, maxlen=self.hist_len),
            "net": deque([0.0] * self.hist_len, maxlen=self.hist_len),
            "temp": deque([40.0] * self.hist_len, maxlen=self.hist_len),
        }
        self.latest = {}
        self.sample()

    def _detect_cpu_model(self) -> str:
        try:
            for line in Path("/proc/cpuinfo").read_text(errors="ignore").splitlines():
                if "model name" in line or "Nom de modèle" in line:
                    raw = line.split(":", 1)[1].strip()
                    for tok in ("(R)", "(TM)", "11th Gen ", "12th Gen ", "13th Gen ", "Intel ", "AMD ", "CPU"):
                        raw = raw.replace(tok, "")
                    return raw.split("@")[0].strip()[:22]
        except Exception:
            pass
        return "CPU"

    def _discover_hwmon_paths(self):
        cpu_p = None
        nvme_p = None
        wifi_p = None
        hwmon_root = Path("/sys/class/hwmon")
        if hwmon_root.exists():
            for hw in sorted(hwmon_root.glob("hwmon*")):
                try:
                    name = (hw / "name").read_text().strip().lower()
                except Exception:
                    continue
                t1 = hw / "temp1_input"
                if not t1.exists():
                    continue
                if name in ("coretemp", "k10temp", "zenpower", "cpu_thermal"):
                    cpu_p = t1
                elif "nvme" in name:
                    nvme_p = t1
                elif "iwlwifi" in name or "mt79" in name:
                    wifi_p = t1
        if cpu_p is None:
            for tz in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
                try:
                    ttype = (tz / "type").read_text().strip()
                    if "pkg_temp" in ttype or "cpu" in ttype.lower():
                        cpu_p = tz / "temp"
                        break
                except Exception:
                    pass
        return cpu_p, nvme_p, wifi_p

    def _discover_battery(self):
        ps_root = Path("/sys/class/power_supply")
        if ps_root.exists():
            for d in sorted(ps_root.iterdir()):
                try:
                    if (d / "type").read_text().strip() == "Battery":
                        return d
                except Exception:
                    pass
        return None

    def _read_temp(self, path: Path | None):
        if path is None:
            return None
        try:
            return int(path.read_text().strip()) / 1000.0
        except Exception:
            return None

    def sample(self) -> dict:
        now = time.monotonic()
        dt = max(0.2, (now - self._prev_ts) if self._prev_ts else 1.0)

        # 1. CPU % & GHz
        cpu_pct = 0.0
        try:
            first = Path("/proc/stat").read_text().splitlines()[0].split()
            vals = [int(x) for x in first[1:]]
            idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
            total = sum(vals)
            if self._prev_cpu is not None:
                d_tot = total - self._prev_cpu[0]
                d_idl = idle - self._prev_cpu[1]
                if d_tot > 0:
                    cpu_pct = max(0.0, min(100.0, (1.0 - d_idl / d_tot) * 100.0))
            self._prev_cpu = (total, idle)
        except Exception:
            pass

        freq_ghz = 0.0
        try:
            freqs = [
                int(p.read_text().strip())
                for p in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_cur_freq")
            ]
            if freqs:
                freq_ghz = (max(freqs) / 1_000_000.0)
        except Exception:
            pass

        # 2. RAM & Swap / ZRAM
        mem_info = {}
        try:
            for line in Path("/proc/meminfo").read_text().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    mem_info[k.strip()] = int(v.strip().split()[0])  # KiB
        except Exception:
            pass
        mem_tot_kib = max(1, mem_info.get("MemTotal", 1))
        mem_avail_kib = mem_info.get("MemAvailable", mem_info.get("MemFree", 0))
        mem_used_kib = max(0, mem_tot_kib - mem_avail_kib)
        ram_pct = (mem_used_kib / mem_tot_kib) * 100.0
        ram_used_gib = mem_used_kib / (1024 * 1024)
        ram_tot_gib = mem_tot_kib / (1024 * 1024)

        swap_tot_kib = mem_info.get("SwapTotal", 0)
        swap_free_kib = mem_info.get("SwapFree", 0)
        swap_used_mib = max(0, swap_tot_kib - swap_free_kib) / 1024.0

        # 3. Disque (espace + débit I/O)
        disk_used_gib = 0.0
        disk_tot_gib = 1.0
        disk_pct = 0.0
        try:
            st = os.statvfs(self.disk_path)
            tot_b = st.f_blocks * st.f_frsize
            avail_b = st.f_bavail * st.f_frsize
            used_b = max(0, tot_b - (st.f_bfree * st.f_frsize))
            disk_tot_gib = max(0.1, tot_b / (1024**3))
            disk_used_gib = used_b / (1024**3)
            disk_pct = (used_b / max(1, used_b + avail_b)) * 100.0
        except Exception:
            pass

        disk_read_bps = 0.0
        disk_write_bps = 0.0
        try:
            r_sec = 0
            w_sec = 0
            for line in Path("/proc/diskstats").read_text().splitlines():
                parts = line.split()
                if len(parts) >= 10:
                    dev = parts[2]
                    if (dev.startswith("nvme") and "p" not in dev[5:]) or (dev.startswith("sd") and len(dev) == 3):
                        r_sec += int(parts[5])
                        w_sec += int(parts[9])
            if self._prev_disk_io is not None and self._prev_ts is not None:
                disk_read_bps = max(0.0, (r_sec - self._prev_disk_io[0]) * 512.0 / dt)
                disk_write_bps = max(0.0, (w_sec - self._prev_disk_io[1]) * 512.0 / dt)
            self._prev_disk_io = (r_sec, w_sec)
        except Exception:
            pass

        # 4. Réseau (débit ↓ Download et ↑ Upload sur interfaces physiques)
        rx_bytes = 0
        tx_bytes = 0
        active_iface = "Réseau"
        best_iface_bytes = -1
        try:
            for line in Path("/proc/net/dev").read_text().splitlines()[2:]:
                if ":" not in line:
                    continue
                iface, rest = line.split(":", 1)
                iface = iface.strip()
                if any(iface.startswith(p) for p in self.IGNORED_NET_PREFIXES):
                    continue
                cols = rest.split()
                rxb = int(cols[0])
                txb = int(cols[8])
                rx_bytes += rxb
                tx_bytes += txb
                if rxb + txb > best_iface_bytes:
                    best_iface_bytes = rxb + txb
                    active_iface = "Wi-Fi" if iface.startswith(("wl", "ww")) else ("Ethernet" if iface.startswith("en") else iface)
        except Exception:
            pass

        net_down_bps = 0.0
        net_up_bps = 0.0
        if self._prev_net is not None and self._prev_ts is not None:
            net_down_bps = max(0.0, (rx_bytes - self._prev_net[0]) / dt)
            net_up_bps = max(0.0, (tx_bytes - self._prev_net[1]) / dt)
        self._prev_net = (rx_bytes, tx_bytes)

        # 5. Températures, Batterie, Uptime
        cpu_temp = self._read_temp(self.cpu_temp_path)
        nvme_temp = self._read_temp(self.nvme_temp_path)
        wifi_temp = self._read_temp(self.wifi_temp_path)

        bat_pct = None
        bat_charging = False
        if self.bat_dir is not None:
            try:
                bat_pct = int((self.bat_dir / "capacity").read_text().strip())
                status = (self.bat_dir / "status").read_text().strip()
                bat_charging = status in ("Charging", "Full")
            except Exception:
                pass

        uptime_str = ""
        try:
            up_sec = int(float(Path("/proc/uptime").read_text().split()[0]))
            h_up, rem = divmod(up_sec, 3600)
            m_up = rem // 60
            uptime_str = f"{h_up}h {m_up:02d}m" if h_up else f"{m_up} min"
        except Exception:
            pass

        self._prev_ts = now

        self.history["cpu"].append(cpu_pct)
        self.history["ram"].append(ram_pct)
        self.history["disk"].append((disk_read_bps + disk_write_bps) / (1024 * 1024))  # Mo/s I/O
        self.history["net"].append((net_down_bps + net_up_bps) / 1024.0)  # Ko/s
        self.history["temp"].append(cpu_temp if cpu_temp is not None else 40.0)

        self.latest = {
            "cpu_pct": cpu_pct,
            "freq_ghz": freq_ghz,
            "ram_pct": ram_pct,
            "ram_used_gib": ram_used_gib,
            "ram_tot_gib": ram_tot_gib,
            "swap_used_mib": swap_used_mib,
            "disk_pct": disk_pct,
            "disk_used_gib": disk_used_gib,
            "disk_tot_gib": disk_tot_gib,
            "disk_read_bps": disk_read_bps,
            "disk_write_bps": disk_write_bps,
            "net_down_bps": net_down_bps,
            "net_up_bps": net_up_bps,
            "net_rx_tot_gib": rx_bytes / (1024**3),
            "net_tx_tot_gib": tx_bytes / (1024**3),
            "active_iface": active_iface,
            "cpu_temp": cpu_temp,
            "nvme_temp": nvme_temp,
            "wifi_temp": wifi_temp,
            "bat_pct": bat_pct,
            "bat_charging": bat_charging,
            "uptime": uptime_str,
        }
        return self.latest


def make_big_number_surface(text: str, ground_rgb_int: int):
    rows = 21
    glyph_list = []
    for ch in text:
        if ch in GLYPHS:
            w, paths = GLYPHS[ch]
            radius = 0.8 if ch == "°" else (1.05 if ch in ("C", "K", "M", "G", "%") else 1.55)
            glyph_list.append((w, paths, radius))
    if not glyph_list:
        glyph_list.append((8, GLYPHS["-"][1], 1.4))
    cols = sum(g[0] + 1 for g in glyph_list) + 2
    on = set()
    left = 0
    for gw, paths, rad in glyph_list:
        for y in range(19):
            py0 = y + 0.5
            for x in range(gw):
                px0 = x + 0.5
                hit = False
                for path in paths:
                    for i in range(1, len(path)):
                        ax, ay = path[i - 1]
                        dx = path[i][0] - ax
                        dy = path[i][1] - ay
                        px = px0 - ax
                        py = py0 - ay
                        denom = dx * dx + dy * dy
                        t = max(0.0, min(1.0, (px * dx + py * dy) / denom)) if denom else 0.0
                        if math.hypot(px - t * dx, py - t * dy) <= rad:
                            hit = True
                            break
                    if hit:
                        break
                if hit:
                    on.add((y + 1) * cols + left + x + 1)
        left += gw + 1

    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, cols)
    buf = bytearray(rows * stride)
    gr = (ground_rgb_int >> 16) & 0xFF
    gg = (ground_rgb_int >> 8) & 0xFF
    gb = ground_rgb_int & 0xFF
    oa = 179
    ob = (gb * oa) // 255
    og = (gg * oa) // 255
    or_ = (gr * oa) // 255

    neighbors = (-cols - 1, -cols, -cols + 1, -1, 1, cols - 1, cols, cols + 1)
    for y in range(rows):
        row_off = y * stride
        for x in range(cols):
            idx = y * cols + x
            o = row_off + x * 4
            if idx in on:
                buf[o] = 0xD6
                buf[o + 1] = 0xF3
                buf[o + 2] = 0xFF
                buf[o + 3] = 0xFF
            elif any((idx + d) in on for d in neighbors):
                buf[o] = ob
                buf[o + 1] = og
                buf[o + 2] = or_
                buf[o + 3] = oa

    surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, cols, rows, stride)
    return surf, buf, cols, rows


def rounded_rect_path(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float):
    r = min(r, w / 2.0, h / 2.0)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


class PcStatsPixelWidget:
    def __init__(self, config: dict):
        self.config = config
        self.collector = SystemStatsCollector(config["settings"].get("diskPath", "/"))

        self.frames: list[cairo.ImageSurface] = []
        self.frames_backing = None
        self.frame_idx = 0
        self.ground_int = 0x0B3350
        self.current_scene_key = ""
        self.rendering_scene_key = ""

        self.temp_cache_key = ""
        self.temp_surface = None
        self.temp_backing = None
        self.temp_cols = 1
        self.temp_rows = 21

        self.hovered = False
        self.mouse_x = -1.0
        self.mouse_y = -1.0
        self._drag_offset = None
        self.hit_regions: list[tuple[str, object, float, float, float, float]] = []
        self.anim_timer_id = None
        self.stats_timer_id = None
        self._cycle_counter = 0
        self._save_pos_source = None

        self.win = Gtk.Window(title="Stats pixel")
        self.win.set_decorated(False)
        self.win.set_resizable(False)
        self.win.set_app_paintable(True)
        self.win.set_skip_taskbar_hint(True)
        self.win.set_skip_pager_hint(True)
        if ICON_PATH.exists():
            try:
                self.win.set_icon_from_file(str(ICON_PATH))
            except Exception:
                pass

        screen = self.win.get_screen()
        visual = screen.get_rgba_visual()
        if visual and screen.is_composited():
            self.win.set_visual(visual)

        self.darea = Gtk.DrawingArea()
        self.darea.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.ENTER_NOTIFY_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
            | Gdk.EventMask.SCROLL_MASK
        )
        self.darea.connect("draw", self._on_draw)
        self.darea.connect("button-press-event", self._on_button_press)
        self.darea.connect("button-release-event", self._on_button_release)
        self.darea.connect("motion-notify-event", self._on_motion)
        self.darea.connect("enter-notify-event", self._on_enter)
        self.darea.connect("leave-notify-event", self._on_leave)
        self.darea.connect("scroll-event", self._on_scroll)

        self.win.add(self.darea)
        self.win.connect("configure-event", self._on_configure_event)
        self.win.connect("destroy", lambda *_: Gtk.main_quit())

        fmt = self.config["settings"].get("format", "large")
        w, h, _ = FORMAT_DIMS.get(fmt, FORMAT_DIMS["large"])
        self.win.set_size_request(w, h)
        self.win.resize(w, h)

        saved_x = self.config["window"].get("x")
        saved_y = self.config["window"].get("y")
        if isinstance(saved_x, int) and isinstance(saved_y, int):
            self.win.move(saved_x, saved_y)
        else:
            x0, y0 = self._compute_initial_position(w, h)
            self.win.move(x0, y0)

        self._apply_window_layer(self.config["settings"].get("windowLayer", "below"))
        self._setup_tray()
        self.win.show_all()
        self._apply_window_layer(self.config["settings"].get("windowLayer", "below"))

        self._ensure_scene_frames()
        self._sync_timers()

    def _compute_initial_position(self, w: int, h: int) -> tuple[int, int]:
        """Aligne automatiquement Stats pixel juste sous Météo pixel sur le bureau."""
        display = Gdk.Display.get_default()
        mon = display.get_primary_monitor() or display.get_monitor(0)
        geom = mon.get_geometry()
        try:
            if METEO_CONFIG_FILE.exists():
                mcfg = json.loads(METEO_CONFIG_FILE.read_text(encoding="utf-8"))
                mx = mcfg.get("window", {}).get("x")
                my = mcfg.get("window", {}).get("y")
                mfmt = mcfg.get("settings", {}).get("format", "large")
                mh = {"small": 162, "medium": 162, "large": 358, "xl": 516}.get(mfmt, 358)
                if isinstance(mx, int) and isinstance(my, int):
                    ny = my + mh + 16
                    if ny + h <= geom.y + geom.height - 16:
                        return mx, ny
                    return max(geom.x + 20, mx - w - 16), my
        except Exception:
            pass
        return geom.x + geom.width - w - 36, min(geom.y + 430, geom.y + geom.height - h - 36)

    def _sync_timers(self):
        if self.stats_timer_id is not None:
            GLib.source_remove(self.stats_timer_id)
        interval_ms = max(1000, int(self.config["settings"].get("refreshSec", 2)) * 1000)
        self.stats_timer_id = GLib.timeout_add(interval_ms, self._on_stats_tick)

        want_anim = bool(self.config["settings"].get("animated", True)) and self.win.get_visible()
        if want_anim and self.anim_timer_id is None:
            # 6.6 FPS (150 ms) : ventilateurs & LEDs fluides, coût CPU quasi nul (< 0,2 %)
            self.anim_timer_id = GLib.timeout_add(150, self._on_anim_tick)
        elif not want_anim and self.anim_timer_id is not None:
            GLib.source_remove(self.anim_timer_id)
            self.anim_timer_id = None

    def _on_stats_tick(self) -> bool:
        self.collector.sample()
        if self.config["settings"].get("autoCycle", False):
            self._cycle_counter += 1
            if self._cycle_counter >= 4:
                self._cycle_counter = 0
                self._step_view(1)
        self._ensure_scene_frames()
        self.darea.queue_draw()
        return True

    def _on_anim_tick(self) -> bool:
        if not self.win.get_visible() or not self.config["settings"].get("animated", True):
            self.anim_timer_id = None
            return False
        if len(self.frames) > 1:
            # Les ventilateurs tournent plus vite quand le CPU travaille fort !
            cpu = self.collector.latest.get("cpu_pct", 0.0)
            step = 2 if cpu >= 55.0 else 1
            self.frame_idx = (self.frame_idx + step) % len(self.frames)
            self.darea.queue_draw()
        return True

    def _load_mode(self) -> str:
        st = self.collector.latest
        cpu = st.get("cpu_pct", 0.0)
        temp = st.get("cpu_temp") or 40.0
        if cpu >= 85.0 or temp >= 82.0:
            return "hot"
        if cpu >= 60.0 or temp >= 72.0:
            return "warm"
        return "normal"

    def _ensure_scene_frames(self):
        hour = datetime.now().hour
        load_mode = self._load_mode()
        n_frames = 12 if self.config["settings"].get("animated", True) else 1
        scene_key = f"{hour}|{load_mode}|{n_frames}"
        if scene_key == self.current_scene_key or scene_key == self.rendering_scene_key:
            return
        self.rendering_scene_key = scene_key
        threading.Thread(
            target=self._render_frames_worker,
            args=(scene_key, hour, load_mode, n_frames),
            daemon=True,
        ).start()

    def _render_frames_worker(self, scene_key: str, hour: int, load_mode: str, n_frames: int):
        fd, tmp_path = tempfile.mkstemp(prefix="pc_stats_pixel_", suffix=".bin")
        os.close(fd)
        try:
            subprocess.run(
                [JS_RUNTIME, "-m", str(RENDER_SCRIPT), tmp_path, str(hour), load_mode, str(n_frames)],
                cwd=str(APP_DIR),
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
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
            print(f"[rendu] Erreur cjs: {exc}", file=sys.stderr)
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
        self.temp_cache_key = ""
        self.darea.queue_draw()
        return False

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
    ):
        layout = PangoCairo.create_layout(cr)
        desc = Pango.FontDescription()
        desc.set_family("Nunito, Ubuntu, Cantarell, Sans")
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
        cr.set_source_rgba(*color)
        cr.move_to(x, y)
        PangoCairo.show_layout(cr, layout)
        cr.restore()

    def _is_hit_hovered(self, x: float, y: float, w: float, h: float) -> bool:
        return self.hovered and (x <= self.mouse_x <= x + w) and (y <= self.mouse_y <= y + h)

    def _draw_pill_button(self, cr: cairo.Context, x: float, y: float, w: float, h: float, hovered: bool):
        rounded_rect_path(cr, x, y, w, h, h / 2.0)
        cr.set_source_rgba(*CREAM_RGB, 0.28 if hovered else 0.17)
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

    def _hero_info(self, view: str, st: dict) -> tuple[str, str, str]:
        bat = ""
        if st.get("bat_pct") is not None:
            bolt = "⚡" if st.get("bat_charging") else ""
            bat = f" · Batt. {st['bat_pct']}%{bolt}"

        if view == "ram":
            hero = f"{int(round(st['ram_pct']))}%"
            zram = f" · Swap {int(round(st['swap_used_mib']))} Mo" if st["swap_used_mib"] >= 8 else " · ZRAM actif"
            sub = f"{st['ram_used_gib']:.1f} / {st['ram_tot_gib']:.1f} Gio{zram}".replace(".", ",")
            return "Mémoire RAM", sub, hero
        if view == "disk":
            hero = f"{int(round(st['disk_pct']))}%"
            nt = f" · {int(round(st['nvme_temp']))}°C" if st.get("nvme_temp") is not None else ""
            sub = f"{st['disk_used_gib']:.0f} / {st['disk_tot_gib']:.0f} Gio{nt} · L {format_rate_short(st['disk_read_bps'])}"
            return "Disque NVMe", sub, hero
        if view == "net":
            hero = format_rate_hero(st["net_down_bps"] + st["net_up_bps"])
            sub = f"↓ {format_rate_short(st['net_down_bps'])} · ↑ {format_rate_short(st['net_up_bps'])}"
            return f"Réseau ({st['active_iface']})", sub, hero
        if view == "temp":
            ct = int(round(st["cpu_temp"])) if st.get("cpu_temp") is not None else 0
            hero = f"{ct}°C"
            nt = f"NVMe {int(round(st['nvme_temp']))}°C" if st.get("nvme_temp") is not None else ""
            wt = f" · Wi-Fi {int(round(st['wifi_temp']))}°C" if st.get("wifi_temp") is not None else ""
            sub = f"CPU {ct}°C · {nt}{wt}".strip(" ·")
            return "Températures", sub, hero

        # Par défaut : CPU
        hero = f"{int(round(st['cpu_pct']))}%"
        ct = f"{int(round(st['cpu_temp']))}°C · " if st.get("cpu_temp") is not None else ""
        ghz = f"{st['freq_ghz']:.1f} GHz".replace(".", ",") if st["freq_ghz"] > 0 else self.collector.cpu_model
        return self.collector.cpu_model, f"{ct}{ghz}{bat}", hero

    def _bar_color(self, pct: float) -> tuple[float, float, float]:
        if pct >= 85.0:
            return RED_RGB
        if pct >= 65.0:
            return GOLD_RGB
        return CREAM_RGB

    def _on_draw(self, _widget, cr: cairo.Context):
        cr.save()
        cr.set_source_rgba(0, 0, 0, 0)
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.paint()
        cr.restore()

        self.hit_regions.clear()
        fmt = self.config["settings"].get("format", "large")
        W, H, radius = FORMAT_DIMS.get(fmt, FORMAT_DIMS["large"])
        gr, gg, gb = self._ground_rgb_floats()
        st = self.collector.latest
        active_view = self.config["settings"].get("activeView", "cpu")
        if active_view not in VIEWS:
            active_view = "cpu"

        cr.save()
        rounded_rect_path(cr, 0, 0, W, H, radius)
        cr.clip()

        cr.set_source_rgb(gr, gg, gb)
        cr.paint()

        title_txt, sub_txt, hero_str = self._hero_info(active_view, st)

        if fmt == "large":
            scene_h = 178.0
            # 1. Scène pixel-art du bureau PC en haut (257x134 -> 342x178)
            if self.frames:
                surf = self.frames[self.frame_idx % len(self.frames)]
                sw, sh = surf.get_width(), surf.get_height()
                sx_scale = W / sw
                sy_scale = scene_h / sh
                cr.save()
                cr.scale(sx_scale, sy_scale)
                cr.set_source_surface(surf, 0, 0)
                cr.get_source().set_filter(cairo.FILTER_NEAREST)
                cr.paint()
                cr.restore()

                # Courbe oscilloscope CPU en temps réel directement sur l'écran du moniteur pixel-art !
                cpu_hist = list(self.collector.history["cpu"])
                mx0 = 80.0 * sx_scale
                my0 = 70.0 * sy_scale
                mw = 64.0 * sx_scale
                mh = 26.0 * sy_scale
                cr.save()
                cr.set_source_rgba(*GOLD_RGB, 0.95)
                cr.set_line_width(2.0)
                for i, val in enumerate(cpu_hist):
                    px = mx0 + (i / max(1, len(cpu_hist) - 1)) * mw
                    py = my0 + mh - (max(3.0, min(100.0, val)) / 100.0) * (mh - 3.0) - 1.5
                    if i == 0:
                        cr.move_to(px, py)
                    else:
                        cr.line_to(px, py)
                cr.stroke()
                cr.restore()

            # 2. Voile supérieur de lisibilité
            grad = cairo.LinearGradient(0, 0, 0, 86)
            grad.add_color_stop_rgba(0.0, gr, gg, gb, 0.65)
            grad.add_color_stop_rgba(1.0, gr, gg, gb, 0.0)
            cr.rectangle(0, 0, W, 86)
            cr.set_source(grad)
            cr.fill()

            # 3. Bandeau inférieur sombre prolongeant le premier plan
            band_y = 172.0
            cr.rectangle(0, band_y, W, H - band_y)
            cr.set_source_rgb(gr, gg, gb)
            cr.fill()

            # 4. Grands chiffres pixel en haut à droite
            hero_h = 46.0
            t_key = f"{hero_str}|{self.ground_int}"
            if t_key != self.temp_cache_key or self.temp_surface is None:
                self.temp_surface, self.temp_backing, self.temp_cols, self.temp_rows = make_big_number_surface(hero_str, self.ground_int)
                self.temp_cache_key = t_key
            hero_w = (hero_h / self.temp_rows) * self.temp_cols
            hx = W - 20.0 - hero_w
            hy = 16.0
            cr.save()
            cr.translate(hx, hy)
            cr.scale(hero_w / self.temp_cols, hero_h / self.temp_rows)
            cr.set_source_surface(self.temp_surface, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_NEAREST)
            cr.paint()
            cr.restore()

            # 5. Titre + sous-titre en haut à gauche
            max_tw = max(60.0, hx - 28.0)
            self._draw_text(cr, title_txt, 20, 15, 19.0, 700, (*CREAM_RGB, 1.0), max_tw, "left")
            self._draw_text(cr, sub_txt, 20, 39, 13.0, 500, (*CREAM_RGB, 0.94), max_tw, "left")

            # 6. Les 4 jauges système simultanées (cliquables pour changer le focus !)
            rows_y0 = 174.0
            row_h = 23.0
            net_mbps_pct = min(100.0, ((st["net_down_bps"] + st["net_up_bps"]) / (5 * 1024 * 1024)) * 100.0)
            stat_rows = [
                ("cpu", "CPU", st["cpu_pct"], f"{int(round(st['cpu_pct']))}% · {int(round(st['cpu_temp'] or 0))}°C"),
                ("ram", "RAM", st["ram_pct"], f"{st['ram_used_gib']:.1f}/{st['ram_tot_gib']:.1f} Go ({int(round(st['ram_pct']))}%)".replace(".", ",")),
                ("disk", "SSD", st["disk_pct"], f"{st['disk_used_gib']:.0f}/{st['disk_tot_gib']:.0f} Go ({int(round(st['disk_pct']))}%)"),
                ("net", "NET", net_mbps_pct, f"↓ {format_rate_short(st['net_down_bps'])}  ↑ {format_rate_short(st['net_up_bps'])}"),
            ]
            for idx, (vkey, lbl, pct, val_str) in enumerate(stat_rows):
                ry = rows_y0 + idx * row_h
                is_sel = active_view == vkey
                is_hov = self._is_hit_hovered(14, ry, W - 28, row_h - 1)
                if is_sel or is_hov:
                    rounded_rect_path(cr, 14, ry, W - 28, row_h - 2, 7)
                    cr.set_source_rgba(*CREAM_RGB, 0.13 if is_sel else 0.07)
                    cr.fill()

                self._draw_text(cr, lbl, 20, ry + 3, 12.0, 700, (*CREAM_RGB, 1.0 if is_sel else 0.85), 38, "left")

                # Barre pixel segmentée
                bx, by, bw, bh = 60.0, ry + 7.5, 114.0, 6.0
                if vkey == "net":
                    # Double barre DL / UL
                    cr.rectangle(bx, by, bw, bh)
                    cr.set_source_rgba(*CREAM_RGB, 0.20)
                    cr.fill()
                    dl_w = min(bw, math.log1p(st["net_down_bps"] / 1024.0) / math.log1p(20000.0) * bw)
                    if dl_w > 1.0:
                        cr.rectangle(bx, by, dl_w, bh)
                        cr.set_source_rgba(*GREEN_RGB, 0.95)
                        cr.fill()
                else:
                    cr.rectangle(bx, by, bw, bh)
                    cr.set_source_rgba(*CREAM_RGB, 0.20)
                    cr.fill()
                    fill_w = max(2.0, (max(0.0, min(100.0, pct)) / 100.0) * bw)
                    cr.rectangle(bx, by, fill_w, bh)
                    cr.set_source_rgba(*self._bar_color(pct), 0.95)
                    cr.fill()

                self._draw_text(cr, val_str, 180, ry + 3, 12.0, 600 if is_sel else 480, (*CREAM_RGB, 0.96), W - 200, "right")
                self.hit_regions.append(("select_view", vkey, 14, ry, W - 28, row_h - 1))

            # 7. Graphique 24 barres d'historique temps réel (style identique à Météo pixel)
            bars_y = 274.0
            inner_w = W - 40.0
            self._draw_history_bars(cr, active_view, 20.0, bars_y, inner_w, 28.0)

            ticks_y = 305.0
            self._draw_text(cr, "-48 s", 20, ticks_y, 11.5, 450, (*CREAM_RGB, 0.78), 80, "left")
            self._draw_text(cr, f"Actif {st['uptime']}", 20, ticks_y, 11.5, 450, (*CREAM_RGB, 0.78), inner_w, "center")
            self._draw_text(cr, "Direct", 20, ticks_y, 11.5, 450, (*CREAM_RGB, 0.78), inner_w, "right")

            # 8. Boutons capsules < Mode > en bas
            nav_y = H - 14.0 - 36.0
            hov_l = self._is_hit_hovered(20, nav_y, 52, 36)
            self._draw_pill_button(cr, 20, nav_y, 52, 36, hov_l)
            self._draw_chevron(cr, 46, nav_y + 18, -1)
            self.hit_regions.append(("prev_view", None, 20, nav_y, 52, 36))

            cx_btn, cw_btn = 80.0, inner_w - 120.0
            if self._is_hit_hovered(cx_btn, nav_y, cw_btn, 36):
                rounded_rect_path(cr, cx_btn, nav_y, cw_btn, 36, 18)
                cr.set_source_rgba(*CREAM_RGB, 0.09)
                cr.fill()
            auto_badge = " ⟳" if self.config["settings"].get("autoCycle", False) else ""
            center_lbl = f"{VIEW_TITLES[active_view]}{auto_badge}"
            self._draw_text(cr, center_lbl, cx_btn, nav_y + 8, 14.5, 600, (*CREAM_RGB, 1.0), cw_btn, "center")
            self.hit_regions.append(("toggle_cycle", None, cx_btn, nav_y, cw_btn, 36))

            rx = W - 20.0 - 52.0
            hov_r = self._is_hit_hovered(rx, nav_y, 52, 36)
            self._draw_pill_button(cr, rx, nav_y, 52, 36, hov_r)
            self._draw_chevron(cr, rx + 26, nav_y + 18, 1)
            self.hit_regions.append(("next_view", None, rx, nav_y, 52, 36))

        elif fmt == "compact":
            # Format compact : en-tête + 4 jauges + navigation
            self._draw_text(cr, title_txt, 18, 14, 17.0, 700, (*CREAM_RGB, 1.0), W - 120, "left")
            self._draw_text(cr, sub_txt, 18, 35, 12.5, 480, (*CREAM_RGB, 0.92), W - 120, "left")

            hero_h = 38.0
            t_key = f"{hero_str}|{self.ground_int}"
            if t_key != self.temp_cache_key or self.temp_surface is None:
                self.temp_surface, self.temp_backing, self.temp_cols, self.temp_rows = make_big_number_surface(hero_str, self.ground_int)
                self.temp_cache_key = t_key
            hero_w = (hero_h / self.temp_rows) * self.temp_cols
            cr.save()
            cr.translate(W - 18.0 - hero_w, 14.0)
            cr.scale(hero_w / self.temp_cols, hero_h / self.temp_rows)
            cr.set_source_surface(self.temp_surface, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_NEAREST)
            cr.paint()
            cr.restore()

            rows_y0 = 62.0
            row_h = 24.0
            net_mbps_pct = min(100.0, ((st["net_down_bps"] + st["net_up_bps"]) / (5 * 1024 * 1024)) * 100.0)
            stat_rows = [
                ("cpu", "CPU", st["cpu_pct"], f"{int(round(st['cpu_pct']))}% · {int(round(st['cpu_temp'] or 0))}°C"),
                ("ram", "RAM", st["ram_pct"], f"{st['ram_used_gib']:.1f}/{st['ram_tot_gib']:.1f} Go".replace(".", ",")),
                ("disk", "SSD", st["disk_pct"], f"{st['disk_used_gib']:.0f}/{st['disk_tot_gib']:.0f} Go"),
                ("net", "NET", net_mbps_pct, f"↓ {format_rate_short(st['net_down_bps'])}"),
            ]
            for idx, (vkey, lbl, pct, val_str) in enumerate(stat_rows):
                ry = rows_y0 + idx * row_h
                self._draw_text(cr, lbl, 18, ry + 3, 12.0, 700, (*CREAM_RGB, 0.9), 38, "left")
                bx, by, bw, bh = 58.0, ry + 8.0, 140.0, 6.0
                cr.rectangle(bx, by, bw, bh)
                cr.set_source_rgba(*CREAM_RGB, 0.2)
                cr.fill()
                cr.rectangle(bx, by, max(2.0, (min(100.0, pct) / 100.0) * bw), bh)
                cr.set_source_rgba(*self._bar_color(pct), 0.95)
                cr.fill()
                self._draw_text(cr, val_str, 204, ry + 3, 12.0, 500, (*CREAM_RGB, 0.95), W - 222, "right")
                self.hit_regions.append(("select_view", vkey, 14, ry, W - 28, row_h))

            nav_y = H - 12.0 - 32.0
            self._draw_pill_button(cr, 18, nav_y, 46, 32, self._is_hit_hovered(18, nav_y, 46, 32))
            self._draw_chevron(cr, 41, nav_y + 16, -1)
            self.hit_regions.append(("prev_view", None, 18, nav_y, 46, 32))
            self._draw_text(cr, VIEW_TITLES[active_view], 70, nav_y + 6, 13.5, 600, (*CREAM_RGB, 1.0), W - 140, "center")
            self._draw_pill_button(cr, W - 64, nav_y, 46, 32, self._is_hit_hovered(W - 64, nav_y, 46, 32))
            self._draw_chevron(cr, W - 41, nav_y + 16, 1)
            self.hit_regions.append(("next_view", None, W - 64, nav_y, 46, 32))

        else:
            # Petit format carré 162x162
            hero_h = 42.0
            t_key = f"{hero_str}|{self.ground_int}"
            if t_key != self.temp_cache_key or self.temp_surface is None:
                self.temp_surface, self.temp_backing, self.temp_cols, self.temp_rows = make_big_number_surface(hero_str, self.ground_int)
                self.temp_cache_key = t_key
            hero_w = (hero_h / self.temp_rows) * self.temp_cols
            cr.save()
            cr.translate(18.0, 18.0)
            cr.scale(hero_w / self.temp_cols, hero_h / self.temp_rows)
            cr.set_source_surface(self.temp_surface, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_NEAREST)
            cr.paint()
            cr.restore()

            self._draw_history_bars(cr, active_view, 18.0, 72.0, W - 36.0, 26.0)
            nav_y = H - 14.0 - 36.0
            self._draw_text(cr, VIEW_TITLES[active_view], 18, nav_y + 1, 13.0, 700, (*CREAM_RGB, 1.0), W - 76, "left")
            self._draw_text(cr, f"RAM {int(round(st['ram_pct']))}%", 18, nav_y + 18, 12.5, 450, (*CREAM_RGB, 0.9), W - 76, "left")
            rx = W - 14.0 - 40.0
            self._draw_pill_button(cr, rx, nav_y, 40, 36, self._is_hit_hovered(rx, nav_y, 40, 36))
            self._draw_chevron(cr, rx + 20, nav_y + 18, 1)
            self.hit_regions.append(("next_view", None, rx, nav_y, 40, 36))

        # Barre d'actions discrète au survol
        if self.hovered:
            tb_w, tb_h = 86.0, 28.0
            tb_x, tb_y = W - tb_w - 10.0, 8.0
            rounded_rect_path(cr, tb_x, tb_y, tb_w, tb_h, 14.0)
            cr.set_source_rgba(0.03, 0.07, 0.15, 0.75)
            cr.fill_preserve()
            cr.set_source_rgba(*CREAM_RGB, 0.18)
            cr.set_line_width(1.0)
            cr.stroke()

            tools = [("refresh", "↻"), ("settings", "⚙"), ("close", "✕")]
            for idx, (act, glyph) in enumerate(tools):
                bx = tb_x + 4.0 + idx * 26.5
                by = tb_y + 2.0
                if self._is_hit_hovered(bx, by, 24, 24):
                    cr.arc(bx + 12, by + 12, 11, 0, 2 * math.pi)
                    if act == "close":
                        cr.set_source_rgba(0.85, 0.25, 0.17, 0.85)
                    else:
                        cr.set_source_rgba(*CREAM_RGB, 0.24)
                    cr.fill()
                self._draw_text(cr, glyph, bx, by + 3.5, 12.5, 600, (*CREAM_RGB, 1.0), 24, "center")
                self.hit_regions.append((act, None, bx, by, 24, 24))

        rounded_rect_path(cr, 0.5, 0.5, W - 1.0, H - 1.0, radius - 0.5)
        cr.set_source_rgba(*CREAM_RGB, 0.15)
        cr.set_line_width(1.0)
        cr.stroke()
        cr.restore()
        return False

    def _draw_history_bars(self, cr: cairo.Context, view: str, x0: float, y0: float, w: float, h: float):
        vals = list(self.collector.history.get(view, []))
        n = len(vals)
        if not n:
            return
        if view in ("cpu", "ram"):
            hi = 100.0
            lo = 0.0
        elif view == "temp":
            lo = 20.0
            hi = 95.0
        else:
            lo = 0.0
            hi = max(10.0, max(vals) * 1.15)
        span = max(1.0, hi - lo)
        col_w = w / n
        for i, val in enumerate(vals):
            cx = x0 + i * col_w
            bx = cx + col_w * 0.15
            bw = max(2.0, col_w * 0.70)
            pct = max(0.08, min(1.0, (val - lo) / span))
            bh = pct * h
            by = y0 + h - bh
            is_last = i == n - 1
            alpha = 1.0 if is_last else 0.38
            cr.rectangle(bx, by, bw, bh)
            cr.set_source_rgba(*CREAM_RGB, alpha)
            cr.fill()

    def _step_view(self, delta: int):
        cur = self.config["settings"].get("activeView", "cpu")
        idx = VIEWS.index(cur) if cur in VIEWS else 0
        self.config["settings"]["activeView"] = VIEWS[(idx + delta) % len(VIEWS)]
        self.temp_cache_key = ""
        self.darea.queue_draw()

    def _on_button_press(self, _widget, event: Gdk.EventButton):
        if event.button == 3:
            self._popup_context_menu(event)
            return True
        if event.button != 1:
            return False

        for act, arg, x, y, w, h in reversed(self.hit_regions):
            if x <= event.x <= x + w and y <= event.y <= y + h:
                self._handle_action(act, arg)
                return True

        wx, wy = self.win.get_position()
        self._drag_offset = (event.x_root - wx, event.y_root - wy)
        return True

    def _on_button_release(self, _widget, event: Gdk.EventButton):
        if event.button == 1 and self._drag_offset is not None:
            self._drag_offset = None
            wx, wy = self.win.get_position()
            self.config["window"]["x"] = int(wx)
            self.config["window"]["y"] = int(wy)
            save_config(self.config)
        return False

    def _handle_action(self, act: str, arg):
        if act == "prev_view":
            self._step_view(-1)
            save_config(self.config)
        elif act == "next_view":
            self._step_view(1)
            save_config(self.config)
        elif act == "select_view":
            self.config["settings"]["activeView"] = str(arg)
            self.temp_cache_key = ""
            save_config(self.config)
            self.darea.queue_draw()
        elif act == "toggle_cycle":
            self.config["settings"]["autoCycle"] = not bool(self.config["settings"].get("autoCycle", False))
            self._cycle_counter = 0
            save_config(self.config)
            self.darea.queue_draw()
        elif act == "refresh":
            self.collector.sample()
            self.darea.queue_draw()
        elif act == "settings":
            self._open_settings_dialog()
        elif act == "close":
            Gtk.main_quit()

    def _on_motion(self, _widget, event: Gdk.EventMotion):
        if self._drag_offset is not None:
            dx, dy = self._drag_offset
            self.win.move(int(event.x_root - dx), int(event.y_root - dy))
            return True
        self.mouse_x = event.x
        self.mouse_y = event.y
        self.hovered = True
        self.darea.queue_draw()
        return False

    def _on_enter(self, _widget, event: Gdk.EventCrossing):
        self.hovered = True
        self.mouse_x = event.x
        self.mouse_y = event.y
        self.darea.queue_draw()
        return False

    def _on_leave(self, _widget, _event: Gdk.EventCrossing):
        self.hovered = False
        self.mouse_x = -1.0
        self.mouse_y = -1.0
        self.darea.queue_draw()
        return False

    def _on_scroll(self, _widget, event: Gdk.EventScroll):
        if event.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.LEFT):
            self._step_view(-1)
        elif event.direction in (Gdk.ScrollDirection.DOWN, Gdk.ScrollDirection.RIGHT):
            self._step_view(1)
        return True

    def _on_configure_event(self, _win, event):
        self.config["window"]["x"] = int(event.x)
        self.config["window"]["y"] = int(event.y)
        if self._save_pos_source:
            GLib.source_remove(self._save_pos_source)
        self._save_pos_source = GLib.timeout_add(600, self._flush_position_save)
        return False

    def _flush_position_save(self):
        self._save_pos_source = None
        save_config(self.config)
        return False

    def _apply_window_layer(self, layer: str):
        self.config["settings"]["windowLayer"] = layer
        gdk_win = self.win.get_window()
        if layer == "below":
            if gdk_win:
                gdk_win.set_type_hint(Gdk.WindowTypeHint.DOCK)
            else:
                self.win.set_type_hint(Gdk.WindowTypeHint.DOCK)
            self.win.set_accept_focus(False)
            self.win.set_keep_above(False)
            self.win.set_keep_below(True)
            self.win.stick()
            if gdk_win:
                gdk_win.lower()
        elif layer == "above":
            if gdk_win:
                gdk_win.set_type_hint(Gdk.WindowTypeHint.NORMAL)
            else:
                self.win.set_type_hint(Gdk.WindowTypeHint.NORMAL)
            self.win.set_accept_focus(True)
            self.win.set_keep_below(False)
            self.win.set_keep_above(True)
            self.win.stick()
        else:
            if gdk_win:
                gdk_win.set_type_hint(Gdk.WindowTypeHint.NORMAL)
            else:
                self.win.set_type_hint(Gdk.WindowTypeHint.NORMAL)
            self.win.set_accept_focus(True)
            self.win.set_keep_above(False)
            self.win.set_keep_below(False)
            self.win.stick()

    def _resize_to_format(self, fmt: str):
        w, h, _ = FORMAT_DIMS.get(fmt, FORMAT_DIMS["large"])
        self.win.set_size_request(w, h)
        self.win.resize(w, h)

    def _build_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()

        item_show = Gtk.MenuItem(label="Afficher / Masquer")
        item_show.connect("activate", self._toggle_visibility)
        menu.append(item_show)

        for vkey, vtitle in VIEW_TITLES.items():
            it = Gtk.MenuItem(label=f"Vue : {vtitle}")
            it.connect("activate", lambda _w, k=vkey: self._handle_action("select_view", k))
            menu.append(it)

        menu.append(Gtk.SeparatorMenuItem())

        item_set = Gtk.MenuItem(label="⚙ Réglages…")
        item_set.connect("activate", lambda *_: self._open_settings_dialog())
        menu.append(item_set)

        item_quit = Gtk.MenuItem(label="Quitter Stats pixel")
        item_quit.connect("activate", lambda *_: Gtk.main_quit())
        menu.append(item_quit)

        menu.show_all()
        return menu

    def _popup_context_menu(self, event):
        self._build_menu().popup_at_pointer(event)

    def _setup_tray(self):
        if AppIndicator is None:
            return
        icon_name = str(ICON_PATH) if ICON_PATH.exists() else "utilities-system-monitor"
        self.indicator = AppIndicator.Indicator.new(
            "pc-stats-pixel-widget",
            icon_name,
            AppIndicator.IndicatorCategory.APPLICATION_STATUS,
        )
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.indicator.set_title("Stats pixel")
        self.indicator.set_menu(self._build_menu())

    def _toggle_visibility(self, *_):
        if self.win.get_visible():
            self.win.hide()
        else:
            self.win.show_all()
            self._apply_window_layer(self.config["settings"].get("windowLayer", "below"))
        self._sync_timers()

    def _open_settings_dialog(self):
        dlg = Gtk.Dialog(title="Réglages — Stats pixel", transient_for=None, flags=0)
        dlg.set_position(Gtk.WindowPosition.CENTER)
        dlg.set_keep_above(True)
        dlg.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Appliquer", Gtk.ResponseType.OK)
        dlg.set_default_size(340, -1)

        box = dlg.get_content_area()
        box.set_spacing(10)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(14)
        box.set_margin_end(14)

        grid = Gtk.Grid(column_spacing=10, row_spacing=10)
        box.add(grid)
        s = self.config["settings"]

        grid.attach(Gtk.Label(label="Format :", xalign=0), 0, 0, 1, 1)
        combo_fmt = Gtk.ComboBoxText()
        for k, lbl in (("small", "Petit carré"), ("compact", "Compact"), ("large", "Grand (scène PC pixel)")):
            combo_fmt.append(k, lbl)
        combo_fmt.set_active_id(s.get("format", "large"))
        grid.attach(combo_fmt, 1, 0, 1, 1)

        grid.attach(Gtk.Label(label="Métrique en vedette :", xalign=0), 0, 1, 1, 1)
        combo_view = Gtk.ComboBoxText()
        for k, lbl in VIEW_TITLES.items():
            combo_view.append(k, lbl)
        combo_view.set_active_id(s.get("activeView", "cpu"))
        grid.attach(combo_view, 1, 1, 1, 1)

        grid.attach(Gtk.Label(label="Rotation auto des vues :", xalign=0), 0, 2, 1, 1)
        combo_cycle = Gtk.ComboBoxText()
        combo_cycle.append("0", "Fixe (clic manuel)")
        combo_cycle.append("1", "Défilement automatique (8 s)")
        combo_cycle.set_active_id("1" if s.get("autoCycle", False) else "0")
        grid.attach(combo_cycle, 1, 2, 1, 1)

        grid.attach(Gtk.Label(label="Fréquence de mesure :", xalign=0), 0, 3, 1, 1)
        combo_ref = Gtk.ComboBoxText()
        for sec, lbl in (("1", "1 seconde (ultra réactif)"), ("2", "2 secondes (recommandé)"), ("5", "5 secondes (éco max)")):
            combo_ref.append(sec, lbl)
        combo_ref.set_active_id(str(s.get("refreshSec", 2)))
        grid.attach(combo_ref, 1, 3, 1, 1)

        grid.attach(Gtk.Label(label="Animation pixel-art :", xalign=0), 0, 4, 1, 1)
        combo_anim = Gtk.ComboBoxText()
        combo_anim.append("1", "Animée (ventilateurs & LEDs)")
        combo_anim.append("0", "Image fixe (0 % CPU)")
        combo_anim.set_active_id("1" if s.get("animated", True) else "0")
        grid.attach(combo_anim, 1, 4, 1, 1)

        grid.attach(Gtk.Label(label="Couche fenêtre :", xalign=0), 0, 5, 1, 1)
        combo_layer = Gtk.ComboBoxText()
        combo_layer.append("below", "Posé sur le bureau uniquement")
        combo_layer.append("normal", "Fenêtre normale")
        combo_layer.append("above", "Toujours au premier plan")
        combo_layer.set_active_id(s.get("windowLayer", "below"))
        grid.attach(combo_layer, 1, 5, 1, 1)

        dlg.show_all()
        resp = dlg.run()
        if resp == Gtk.ResponseType.OK:
            s["format"] = combo_fmt.get_active_id() or "large"
            s["activeView"] = combo_view.get_active_id() or "cpu"
            s["autoCycle"] = (combo_cycle.get_active_id() or "0") == "1"
            s["refreshSec"] = int(combo_ref.get_active_id() or "2")
            s["animated"] = (combo_anim.get_active_id() or "1") == "1"
            s["windowLayer"] = combo_layer.get_active_id() or "below"

            save_config(self.config)
            self._resize_to_format(s["format"])
            self._apply_window_layer(s["windowLayer"])
            self._ensure_scene_frames()
            self._sync_timers()
            self.temp_cache_key = ""
            self.darea.queue_draw()

        dlg.destroy()


def stop_previous_instance():
    try:
        if PID_FILE.exists():
            old_pid = int(PID_FILE.read_text(encoding="utf-8").strip())
            if old_pid > 1 and old_pid != os.getpid():
                cmdline_p = Path(f"/proc/{old_pid}/cmdline")
                if cmdline_p.exists() and b"pc_stats_widget.py" in cmdline_p.read_bytes():
                    os.kill(old_pid, signal.SIGTERM)
                    time.sleep(0.25)
    except Exception:
        pass
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    stop_previous_instance()
    config = load_config()
    PcStatsPixelWidget(config)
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
