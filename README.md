# OpenVPS Panel

An open-source, self-hosted VPS control-panel starter with a dark UI, customer/admin areas, a central API, and a node agent for **LXC containers** and **KVM/libvirt VMs**.

- **Branding:** set `BRAND_NAME` in `.env`. Default: `My VPS Panel`.
- **License:** MIT.

## Features

- Admin bootstrap and login, user creation, node registration, plan creation, and VPS inventory.
- Customer login and VPS inventory.
- Free and paid plan types. Paid orders require admin approval; no payment gateway is included.
- VPS create, start, stop, reboot, delete, and SSHX session actions.
- Node agent with LXC and KVM/libvirt drivers.
- Per-node bearer-token authentication.
- SQLite database and administrative audit log.

## Requirements

### Panel
- Ubuntu 22.04 or 24.04 for the systemd installer.
- Python 3.11 or newer.
- Git and systemd.

### Node
- A dedicated Ubuntu virtualization host.
- Python 3.11 or newer.
- Host-level LXC and/or KVM/libvirt support, depending on the virtualization type.

## Install the panel (Ubuntu 22.04/24.04)

Run on the server that will host the web panel:

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/snbla607-dot/openvps-panel.git
cd openvps-panel
sudo bash install-panel.sh
```

The installer installs Python dependencies, creates the database configuration, generates a unique session secret and bootstrap admin password, and registers the panel as a systemd service.

**Save the temporary admin password printed by the installer.** The initial email is `admin@localhost`. Change the password after your first login.

The application listens on `127.0.0.1:8080`. Put it behind Nginx, Caddy, or a Cloudflare Tunnel for browser access. Configure HTTPS before exposing it publicly. Do not assume port 8080 is publicly reachable.

Useful service commands:

```bash
sudo systemctl status openvps-panel --no-pager
sudo systemctl restart openvps-panel
sudo journalctl -u openvps-panel -n 100 --no-pager
```

## Run in GitHub Codespaces or for local development

The systemd installer is intended for a full Ubuntu server. **Do not run it in Codespaces**, where systemd is normally unavailable. Use this development setup instead:

```bash
git clone https://github.com/snbla607-dot/openvps-panel.git
cd openvps-panel

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
```

For a local-only test, start the server with:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8080
```

In Codespaces, use `0.0.0.0` so the forwarded port can reach the app:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

Then open port **8080** in the Codespaces **Ports** tab. The development credentials from the example environment are `admin@example.com` / `ChangeThis-Immediately-123!`; these are for local testing only. Set a strong password and a unique `SECRET_KEY` before any non-local use.

## Install a node agent (dedicated virtualization host)

Run on each dedicated virtualization host. Do not run the node installer on the panel server unless that server is also intended to be a virtualization node:

```bash
sudo apt update
sudo apt install -y git
git clone https://github.com/snbla607-dot/openvps-panel.git
cd openvps-panel
sudo bash install-node.sh
```

The installer asks for a node bearer token. Generate one with `openssl rand -hex 32` when prompted, or enter another random value of at least 32 characters. Register the node in **Admin → Nodes** with the same token, the node's reachable private address, and agent port `9090`.

**Never expose port 9090 to the public internet.** Allow connections only from the panel over a private network (preferably WireGuard), and use HTTPS/TLS for panel-to-node traffic.

Node service commands:

```bash
sudo systemctl status openvps-node --no-pager
sudo systemctl restart openvps-node
sudo journalctl -u openvps-node -n 100 --no-pager
```

## Important deployment and security notes

This is a functional MVP/starter, not a hardened commercial hosting platform. Before offering public paid hosting:

1. Put the panel and every node behind HTTPS; preferably use a private WireGuard network between panel and nodes.
2. Use unique high-entropy node tokens, rotate them, and firewall agent ports to the panel only.
3. Review quotas, storage isolation, network/IP allocation, abuse handling, backups, billing, refund policy, and monitoring.
4. KVM requires host-level virtualization support and libvirt. LXC requires host-level LXC support. Do not run the node agent inside an unprivileged container and expect it to control the outer host.
5. Test on disposable hosts first. VPS deletion is destructive.
6. The included console is a placeholder link; a production console needs a properly secured noVNC/serial proxy.
7. Paid plans are recorded as pending orders and require admin approval. No card/payment collection is implemented.
8. The sample development credentials are not suitable for production.

## Supported host commands

- LXC: `lxc`, `lxc-create`, `lxc-start`, `lxc-stop`, `lxc-destroy`, `lxc-info`.
- KVM: `virsh`, `qemu-img`, libvirt default network/storage pool.

The node agent deliberately does not expose arbitrary shell execution.

## SSHX browser terminal

The node installer installs the official SSHX CLI. From a VPS card, click **sshx** to start a temporary shared terminal inside an LXC guest. SSHX links are bearer access: anyone with the link may be able to access the live terminal. Do not post links publicly or share them with untrusted people. SSHX uses a third-party hosted relay and is not self-hosted by this project. See [SSHX](https://sshx.io/) and its [official repository](https://github.com/ekzhang/sshx).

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
