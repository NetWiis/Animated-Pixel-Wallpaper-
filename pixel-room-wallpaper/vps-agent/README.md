# Mini-agent VPS / Serveur distant (`vps_stats_agent.py`)

Le fichier [`vps_stats_agent.py`](vps_stats_agent.py) est un script Python 3 **autonome et sans aucune dépendance externe** qui expose `GET /stats` en JSON (`cpu_pct`, `load1`, `ram_pct`, `disk_pct`, `disks`, `net_down_bps`, `net_up_bps`, `uptime`).

Il fonctionne avec **n'importe quel type d'adresse IP ou domaine** (Tailscale **n'est pas** obligatoire) :

| Cas d'usage | Valeur `--bind` sur le serveur | URL à mettre dans Pixel Room |
| --- | --- | --- |
| **IP publique classique d'un VPS** | `0.0.0.0` (+ ouvrir le port `9107/tcp` dans le pare-feu) | `http://IP_PUBLIQUE_VPS:9107/stats` |
| **Serveur local (LAN / Raspberry Pi / NAS)** | `0.0.0.0` ou `192.168.x.x` | `http://192.168.x.x:9107/stats` |
| **Derrière un reverse-proxy HTTPS (Nginx / Caddy)** | `127.0.0.1` | `https://stats.mondomaine.com/stats` |
| **VPN privé (WireGuard, Tailscale, ZeroTier…)** | IP VPN du serveur (ex. `10.x.y.z` ou `100.x.y.z`) | `http://IP_VPN:9107/stats` |
| **Tunnel SSH (zéro port ouvert)** | `127.0.0.1` (+ `ssh -N -L 9107:127.0.0.1:9107 user@IP`) | `http://127.0.0.1:9107/stats` |

---

## 1. Installation rapide sur le serveur (systemd)

1. Depuis ton PC, copie `vps_stats_agent.py` sur ton serveur (avec son IP publique, LAN ou VPN) :
   ```bash
   scp pixel-room-wallpaper/vps-agent/vps_stats_agent.py USER@IP_SERVEUR:/tmp/vps_stats_agent.py
   ```
2. En SSH sur le serveur, installe et démarre le service :
   ```bash
   sudo mkdir -p /opt/vps-stats-agent
   sudo mv /tmp/vps_stats_agent.py /opt/vps-stats-agent/vps_stats_agent.py

   # 0.0.0.0 écoute sur toutes les interfaces (IP publique / LAN / VPN).
   # Tu peux remplacer par une IP précise (ex: IP WireGuard/Tailscale ou 127.0.0.1) si tu veux restreindre.
   BIND_IP="0.0.0.0"
   TOKEN=$(openssl rand -hex 16)
   SERVER_IP=$(hostname -I | awk '{print $1}')

   echo "URL à copier dans Pixel Room   : http://${SERVER_IP}:9107/stats"
   echo "Token à copier dans Pixel Room : ${TOKEN}"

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
3. **Si tu passes par l'IP publique du VPS**, autorise le port `9107/tcp` dans ton pare-feu (et éventuellement dans le panneau réseau de ton hébergeur OVH / Hetzner / Scaleway / AWS) :
   ```bash
   # Autoriser tout le monde (protégé par le Token Bearer) :
   sudo ufw allow 9107/tcp

   # Ou restreindre uniquement à l'IP fixe de ta box internet :
   sudo ufw allow from IP_PUBLIQUE_DE_TON_PC to any port 9107 proto tcp
   ```
   *(Astuce sécurité : en HTTP simple sur Internet, le trafic n'est pas chiffré en TLS ; si tu as déjà Caddy ou Nginx sur ton VPS, fais un `reverse_proxy 127.0.0.1:9107` en HTTPS avec `--bind 127.0.0.1`.)*

4. Sur ton PC, clique sur **Réglages** en bas à droite de **Pixel Room** et renseigne :
   - **Nom du VPS** : ex. `VPS`, `NAS` ou `Prod`
   - **URL API VPS** : `http://<IP_SERVEUR>:9107/stats` (ou `https://...`)
   - **Token VPS** : le token généré ci-dessus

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
  curl -H "Authorization: Bearer <TOKEN>" "http://<IP_SERVEUR>:9107/stats"
  ```
- Retrouver la ligne de commande et le token configurés sur le serveur :
  ```bash
  grep ExecStart /etc/systemd/system/vps-stats-agent.service
  ```

---

## 4. Désinstaller l'agent du serveur

Sur le serveur :
```bash
sudo systemctl disable --now vps-stats-agent.service
sudo rm -f /etc/systemd/system/vps-stats-agent.service
sudo rm -rf /opt/vps-stats-agent /opt/vps_stats_agent.py
sudo systemctl daemon-reload
```
