# Changelog

## 0.3.0 — 2026-12-13

- Added Panel Studio for brand name, tagline, logo mark, accent color and appearance.
- Added node health metrics endpoint and admin node health display.
- Added VPS-scoped SSHX start/stop controls for LXC guests.
- Added Pinggy TCP tunnel start/stop controls for LXC guests with an SSH service.
- Fixed SSHX wrapper newline and URL parsing issues.
- Fixed node installer line-break corruption that previously commented out SSHX installation and merged systemd directives.
- Added session rotation at login and basic per-IP login throttling.
- Removed raw node bearer tokens from the admin node-list API response.
- Added a dedicated unprivileged Linux account and systemd hardening for the panel service.
- Added LXC cgroup v2 memory and CPU configuration.
- Corrected free-plan requests to remain pending administrator review.
- Added input validation for VPS names and hostnames.
- Removed bundled Python bytecode from release packaging.

## 0.2.0

Initial OpenVPS Panel MVP.
