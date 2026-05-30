# Security Policy

## Reporting a vulnerability

Email **security@sbp.example** with details. We acknowledge within 2 business
days and aim to ship a fix or mitigation within 30 days for high-severity
issues. Please do not file public GitHub issues for security reports.

PGP key fingerprint: `TBD` — published at `https://sbp.example/.well-known/pgp.asc` once available.

## Scope

In scope:
- All code in this repository
- Production deployments at `*.sbp.example`
- Chrome extension distributed via the Chrome Web Store

Out of scope:
- Social engineering, physical attacks
- Denial-of-service against our infrastructure
- Third-party sites that users automate against (please report to the site owner)

## Disclosure

We follow coordinated disclosure. Once a fix is deployed we publish a brief
advisory in `SECURITY-ADVISORIES.md` and credit the reporter unless they ask
to remain anonymous.
