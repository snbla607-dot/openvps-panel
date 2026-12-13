#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Run with sudo."; exit 1; }
apt-get update
apt-get install -y python3 python3-venv python3-pip lxc libvirt-daemon-system libvirt-clients qemu-utils virtinst curl openssh-client
# SSHX provides collaborative browser terminal links; it uses the hosted sshx.io relay.
curl -fsSL https://sshx.io/get | sh
NODE_DIR=/opt/openvps-node
mkdir -p "$NODE_DIR"
cp -a "$(dirname "$0")/node/." "$NODE_DIR/"
python3 -m venv "$NODE_DIR/.venv"
"$NODE_DIR/.venv/bin/pip" install -r "$NODE_DIR/requirements.txt"
read -rsp "Node agent token (generate with: openssl rand -hex 32): " TOKEN; echo
[[ ${#TOKEN} -ge 32 ]] || { echo "Token must be at least 32 characters"; exit 1; }
cat >/etc/openvps-node.env <<EOF
NODE_TOKEN=$TOKEN
KVM_IMAGE_ROOT=/var/lib/libvirt/images/templates
EOF
chmod 600 /etc/openvps-node.env
cat >/etc/systemd/system/openvps-node.service <<EOF
[Unit]
Description=OpenVPS Node Agent
After=network.target libvirtd.service
[Service]
WorkingDirectory=/opt/openvps-node
EnvironmentFile=/etc/openvps-node.env
Environment=PATH=/root/.local/bin:/root/.cargo/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/opt/openvps-node/.venv/bin/uvicorn agent:app --host 0.0.0.0 --port 9090
Restart=always
User=root
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now openvps-node
echo "Node agent installed on port 9090."
echo "Firewall this port to the panel's private IP only. Do not expose it to the public internet."
