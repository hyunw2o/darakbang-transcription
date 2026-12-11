#!/usr/bin/env bash
# One-time setup for a fresh Oracle Cloud Ubuntu 22.04/24.04 VM (ARM Ampere A1 or x86).
# Run as the default "ubuntu" user:
#   curl -fsSL https://raw.githubusercontent.com/hyunw2o/darakbang-transcription/main/deploy/oracle/setup.sh -o setup.sh
#   less setup.sh   # read it first
#   bash setup.sh
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/hyunw2o/darakbang-transcription.git}"
APP_DIR="${APP_DIR:-$HOME/darakbang-transcription}"
SWAP_SIZE="${SWAP_SIZE:-4G}"

log() { printf '\n==> %s\n' "$*"; }

log "Updating packages"
sudo apt-get update -y
sudo DEBIAN_FRONTEND=noninteractive apt-get upgrade -y
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y ca-certificates curl git unattended-upgrades netfilter-persistent iptables-persistent

log "Enabling automatic security updates"
sudo dpkg-reconfigure -f noninteractive unattended-upgrades

log "Installing Docker"
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sudo sh
fi
sudo usermod -aG docker "$USER"
sudo systemctl enable --now docker

log "Opening ports 80/443 in the VM firewall"
# Oracle's Ubuntu images ship iptables rules that REJECT everything except SSH.
# (The VCN Security List must ALSO allow 80/443 - see docs/oracle-migration.md.)
for port in 80 443; do
  if ! sudo iptables -C INPUT -p tcp --dport "$port" -j ACCEPT 2>/dev/null; then
    sudo iptables -I INPUT 5 -p tcp --dport "$port" -m state --state NEW -j ACCEPT
  fi
done
if ! sudo iptables -C INPUT -p udp --dport 443 -j ACCEPT 2>/dev/null; then
  sudo iptables -I INPUT 5 -p udp --dport 443 -j ACCEPT
fi
sudo netfilter-persistent save

log "Adding ${SWAP_SIZE} swap (protects against OOM during docker builds)"
if ! swapon --show | grep -q /swapfile; then
  sudo fallocate -l "$SWAP_SIZE" /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

log "Cloning the repository"
if [ ! -d "$APP_DIR/.git" ]; then
  git clone "$REPO_URL" "$APP_DIR"
else
  git -C "$APP_DIR" pull --ff-only
fi

ENV_FILE="$APP_DIR/deploy/oracle/.env"
if [ ! -f "$ENV_FILE" ]; then
  cp "$APP_DIR/deploy/oracle/.env.example" "$ENV_FILE"
  chmod 600 "$ENV_FILE"
fi

log "Installing auto-deploy timer (pulls main every 5 minutes, rebuilds on change)"
sudo tee /etc/systemd/system/mallog24-deploy.service >/dev/null <<EOF
[Unit]
Description=mallog24 backend auto-deploy
After=network-online.target docker.service
Wants=network-online.target

[Service]
Type=oneshot
User=$USER
WorkingDirectory=$APP_DIR
ExecStart=/usr/bin/env bash $APP_DIR/deploy/oracle/deploy.sh
EOF
sudo tee /etc/systemd/system/mallog24-deploy.timer >/dev/null <<'EOF'
[Unit]
Description=Run mallog24 backend auto-deploy every 5 minutes

[Timer]
OnBootSec=2min
OnUnitActiveSec=5min
Persistent=true

[Install]
WantedBy=timers.target
EOF
sudo systemctl daemon-reload
# Enabled later, after .env is filled in and the first manual deploy succeeds:
#   sudo systemctl enable --now mallog24-deploy.timer

cat <<EOF

Setup finished. Next steps:
  1. Log out and back in (so the docker group applies).
  2. Fill in secrets:   nano $ENV_FILE
  3. First deploy:      bash $APP_DIR/deploy/oracle/deploy.sh --force
  4. Check:             curl -s https://\$(grep ^API_DOMAIN $ENV_FILE | cut -d= -f2 | cut -d, -f1)/health
  5. Auto-deploy:       sudo systemctl enable --now mallog24-deploy.timer
EOF
