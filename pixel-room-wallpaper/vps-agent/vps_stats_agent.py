#!/usr/bin/env python3
"""
Mini-agent de statistiques VPS / serveur distant ultra-léger (zéro dépendance externe, stdlib Python 3).
Expose GET /stats en JSON à partir de /proc et os.statvfs.

Fonctionne avec n'importe quel type d'adresse (IP publique, LAN 192.168.x.x, WireGuard/Tailscale, domaine HTTPS) :
  - IP publique ou LAN : python3 vps_stats_agent.py --bind 0.0.0.0 --port 9107 --token MON_TOKEN_SECRET
  - IP VPN privée      : python3 vps_stats_agent.py --bind 10.x.y.z --port 9107 --token MON_TOKEN_SECRET
  - Tunnel SSH / proxy : python3 vps_stats_agent.py --bind 127.0.0.1 --port 9107 --token MON_TOKEN_SECRET
"""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
import socket
import threading
import time
import urllib.parse

IGNORED_NET_PREFIXES = ("lo", "docker", "veth", "br-", "virbr")


class VpsCollector:
    def __init__(self, disk_path: str = "/"):
        raw = [p.strip() for p in disk_path.split(",") if p.strip()] or ["/"]
        # Inclut automatiquement /mnt/data s'il s'agit d'un point de montage distinct
        if "/mnt/data" not in raw and os.path.ismount("/mnt/data"):
            raw.append("/mnt/data")
        self.disk_paths = raw
        self.hostname = socket.gethostname()
        self._lock = threading.Lock()
        self._prev_cpu = None
        self._prev_net = None
        self._prev_ts = None
        self.last_sample = {}
        self._sample_unlocked()
        time.sleep(0.15)
        self._sample_unlocked()

    def _sample_unlocked(self) -> dict:
        now = time.monotonic()
        dt = max(0.1, (now - self._prev_ts) if self._prev_ts else 1.0)

        # CPU %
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

        # Load average
        load1 = 0.0
        try:
            load1 = float(Path("/proc/loadavg").read_text().split()[0])
        except Exception:
            pass

        # RAM
        mem = {}
        try:
            for line in Path("/proc/meminfo").read_text().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    mem[k.strip()] = int(v.strip().split()[0])
        except Exception:
            pass
        mem_tot_kib = max(1, mem.get("MemTotal", 1))
        mem_avail_kib = mem.get("MemAvailable", mem.get("MemFree", 0))
        mem_used_kib = max(0, mem_tot_kib - mem_avail_kib)
        ram_pct = (mem_used_kib / mem_tot_kib) * 100.0
        ram_used_gib = mem_used_kib / (1024 * 1024)
        ram_tot_gib = mem_tot_kib / (1024 * 1024)

        # Disques (dédoublonnés par périphérique st_dev, agrégés + détail par montage)
        disks = []
        seen_devs = set()
        tot_used_b = 0
        tot_avail_b = 0
        tot_cap_b = 0
        for dpath in self.disk_paths:
            try:
                st_stat = os.stat(dpath)
                if st_stat.st_dev in seen_devs:
                    continue
                seen_devs.add(st_stat.st_dev)
                st = os.statvfs(dpath)
                tot_b = st.f_blocks * st.f_frsize
                avail_b = st.f_bavail * st.f_frsize
                used_b = max(0, tot_b - (st.f_bfree * st.f_frsize))
                d_tot = max(0.1, tot_b / (1024**3))
                d_used = used_b / (1024**3)
                d_pct = (used_b / max(1, used_b + avail_b)) * 100.0
                disks.append({
                    "path": dpath,
                    "pct": round(d_pct, 1),
                    "used_gib": round(d_used, 1),
                    "tot_gib": round(d_tot, 1),
                })
                tot_used_b += used_b
                tot_avail_b += avail_b
                tot_cap_b += tot_b
            except Exception:
                continue
        if disks:
            disk_tot_gib = max(0.1, tot_cap_b / (1024**3))
            disk_used_gib = tot_used_b / (1024**3)
            disk_pct = (tot_used_b / max(1, tot_used_b + tot_avail_b)) * 100.0
        else:
            disk_pct = 0.0
            disk_used_gib = 0.0
            disk_tot_gib = 1.0

        # Réseau (interfaces physiques / principales, hors loopback et bridges docker)
        rx_b = 0
        tx_b = 0
        try:
            for line in Path("/proc/net/dev").read_text().splitlines()[2:]:
                if ":" not in line:
                    continue
                iface, rest = line.split(":", 1)
                iface = iface.strip()
                if any(iface.startswith(p) for p in IGNORED_NET_PREFIXES):
                    continue
                cols = rest.split()
                rx_b += int(cols[0])
                tx_b += int(cols[8])
        except Exception:
            pass
        net_down_bps = 0.0
        net_up_bps = 0.0
        if self._prev_net is not None and self._prev_ts is not None:
            net_down_bps = max(0.0, (rx_b - self._prev_net[0]) / dt)
            net_up_bps = max(0.0, (tx_b - self._prev_net[1]) / dt)
        self._prev_net = (rx_b, tx_b)

        # Uptime
        uptime_str = ""
        try:
            up_sec = int(float(Path("/proc/uptime").read_text().split()[0]))
            days, rem = divmod(up_sec, 86400)
            hours, rem = divmod(rem, 3600)
            mins = rem // 60
            if days:
                uptime_str = f"{days}j {hours}h"
            elif hours:
                uptime_str = f"{hours}h {mins:02d}m"
            else:
                uptime_str = f"{mins} min"
        except Exception:
            pass

        self._prev_ts = now
        self.last_sample = {
            "hostname": self.hostname,
            "cpu_pct": round(cpu_pct, 1),
            "load1": round(load1, 2),
            "ram_pct": round(ram_pct, 1),
            "ram_used_gib": round(ram_used_gib, 2),
            "ram_tot_gib": round(ram_tot_gib, 2),
            "disk_pct": round(disk_pct, 1),
            "disk_used_gib": round(disk_used_gib, 1),
            "disk_tot_gib": round(disk_tot_gib, 1),
            "disks": disks,
            "net_down_bps": round(net_down_bps, 0),
            "net_up_bps": round(net_up_bps, 0),
            "uptime": uptime_str,
            "ts": int(time.time()),
        }
        return self.last_sample

    def snapshot(self) -> dict:
        with self._lock:
            # Évite de re-échantillonner plus d'une fois par seconde
            if self._prev_ts is not None and (time.monotonic() - self._prev_ts) < 1.0:
                return dict(self.last_sample)
            return dict(self._sample_unlocked())


def make_handler(collector: VpsCollector, token: str):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _send_json(self, code: int, payload: dict):
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _is_authorized(self) -> bool:
            if not token:
                return True
            auth = self.headers.get("Authorization", "")
            cand = ""
            if auth.lower().startswith("bearer "):
                cand = auth[7:].strip()
            if not cand:
                cand = self.headers.get("X-Auth-Token", "").strip()
            return hmac.compare_digest(cand, token)

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/health":
                self._send_json(200, {"ok": True})
                return
            if parsed.path != "/stats":
                self._send_json(404, {"error": "Not found"})
                return
            if not self._is_authorized():
                self._send_json(401, {"error": "Unauthorized"})
                return
            self._send_json(200, collector.snapshot())

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Mini API HTTP/JSON de stats VPS pour Pixel Room")
    ap.add_argument("--bind", default=os.environ.get("VPS_STATS_BIND", "0.0.0.0"), help="Adresse d'écoute : 0.0.0.0 (IP publique / LAN, défaut), IP VPN privée, ou 127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("VPS_STATS_PORT", "9107")), help="Port HTTP (défaut: 9107)")
    ap.add_argument("--token", default=os.environ.get("VPS_STATS_TOKEN", ""), help="Token optionnel (Authorization: Bearer ...)")
    ap.add_argument("--disk", default=os.environ.get("VPS_STATS_DISK", "/"), help="Point(s) de montage séparés par des virgules (ex: /,/mnt/data ; /mnt/data auto-détecté si monté)")
    args = ap.parse_args()

    collector = VpsCollector(disk_path=args.disk)
    if not args.token and args.bind not in ("127.0.0.1", "::1", "localhost"):
        print("Attention : écoute hors localhost sans --token (ajoute --token SECRET pour protéger /stats).", flush=True)
    server = ThreadingHTTPServer((args.bind, args.port), make_handler(collector, args.token))
    print(f"VPS stats agent actif sur http://{args.bind}:{args.port}/stats", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
