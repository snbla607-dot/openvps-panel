#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Run with sudo."; exit 1; }
APP_DIR=/opt/openvps-panel
apt-get update
apt-get install -y python3 python3-venv python3-pip openssl
if ! id openvps >/dev/null 2>&1; then
  useradd --system --home-dir "$APP_DIR" --shell /usr/sbin/nologin openvps
fi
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
BRAND_NAME=OpenVPS
SECRET_KEY=$SECRET
DATABASE_URL=sqlite:////opt/openvps-panel/openvps.db
BOOTSTRAP_ADMIN_EMAIL=admin@localhost
BOOTSTRAP_ADMIN_PASSWORD=$PASS
COOKIE_SECURE=false
EOF
  echo
  echo "FIRST ADMIN: admin@localhost"
  echo "TEMP PASSWORD: $PASS"
  echo "Save this password now. Change it after first login."
fi
chown -R openvps:openvps "$APP_DIR"
chmod 640 .env
cat >/etc/systemd/system/openvps-panel.service <<'EOF'
[Unit]
Description=OpenVPS Panel
After=network.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=/opt/openvps-panel
EnvironmentFile=/opt/openvps-panel/.env
ExecStart=/opt/openvps-panel/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8080
Restart=on-failure
RestartSec=4
User=openvps
Group=openvps
UMask=0077
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
ProtectSystem=strict
ReadWritePaths=/opt/openvps-panel
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now openvps-panel
echo "Panel service started."
echo "Local upstream: http://127.0.0.1:8080"
echo "Configure HTTPS at your reverse proxy before public exposure."
