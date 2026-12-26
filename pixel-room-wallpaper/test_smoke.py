#!/usr/bin/env python3
"""Tests smoke rapides (stdlib pure, zéro réseau externe) pour Pixel Room & VPS agent."""

from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vps-agent"))
sys.path.insert(0, str(ROOT.parent / "meteo-pixel-widget"))
sys.path.insert(0, str(ROOT.parent / "pc-stats-pixel-widget"))

import meteo_pixel_widget as mpw  # noqa: E402
import pixel_room_wallpaper as prw  # noqa: E402
import vps_stats_agent as vps  # noqa: E402


def test_config_and_pid_guard():
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        cfg_p = td_p / "config.json"
        mpw.atomic_save_json(cfg_p, {"settings": {"vpsToken": "secret"}})
        assert (cfg_p.stat().st_mode & 0o777) == 0o600
        assert json.loads(cfg_p.read_text(encoding="utf-8"))["settings"]["vpsToken"] == "secret"

        # Un PID actif dont cmdline ne correspond pas NE DOIT JAMAIS recevoir SIGTERM
        pid_p = td_p / "stale.pid"
        pid_p.write_text(str(os.getppid()), encoding="utf-8")
        assert mpw.safe_kill_pidfile(pid_p, "script_inexistant_xyz.py") is False


def test_vps_url_validation():
    assert prw.normalize_vps_url("") == ""
    assert prw.normalize_vps_url("100.64.0.10:9107/stats") == "http://100.64.0.10:9107/stats"
    assert prw.normalize_vps_url("https://vps.example/stats") == "https://vps.example/stats"
    for bad in ("file:///etc/passwd", "ftp://1.2.3.4/x", "http://"):
        try:
            prw.normalize_vps_url(bad)
            raise AssertionError(f"{bad} aurait dû être rejeté")
        except ValueError:
            pass


def test_vps_agent_disks_and_auth():
    c_dedup = vps.VpsCollector("/,/")
    s_dedup = c_dedup.snapshot()
    assert len(s_dedup["disks"]) == 1

    if Path("/dev/shm").exists():
        c_multi = vps.VpsCollector("/,/dev/shm")
        s_multi = c_multi.snapshot()
        assert len(s_multi["disks"]) >= 1
        assert s_multi["disk_tot_gib"] >= s_dedup["disk_tot_gib"]

    # Vérifie que ?token= en query est refusé (401) et que Bearer passe (200)
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", 0), vps.make_handler(c_dedup, "tok123"))
    except PermissionError:
        return  # Sandbox sans bind loopback
    port = srv.server_address[1]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        for bad_url in (f"http://127.0.0.1:{port}/stats", f"http://127.0.0.1:{port}/stats?token=tok123"):
            try:
                opener.open(bad_url, timeout=2.0)
                raise AssertionError("401 attendu")
            except urllib.error.HTTPError as e:
                assert e.code == 401
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/stats",
            headers={"Authorization": "Bearer tok123"},
        )
        with opener.open(req, timeout=2.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            assert "disks" in payload and "cpu_pct" in payload
    finally:
        srv.shutdown()
        srv.server_close()


def test_binary_renderer_protocol():
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tf:
        out_p = Path(tf.name)
    try:
        subprocess.run(
            [mpw.JS_RUNTIME, "-m", str(ROOT / "render_room_wallpaper.mjs"), str(out_p), "kyoto", "rain", "21", "normal", "2"],
            cwd=str(ROOT),
            check=True,
            timeout=15,
        )
        raw = out_p.read_bytes()
        w, h, count, _ground = struct.unpack_from("<IIII", raw, 0)
        assert (w, h, count) == (480, 270, 2)
        assert len(raw) == 16 + 2 * 480 * 270 * 4
    finally:
        out_p.unlink(missing_ok=True)


if __name__ == "__main__":
    test_config_and_pid_guard()
    test_vps_url_validation()
    test_vps_agent_disks_and_auth()
    test_binary_renderer_protocol()
    print("OK: tous les tests smoke sont passés.")
