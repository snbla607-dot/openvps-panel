#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Run with sudo."; exit 1; }
apt-get update
apt-get install -y python3 python3-venv python3-pip nginx openssl
APP_DIR=/opt/openvps-panel
mkdir -p "$APP_DIR"
cp -a "$(dirname "$0")/." "$APP_DIR/"
cd "$APP_DIR"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
if [[ ! -f .env ]]; then
  SECRET=$(openssl rand -hex 48)
  PASS=$(openssl rand -base64 24)
  cat > .env <<EOF
BRAND_NAME=My VPS Panel
SECRET_KEY=$SECRET
DATABASE_URL=sqlite:////opt/openvps-panel/openvps.db
BOOTSTRAP_ADMIN_EMAIL=admin@localhost
BOOTSTRAP_ADMIN_PASSWORD=$PASS
COOKIE_SECURE=false
EOF
  chmod 600 .env
  echo
  echo "FIRST ADMIN: admin@localhost"
  echo "TEMP PASSWORD: $PASS"
  echo "Save this password now and change it after login."
fi
cat >/etc/systemd/system/openvps-panel.service <<EOF
[Unit]
Description=OpenVPS Panel
After=network.target
[Service]
WorkingDirectory=/opt/openvps-panel
EnvironmentFile=/opt/openvps-panel/.env
ExecStart=/opt/openvps-panel/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8080
Restart=always
User=root
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now openvps-panel
echo "Panel service started. For production, configure Nginx + HTTPS before public access."
echo "Local upstream: http://127.0.0.1:8080"
