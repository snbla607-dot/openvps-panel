# OpenVPS Panel

An open-source, self-hosted VPS control panel starter with a premium dark UI, customer/admin areas, a central API, and a node agent supporting **LXC containers** and **KVM/libvirt VMs**.

**Branding:** set `BRAND_NAME` to whatever name you want. Default: `My VPS Panel`.
**License:** MIT.

## Current capabilities
- Admin bootstrap, login, user creation, node registration, plan creation, VPS inventory.
- Customer login and VPS inventory.
- Free and paid plan types (paid orders are admin-approved; no payment gateway is included).
- Create, start, stop, reboot, delete and reinstall VPS.
- Node agent with LXC and KVM/libvirt drivers.
- Agent calls use a per-node bearer token over HTTPS.
- SQLite for quick evaluation; use a private network and back up the DB for production.
- Audit log for administrative actions.

## Requirements
- Ubuntu 22.04 or 24.04.
- Git.
- Python 3.11 or newer.
- For a node: host-level LXC and/or KVM/libvirt support, depending on the virtualization type you plan to use.

## Quick installation: panel

Run these commands on the Ubuntu server that will host the web panel:

```bash
sudo apt update
sudo apt install -y git

git clone https://github.com/snbla607-dot/openvps-panel.git
cd openvps-panel

sudo bash install-panel.sh
```

The installer prints the bootstrap admin credentials. Save them securely and change the password after your first login.

Open the panel at:

```text
http://YOUR_PANEL_SERVER_IP:8080
```

Replace `YOUR_PANEL_SERVER_IP` with the panel server's IP address. Configure HTTPS with Nginx or your preferred reverse proxy before exposing the panel publicly.

## Quick installation: node

Run these commands on each dedicated virtualization host. Do not run the node installer on the panel server unless that machine is also intended to be a virtualization node.

```bash
sudo apt update
sudo apt install -y git

git clone https://github.com/snbla607-dot/openvps-panel.git
cd openvps-panel

sudo bash install-node.sh
```

The node installer asks for the panel API URL and a unique node token. After installation, register the node in **Admin → Nodes** using the same token and the node's connection details.

**Network security:** do not expose node agent port `9090` to the public internet. Allow connections only from the panel over a private network (preferably WireGuard), and use HTTPS/TLS for panel-to-node traffic.

## Manual development setup

From the cloned project directory:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8080
```

## Important deployment notes

This is a functional MVP/starter, not a hardened commercial hosting platform. Before offering public paid hosting:

1. Put the panel and every node behind HTTPS; preferably use a private WireGuard network between panel and nodes.
2. Use unique high-entropy node tokens, rotate them, and firewall agent ports to the panel only.
3. Review quotas, storage isolation, network/IP allocation, abuse handling, backups, billing, refund policy and monitoring.
4. KVM requires host-level virtualization support and libvirt; LXC requires host-level LXC support. Do not run the node agent inside an unprivileged container and expect it to control the outer host.
5. Test on disposable hosts first. VPS deletion is destructive.
6. The included console is a placeholder link; a production console needs a properly secured noVNC/serial proxy.
7. Paid plans are recorded as pending orders and require admin approval. No card/payment collection is implemented.

## Supported host commands
- LXC: `lxc`, `lxc-create`, `lxc-start`, `lxc-stop`, `lxc-destroy`, `lxc-info`.
- KVM: `virsh`, `qemu-img`, libvirt default network/storage pool.

The node agent deliberately does not expose arbitrary shell execution.

## SSHX browser terminal

The node installer installs the official SSHX CLI. From a VPS card, click **sshx** to start a temporary shared terminal inside an LXC guest. The panel only permits the VPS owner or an admin to start/stop it.

SSHX links are bearer access: anyone with the link may be able to access the live terminal. Do not post links publicly or share them with untrusted people. SSHX uses a third-party hosted relay and is not self-hosted by this project. See [SSHX](https://sshx.io/) and its [official repository](https://github.com/ekzhang/sshx).

## API overview
- `POST /api/auth/login`
- `GET /api/me`
- `GET /api/vps`
- `POST /api/admin/users`
- `POST /api/admin/nodes`
- `POST /api/admin/plans`
- `POST /api/admin/vps`
- `POST /api/admin/orders/{id}/approve`
- `POST /api/vps/{id}/action`
- `POST /api/vps/{id}/sshx` and `DELETE /api/vps/{id}/sshx`
- `DELETE /api/admin/vps/{id}`

## Security model
The node agent authenticates every request using a node-specific bearer token. Use HTTPS or a private encrypted network. Panel admin passwords are hashed with Argon2. Sessions are signed cookies. Change `SECRET_KEY` and `BOOTSTRAP_ADMIN_PASSWORD` immediately. Configure a firewall. Never run this on a machine containing important workloads until thoroughly tested.
