# Security policy

OpenVPS is an infrastructure management project and is not a substitute for a security audit.

## Before exposing a deployment

- Put the web panel behind HTTPS and set `COOKIE_SECURE=true`.
- Keep node-agent port 9090 reachable only over a private network or an authenticated encrypted tunnel from the panel.
- Use unique node tokens and rotate them if a node or panel is compromised.
- Keep SSH access to each guest protected by strong authentication. Pinggy TCP mode publishes the guest SSH service through a third-party relay; only enable it when that exposure is intended.
- Treat SSHX session URLs as credentials. Anyone holding an active session URL may be able to use the shared terminal.
- Back up the database and test restore procedures.
- Test destructive operations on disposable hosts first.

## Reporting

Do not publish credentials, node tokens, SSHX links, private IP inventories, or unredacted logs in an issue. Report suspected vulnerabilities privately to the repository maintainer.
