# Mini-agent VPS pour Pixel Room

Script Python 3 **sans aucune dépendance externe** qui expose `GET /stats` en JSON (`cpu_pct`, `load1`, `ram_pct`, `disk_pct`, `disks`, `net_down_bps`, `net_up_bps`, `uptime`).

---

## 1. Installation rapide sur le VPS (recommandé : via Tailscale)

1. Depuis ton PC, copie `vps_stats_agent.py` sur ton VPS :
   ```bash
   scp pixel-room-wallpaper/vps-agent/vps_stats_agent.py USER@IP_TAILSCALE_VPS:/tmp/vps_stats_agent.py
   ```
2. Connecte-toi en SSH sur le VPS et crée le service systemd lié **uniquement** à l'IP privée Tailscale (aucun port exposé sur Internet) :
   ```bash
   sudo mkdir -p /opt/vps-stats-agent
   sudo mv /tmp/vps_stats_agent.py /opt/vps-stats-agent/vps_stats_agent.py

   TS_IP=$(tailscale ip -4 | head -n1)
   TOKEN=$(openssl rand -hex 16)
   echo "URL à copier dans Pixel Room   : http://${TS_IP}:9107/stats"
   echo "Token à copier dans Pixel Room : ${TOKEN}"

   sudo tee /etc/systemd/system/vps-stats-agent.service >/dev/null <<EOF
   [Unit]
   Description=VPS Stats Agent (Pixel Room)
   After=network-online.target tailscaled.service
   Wants=network-online.target

   [Service]
   Type=simple
   ExecStart=/usr/bin/python3 /opt/vps-stats-agent/vps_stats_agent.py --bind ${TS_IP} --port 9107 --token ${TOKEN} --disk /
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
3. Sur ton PC, clique sur **Réglages** en bas à droite de **Pixel Room** et renseigne :
   - **Nom du VPS** : ex. `VPS` ou `Prod`
   - **URL API VPS** : `http://<IP_TAILSCALE>:9107/stats`
   - **Token VPS** : le token affiché ci-dessus

---

## 2. Surveiller plusieurs disques / points de montage

- Si un volume séparé est monté sur `/mnt/data`, l'agent le détecte et l'ajoute **automatiquement** (sans compter `/` en double).
- Pour spécifier d'autres montages (ex. `/mnt/backup`, `/srv`), passe une liste séparée par des virgules à `--disk` dans `/etc/systemd/system/vps-stats-agent.service` :
  ```text
  --disk /,/mnt/data,/mnt/backup
  ```
  Puis recharge :
  ```bash
  sudo systemctl daemon-reload && sudo systemctl restart vps-stats-agent.service
  ```

---

## 3. Tester ou retrouver son IP / Token

- Tester depuis ton PC :
  ```bash
  curl -H "Authorization: Bearer <TOKEN>" "http://<IP_TAILSCALE>:9107/stats"
  ```
- Retrouver l'URL et le token configurés sur le VPS :
  ```bash
  grep ExecStart /etc/systemd/system/vps-stats-agent.service
  ```

---

## 4. Désinstaller l'agent du VPS

Sur le VPS :
```bash
sudo systemctl disable --now vps-stats-agent.service
sudo rm -f /etc/systemd/system/vps-stats-agent.service
sudo rm -rf /opt/vps-stats-agent /opt/vps_stats_agent.py
sudo systemctl daemon-reload
```
