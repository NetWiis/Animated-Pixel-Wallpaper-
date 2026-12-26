# Remote VPS / Server Stats Agent (`vps_stats_agent.py`)

[`vps_stats_agent.py`](vps_stats_agent.py) is a **standalone, zero-dependency Python 3 script** that exposes `GET /stats` as JSON (`cpu_pct`, `load1`, `ram_pct`, `disk_pct`, `disks`, `net_down_bps`, `net_up_bps`, `uptime`).

It works over **any IP address or domain** (Tailscale is **not** required):

| Setup | `--bind` value on server | URL in Pixel Room |
| --- | --- | --- |
| **Public VPS IP** | `0.0.0.0` (+ allow `9107/tcp` in firewall) | `http://PUBLIC_VPS_IP:9107/stats` |
| **Home LAN (Raspberry Pi / NAS / Homelab)** | `0.0.0.0` or `192.168.x.x` | `http://192.168.x.x:9107/stats` |
| **Behind an HTTPS reverse proxy (Nginx / Caddy)** | `127.0.0.1` | `https://stats.example.com/stats` |
| **Private VPN (WireGuard, Tailscale, ZeroTier…)** | Server's VPN IP (e.g. `10.x.y.z` or `100.x.y.z`) | `http://VPN_IP:9107/stats` |
| **SSH tunnel (zero open ports)** | `127.0.0.1` (+ `ssh -N -L 9107:127.0.0.1:9107 user@IP`) | `http://127.0.0.1:9107/stats` |

---

## 1. Quick install on the server (systemd)

1. From your PC, copy `vps_stats_agent.py` to your server (public, LAN, or VPN IP):
   ```bash
   scp pixel-room-wallpaper/vps-agent/vps_stats_agent.py USER@SERVER_IP:/tmp/vps_stats_agent.py
   ```
2. Over SSH on the server, install and start the service:
   ```bash
   sudo mkdir -p /opt/vps-stats-agent
   sudo mv /tmp/vps_stats_agent.py /opt/vps-stats-agent/vps_stats_agent.py

   # 0.0.0.0 listens on all interfaces (public IP / LAN / VPN).
   # Replace with a specific IP (e.g. WireGuard/Tailscale IP or 127.0.0.1) to restrict access.
   BIND_IP="0.0.0.0"
   TOKEN=$(openssl rand -hex 16)
   SERVER_IP=$(hostname -I | awk '{print $1}')

   echo "URL for Pixel Room   : http://${SERVER_IP}:9107/stats"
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
3. **If using a public VPS IP**, open port `9107/tcp` in your firewall (and cloud provider security group if any):
   ```bash
   # Allow all (protected by Bearer token):
   sudo ufw allow 9107/tcp

   # Or restrict to your home IP only:
   sudo ufw allow from YOUR_HOME_IP to any port 9107 proto tcp
   ```
   *(Security note: plain HTTP is not encrypted over the public Internet; if you already run Caddy or Nginx, proxy `127.0.0.1:9107` over HTTPS and set `--bind 127.0.0.1`.)*

4. On your PC, click **Settings** in **Pixel Room** and fill in:
   - **VPS name**: e.g. `VPS`, `NAS`, or `Prod`
   - **VPS API URL**: `http://<SERVER_IP>:9107/stats` (or `https://...`)
   - **VPS token**: the token printed above

---

## 2. Monitor multiple disks / mount points

- If a separate volume is mounted at `/mnt/data`, the agent detects and includes it **automatically** (without double-counting `/`).
- For other mount points (e.g. `/mnt/backup`, `/srv`), pass a comma-separated list to `--disk` in `/etc/systemd/system/vps-stats-agent.service`:
  ```text
  --disk /,/mnt/data,/mnt/backup
  ```
  Then reload:
  ```bash
  sudo systemctl daemon-reload && sudo systemctl restart vps-stats-agent.service
  ```

---

## 3. Test or check your IP / Token

- Test from your PC:
  ```bash
  curl -H "Authorization: Bearer <TOKEN>" "http://<SERVER_IP>:9107/stats"
  ```
- Inspect the configured command line and token on the server:
  ```bash
  grep ExecStart /etc/systemd/system/vps-stats-agent.service
  ```

---

## 4. Uninstall the agent from the server

On the server:
```bash
sudo systemctl disable --now vps-stats-agent.service
sudo rm -f /etc/systemd/system/vps-stats-agent.service
sudo rm -rf /opt/vps-stats-agent /opt/vps_stats_agent.py
sudo systemctl daemon-reload
```
