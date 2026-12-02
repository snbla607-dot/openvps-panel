#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERROR: run this installer with sudo: sudo bash install-panel.sh" >&2
  exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="/opt/openvps-panel"

if [[ ! -f "${SCRIPT_DIR}/app/main.py" || ! -f "${SCRIPT_DIR}/requirements.txt" ]]; then
  echo "ERROR: application source is missing. Expected app/main.py and requirements.txt beside this script." >&2
  echo "Clone the complete repository, including the app/ directory, then retry." >&2
  exit 1
fi

if ! command -v systemctl >/dev/null 2>&1 || [[ ! -d /run/systemd/system ]]; then
  echo "ERROR: this installer requires systemd. For Codespaces/local development, follow the README manual setup instead." >&2
  exit 1
fi

apt-get update
apt-get install -y python3 python3-venv python3-pip openssl

install -d -m 0755 "${APP_DIR}"
cp -a "${SCRIPT_DIR}/app" "${SCRIPT_DIR}/requirements.txt" "${APP_DIR}/"
cd "${APP_DIR}"

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

if [[ ! -f .env ]]; then
  SECRET="$(openssl rand -hex 48)"
  PASS="$(openssl rand -base64 24)"
  cat > .env <<EOF
BRAND_NAME=OpenVPS Panel
SECRET_KEY=${SECRET}
DATABASE_URL=sqlite:////opt/openvps-panel/openvps.db
BOOTSTRAP_ADMIN_EMAIL=admin@localhost
BOOTSTRAP_ADMIN_PASSWORD=${PASS}
COOKIE_SECURE=false
EOF
  chmod 600 .env
  echo
  echo "FIRST ADMIN: admin@localhost"
  echo "TEMP PASSWORD: ${PASS}"
  echo "Save this password now. Change it after your first login."
fi

cat > /etc/systemd/system/openvps-panel.service <<'EOF'
[Unit]
Description=OpenVPS Panel
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/openvps-panel
EnvironmentFile=/opt/openvps-panel/.env
ExecStart=/opt/openvps-panel/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8080
Restart=on-failure
RestartSec=5
User=root

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now openvps-panel

echo
echo "OpenVPS Panel service started."
echo "Local upstream: http://127.0.0.1:8080"
echo "Configure a reverse proxy and HTTPS before public access."
