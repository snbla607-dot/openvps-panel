# OpenVPS Panel 0.3.0

A self-hosted control plane starter for managing LXC containers and KVM/libvirt virtual machines. Includes a customer portal, administrator tools, a node agent, Panel Studio, node health reporting, and optional SSHX/Pinggy integrations.

> **Status:** 0.3.0 is an improved MVP, not a certified production hosting platform. Review the limitations and security notes before using it with real customers or important workloads.

## Highlights

- **Panel Studio:** Edit brand name, tagline, logo mark, accent color and appearance from the admin UI.
- **Customer portal:** View owned VPS instances, available plans and order requests.
- **Admin tools:** Create users, register nodes, create plans, provision VPS instances and review orders.
- **LXC + KVM:** Host-side provisioning and lifecycle controls through a separate node agent.
- **Live node health:** Load average, memory summary and disk usage from registered nodes.
- **SSHX console:** Create and stop a temporary collaborative browser terminal for LXC guests.
- **Pinggy TCP:** Create and stop an optional TCP tunnel to an LXC guest's SSH service.
- **Audit events:** Record administrative changes.
- **GitHub-ready:** Source tree, install scripts, security notes and CI syntax checks.

## Requirements

- Ubuntu 22.04 or 24.04 recommended.
- Python 3.10+ for the panel and node agent.
- A dedicated virtualization host for the node agent.
- LXC for container workloads.
- KVM/libvirt, QEMU and a prepared cloud image for KVM workloads.
- Private network connectivity between panel and node, or another encrypted transport.

## Install the panel

From the extracted project directory:

```bash
sudo bash install-panel.sh
```

The installer creates a dedicated unprivileged `openvps` account, generates a random session secret and bootstrap password, and starts the panel with systemd.

It prints the initial login details. Save the temporary password and change it immediately from Account → Change password. The panel listens on `127.0.0.1:8080`; place it behind your HTTPS reverse proxy before public access.

For HTTPS deployments, set `COOKIE_SECURE=true` in `/opt/openvps-panel/.env`, then restart:

```bash
sudo systemctl restart openvps-panel
```

## Install a node

On each virtualization host:

```bash
sudo bash install-node.sh
```

The installer installs the node dependencies and asks for a unique bearer token. Register the same token in Admin → Nodes.

**Important:** The node agent currently listens on port 9090 on all interfaces. Firewall that port so only the panel's private address can reach it. Do not expose it to the public internet. Use HTTPS or a private encrypted network; the starter's default node transport is HTTP.

The node agent requires host-level privileges to manage LXC/libvirt. It runs as root for that reason. Do not install it inside an ordinary unprivileged guest and expect it to control the outer host.

## Using the panel

1. Sign in with the bootstrap admin account.
2. Open **Admin** to create customer accounts, register nodes and create plans.
3. Open **Panel Studio** to customize the brand and appearance.
4. Create a plan and provision a VPS for a customer.
5. Customers can sign in and manage only their own VPS records.

Free-plan requests are still administrator-reviewed. There is no payment gateway or automated billing system in this release.

## Console and tunnels

### SSHX browser console

The VPS list has a **console** action for LXC guests. It starts a temporary SSHX session and opens the returned browser URL. The **stop console** action terminates the session on the node.

SSHX links are bearer credentials: anyone holding an active link may be able to use the shared terminal. SSHX is a third-party service, not self-hosted by OpenVPS. The feature is currently LXC-only.

### Pinggy TCP tunnel

The VPS list has **pinggy** and **stop pinggy** actions for LXC guests. Pinggy mode forwards the guest's TCP port 22 and returns a host/port pair. The guest must already have a reachable SSH service listening on port 22. The returned command uses a `<guest-user>` placeholder; replace it with an account configured inside that guest.

This creates an internet-reachable path to the guest SSH service through a third-party relay. Enable it only when that exposure is intended, and ensure the guest's SSH authentication is configured securely. Free relay endpoints may change between sessions.

## Important limitations

- **Not a full commercial panel:** no automated billing, payment processing, refunds, abuse workflow, backups, IP pool management, quota enforcement UI or multi-factor authentication.
- **LXC disk limits:** CPU and memory cgroup v2 settings are written into the LXC config. Disk quotas depend on the host storage backend and are not automatically enforced by this starter.
- **KVM provisioning:** requires a pre-prepared image at `/var/lib/libvirt/images/templates/<os-template>.qcow2`. Guest initialization, credentials and advanced networking are not automated.
- **SSHX and Pinggy:** both integrations are third-party hosted services. They are currently supported only for LXC guests.
- **Console isolation:** SSHX creates a shared terminal URL; it is not an embedded xterm/noVNC console.
- **Database:** SQLite is configured by default. Use a managed database and tested backups for larger deployments.
- **Node transport:** use HTTPS or a private encrypted network and firewall port 9090. Do not trust an exposed node agent.
- **Destructive operations:** test creation and deletion on disposable hosts first.

## Development

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Before starting, set a random `SECRET_KEY` and a unique `BOOTSTRAP_ADMIN_PASSWORD` in `.env`. Then:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8080
```

Node agent dependencies are in `node/requirements.txt`.

## API

The interactive API documentation is available at `/docs` when the panel is running. Important routes include:

- `POST /api/auth/login`
- `GET /api/me`\n- `POST /api/account/password`
- `GET /api/vps`
- `POST /api/admin/users`
- `POST /api/admin/nodes`
- `GET /api/admin/nodes/health`
- `POST /api/admin/plans`
- `POST /api/admin/vps`
- `POST /api/vps/{id}/action`
- `POST` / `DELETE /api/vps/{id}/sshx`
- `POST` / `DELETE /api/vps/{id}/pinggy`
- `PUT /api/admin/panel-settings`
- `DELETE /api/admin/vps/{id}`

## License

MIT. See [LICENSE](LICENSE).
