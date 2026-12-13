# ⚡ OpenVPS Panel `0.3.0`

**A sleek, self-hosted control plane starter for managing LXC containers and KVM/libvirt virtual machines.**

*Includes a customer portal, administrator tools, a node agent, Panel Studio, live node health reporting, and optional SSHX/Pinggy integrations.*

---

> [!WARNING]
> **MVP Status:** `0.3.0` is an improved MVP, not a certified production hosting platform. Review the [Important Limitations](https://www.google.com/search?q=%23important-limitations) and security notes before deploying for real customers or critical workloads.

---

## ✨ Highlights

| Feature | Description |
| --- | --- |
| 🎨 **Panel Studio** | Customize brand name, tagline, logo mark, accent color, and theme directly from the admin UI. |
| 🖥️ **Customer Portal** | View owned VPS instances, browse available plans, and submit order requests. |
| 🛠️ **Admin Tools** | Create users, register nodes, configure plans, provision instances, and review orders. |
| 📦 **LXC + KVM Support** | Host-side provisioning and lifecycle management via a dedicated node agent. |
| 📊 **Live Node Health** | Real-time load average, memory summary, and disk usage metrics from registered nodes. |
| 🌐 **SSHX Console** | Spin up and terminate temporary, collaborative browser terminals for LXC guests. |
| 🔌 **Pinggy TCP Tunnels** | Create and stop on-demand TCP tunnels to an LXC guest's SSH service. |
| 📜 **Audit Events** | Track and log administrative actions across the platform. |
| 🚀 **GitHub-Ready** | Clean source tree, automated install scripts, security notes, and CI syntax checks. |

---

## 📋 Requirements

* **OS:** Ubuntu 22.04 LTS or 24.04 LTS (recommended)
* **Runtime:** Python 3.10+ (for both the control panel and node agent)
* **Hardware:** A dedicated virtualization host for each node agent
* **Virtualization:**
* `LXC` for container workloads
* `KVM/libvirt`, `QEMU`, and a prepared cloud image for KVM virtual machines


* **Networking:** Private network connectivity between the panel and nodes (or an encrypted transport layer)

---

## 🚀 Quick Installation

### 1. Install the Control Panel (Master Server)

Update your system packages, install prerequisites (`git`, `python3`, `python3-venv`, `python3-pip`), clone the repository, and run the panel installer:

```bash
# 1. Install system dependencies & clone the repository
sudo apt update && sudo apt install -y git python3 python3-venv python3-pip curl
git clone https://github.com/snbla607-dot/openvps-panel.git
cd openvps-panel

# 2. Run the automated panel installer
sudo bash install-panel.sh

```

#### Post-Install Configuration

* **Credentials:** The installer creates a dedicated unprivileged `openvps` user, generates a random session secret and bootstrap password, starts the `systemd` service, and prints your initial login details. **Save the temporary password and change it immediately** under **Account → Change password**.
* **Reverse Proxy & HTTPS:** The panel binds to `127.0.0.1:8080`. Place it behind an HTTPS reverse proxy (e.g., Nginx or Caddy) before exposing it publicly.
* **Secure Cookies:** For HTTPS deployments, enable secure cookies in `/opt/openvps-panel/.env`:

```bash
sudo sed -i 's/COOKIE_SECURE=false/COOKIE_SECURE=true/' /opt/openvps-panel/.env
sudo systemctl restart openvps-panel

```

---

### 2. Install a Node Agent (Virtualization Host)

Run the following on **each** virtualization host you want to manage:

```bash
# 1. Install base dependencies & virtualization packages (LXC / KVM)
sudo apt update && sudo apt install -y git python3 python3-venv python3-pip curl lxc lxc-templates qemu-kvm libvirt-daemon-system libvirt-clients bridge-utils

# 2. Clone the repository
git clone https://github.com/snbla607-dot/openvps-panel.git
cd openvps-panel

# 3. Run the automated node installer
sudo bash install-node.sh

```

> [!IMPORTANT]
> * **Bearer Token:** The installer prompts for a unique bearer token. Copy this token and register it under **Admin → Nodes** in your panel.
> * **Firewall Port `9090`:** The node agent listens on port `9090` across all interfaces over HTTP by default. **Restrict port `9090` via firewall** (e.g., `ufw`) so only your panel's private IP can connect, or route traffic over a private encrypted mesh (such as WireGuard or Tailscale). Never expose port `9090` to the public internet.
> * **Host Privileges:** The node agent runs as `root` to manage LXC and libvirt directly. Install it on the bare-metal/dedicated virtualization host—not inside an unprivileged guest container/VM.
> 
> 

---

## 🧭 Using the Panel

1. **Sign In:** Log in using the bootstrap administrator credentials printed during panel installation.
2. **Configure Infrastructure:** Open **Admin** to create customer accounts, register your virtualization nodes, and define VPS plans.
3. **Customize Branding:** Open **Panel Studio** to set your brand logo, name, tagline, and accent colors.
4. **Provision Instances:** Create a plan and deploy a VPS for a customer.
5. **Customer Access:** Customers can log in to view and manage only their assigned VPS instances.

> *Note: Free-plan requests require manual administrator approval. Automated billing and payment gateways are not included in `0.3.0`.*

---

## 🖥️ Console & Tunnels (LXC)

### SSHX Browser Console

* Click **Console** on an LXC instance in the VPS list to launch a temporary SSHX session and open the browser terminal URL.
* Click **Stop Console** to terminate the active session on the node.
* **Security Note:** SSHX links act as bearer credentials—anyone with the active URL can interact with the shared terminal. SSHX is a third-party service and is currently supported for **LXC guests only**.

### Pinggy TCP Tunnel

* Click **Pinggy** on an LXC instance to forward the guest's TCP port `22` through a Pinggy relay, returning a public `host:port` pair. Click **Stop Pinggy** to close the tunnel.
* Ensure the guest already has an SSH server running on port `22`, and replace `<guest-user>` in the generated SSH command with a valid user inside the container.
* **Security Note:** This exposes the guest's SSH port to the internet via a third-party relay. Ensure strong SSH authentication (such as SSH keys) is configured. Free relay endpoints rotate between sessions.

---

## ⚠️ Important Limitations

* **Not a Commercial Billing Suite:** No automated billing, payment gateways, refunds, abuse workflows, automated backups, IP pool management, quota enforcement UI, or 2FA/MFA.
* **LXC Disk Quotas:** CPU and memory `cgroup v2` limits are written to the LXC config, but disk quotas depend on your host storage backend and are not automatically enforced.
* **KVM Provisioning:** Requires pre-prepared cloud images placed at `/var/lib/libvirt/images/templates/<os-template>.qcow2`. Automated cloud-init user setup and advanced networking are not yet built in.
* **Third-Party Console/Tunnels:** Both SSHX and Pinggy rely on external services and currently support LXC guests only. SSHX provides a shared terminal link rather than an embedded `xterm.js` or `noVNC` console.
* **Database:** Uses SQLite by default. Switch to a managed database with regular backups for larger deployments.
* **Destructive Actions:** Always test instance creation and deletion on disposable hosts before deploying critical data.

---

## 🛠️ Local Development

To run the panel locally for development:

```bash
git clone https://github.com/snbla607-dot/openvps-panel.git
cd openvps-panel

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

```

Edit `.env` to set a random `SECRET_KEY` and a unique `BOOTSTRAP_ADMIN_PASSWORD`, then launch the FastAPI server:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8080 --reload

```

*(Node agent Python dependencies are located in `node/requirements.txt`.)*

---

## 📡 API Reference

Interactive Swagger/OpenAPI documentation is available at `[http://127.0.0.1:8080/docs](http://127.0.0.1:8080/docs)` while the panel is running. Key endpoints include:

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/auth/login` | Authenticate user and create session |
| `GET` | `/api/me` | Get current authenticated user profile |
| `POST` | `/api/account/password` | Update current user password |
| `GET` | `/api/vps` | List VPS instances accessible to user |
| `POST` | `/api/vps/{id}/action` | Trigger power/lifecycle actions (`start`, `stop`, `restart`) |
| `POST` / `DELETE` | `/api/vps/{id}/sshx` | Start or stop an SSHX browser console session |
| `POST` / `DELETE` | `/api/vps/{id}/pinggy` | Start or stop a Pinggy TCP SSH tunnel |
| `POST` | `/api/admin/users` | Create a new user account |
| `POST` | `/api/admin/nodes` | Register a new virtualization node |
| `GET` | `/api/admin/nodes/health` | Fetch live CPU, RAM, and disk metrics |
| `POST` | `/api/admin/plans` | Create a new VPS hosting plan |
| `POST` | `/api/admin/vps` | Provision a new LXC or KVM instance |
| `DELETE` | `/api/admin/vps/{id}` | Destroy an existing VPS instance |
| `PUT` | `/api/admin/panel-settings` | Update Panel Studio branding and theme settings |

---

## 📄 License

Released under the [MIT License](https://www.google.com/search?q=LICENSE).
