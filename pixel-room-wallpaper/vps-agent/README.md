# Mini-agent VPS pour Pixel Room

Script Python 3 **sans aucune dépendance** qui expose `GET /stats` en JSON (`cpu_pct`, `load1`, `ram_pct`, `disk_pct`, `net_down_bps`, `net_up_bps`, `uptime`).

## Installation rapide sur le VPS (avec Tailscale)

1. Copie `vps_stats_agent.py` sur ton VPS :
   ```bash
   scp vps_stats_agent.py user@IP_TAILSCALE_VPS:/opt/vps_stats_agent.py
   ```
2. Sur le VPS, crée le service systemd (lié **uniquement** à l'IP Tailscale du VPS pour n'exposer aucun port sur Internet) :
   ```bash
   TS_IP=$(tailscale ip -4 | head -n1)
   TOKEN=$(openssl rand -hex 16)
   echo "URL: http://${TS_IP}:9107/stats"
   echo "TOKEN: ${TOKEN}"

   sudo tee /etc/systemd/system/vps-stats-agent.service >/dev/null <<EOF
   [Unit]
   Description=VPS Stats Agent (Pixel Room)
   After=network-online.target tailscaled.service
   Wants=network-online.target

   [Service]
   Type=simple
   ExecStart=/usr/bin/python3 /opt/vps_stats_agent.py --bind ${TS_IP} --port 9107 --token ${TOKEN}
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
3. Sur ton PC, ouvre **Réglages** dans **Pixel Room** (en bas à droite sous le bureau), puis renseigne :
   - **URL API VPS** : `http://<IP_TAILSCALE>:9107/stats`
   - **Token VPS** : le token généré ci-dessus
   - **Nom du VPS** : par exemple `VPS` ou `Prod`

## Test depuis ton PC
```bash
curl -H "Authorization: Bearer <TOKEN>" "http://<IP_TAILSCALE>:9107/stats"
```
