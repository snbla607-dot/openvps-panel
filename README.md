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

## Important deployment notes
This is a functional MVP/starter, not a hardened commercial hosting platform. Before offering public paid hosting:
1. Put the panel and every node behind HTTPS; preferably use a private WireGuard network between panel and nodes.
2. Use unique high-entropy node tokens, rotate them, firewall agent ports to the panel only.
3. Review quotas, storage isolation, network/IP allocation, abuse handling, backups, billing, refund policy and monitoring.
4. KVM requires host-level virtualization support and libvirt; LXC requires host-level LXC support. Do not run the node agent inside an unprivileged container and expect it to control the outer host.
5. Test on disposable hosts first. VPS deletion is destructive.
6. The included console is a placeholder link; a production console needs a properly secured noVNC/serial proxy.
7. Paid plans are recorded as pending orders and require admin approval. No card/payment collection is implemented.

## Quick start: panel
Requirements: Ubuntu 22.04/24.04, Python 3.11+, Nginx (recommended), systemd.

```bash
sudo bash install-panel.sh
```

Open `http://SERVER_IP:8080`, create the first admin using the installer credentials printed at the end, then change the password.

For manual development:
```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8080
```

## Quick start: node
On each dedicated virtualization host:
```bash
sudo bash install-node.sh
```
The installer asks for the panel API URL and node token. It installs the agent as a systemd service on port 9090.
Register the node in Admin → Nodes using the same token and node details.

**Do not expose port 9090 publicly.** Permit it only from the panel's private IP.

## Supported host commands
- LXC: `lxc`, `lxc-create`, `lxc-start`, `lxc-stop`, `lxc-destroy`, `lxc-info`.
- KVM: `virsh`, `qemu-img`, libvirt default network/storage pool.

The node agent deliberately does not expose arbitrary shell execution.

## SSHX browser terminal\nThe node installer installs the official SSHX CLI. From a VPS card, click `sshx` to start a temporary shared terminal inside an LXC guest. The panel only permits the VPS owner or an admin to start/stop it. SSHX links are bearer access: do not post them publicly. SSHX is a third-party hosted relay and is not self-hosted by this project. See [SSHX](https://sshx.io/) and its [official repository](https://github.com/ekzhang/sshx).\n\n## API overview
- `POST /api/auth/login`
- `GET /api/me`
- `GET /api/vps`
- `POST /api/admin/users`
- `POST /api/admin/nodes`
- `POST /api/admin/plans`
- `POST /api/admin/vps`
- `POST /api/admin/orders/{id}/approve`
- `POST /api/vps/{id}/action`\n- `POST /api/vps/{id}/sshx` and `DELETE /api/vps/{id}/sshx`
- `DELETE /api/admin/vps/{id}`

## Security model
The node agent authenticates every request using a node-specific bearer token. Use HTTPS or a private encrypted network. Panel admin passwords are hashed with Argon2. Sessions are signed cookies. Change `SECRET_KEY` and `BOOTSTRAP_ADMIN_PASSWORD` immediately. Configure a firewall. Never run this on a machine containing important workloads until thoroughly tested.
