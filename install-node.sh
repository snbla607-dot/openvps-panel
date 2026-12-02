#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERROR: run this installer with sudo: sudo bash install-node.sh" >&2
  exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
NODE_DIR="/opt/openvps-node"

if [[ ! -f "${SCRIPT_DIR}/node/agent.py" || ! -f "${SCRIPT_DIR}/node/requirements.txt" ]]; then
  echo "ERROR: node source is missing. Expected node/agent.py and node/requirements.txt beside this script." >&2
  exit 1
fi

if ! command -v systemctl >/dev/null 2>&1 || [[ ! -d /run/systemd/system ]]; then
  echo "ERROR: this installer requires systemd and a dedicated Ubuntu virtualization host." >&2
  exit 1
fi

apt-get update
apt-get install -y python3 python3-venv python3-pip curl

# Install LXC/KVM packages only when you intend to use those host drivers.
# SSHX is an optional third-party hosted terminal relay client.
if ! command -v sshx >/dev/null 2>&1; then
  curl -fsSL https://sshx.io/get | sh
fi

install -d -m 0755 "${NODE_DIR}"
cp -a "${SCRIPT_DIR}/node/." "${NODE_DIR}/"
python3 -m venv "${NODE_DIR}/.venv"
"${NODE_DIR}/.venv/bin/python" -m pip install --upgrade pip
"${NODE_DIR}/.venv/bin/pip" install -r "${NODE_DIR}/requirements.txt"

read -rp "Node agent token (generate with: openssl rand -hex 32): " TOKEN
if [[ "${#TOKEN}" -lt 32 ]]; then
  echo "ERROR: token must be at least 32 characters." >&2
  exit 1
fi

cat > /etc/openvps-node.env <<EOF
NODE_TOKEN=${TOKEN}
KVM_IMAGE_ROOT=/var/lib/libvirt/images/templates
EOF
chmod 600 /etc/openvps-node.env

cat > /etc/systemd/system/openvps-node.service <<'EOF'
[Unit]
Description=OpenVPS Node Agent
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/openvps-node
EnvironmentFile=/etc/openvps-node.env
Environment=PATH=/root/.local/bin:/root/.cargo/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/opt/openvps-node/.venv/bin/uvicorn agent:app --host 0.0.0.0 --port 9090
Restart=on-failure
RestartSec=5
User=root

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now openvps-node

echo
echo "Node agent installed on port 9090."
echo "Restrict port 9090 to the panel's private IP. Do not expose it publicly."
