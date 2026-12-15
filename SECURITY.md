# Security Policy

## Scope

NetWatch is an early self-hosted MVP for explicitly configured HTTP(S) and DNS checks. It is not a hardened public monitoring service or a substitute for an independent security review.

## Reporting a vulnerability

Please do not publish exploitable details, credentials, private keys, or sensitive network information in a public issue. Use GitHub's private vulnerability reporting feature for this repository if it is enabled. Otherwise, contact the maintainer privately through GitHub.

Include a concise description, affected version or commit, safe reproduction steps, potential impact, and a suggested mitigation if known. Please allow the maintainer time to investigate before public disclosure.

## Deployment and data handling

- Bind the dashboard to a trusted interface. Docker Compose binds `127.0.0.1:8080` by default.
- The API bearer token protects target creation and deletion. Read endpoints are currently unauthenticated; add an authenticated reverse proxy before exposing NetWatch to an untrusted network.
- The dashboard stores the bearer token in browser local storage. Use it only from a trusted browser on a trusted device.
- Keep `.env` out of version control. Do not put credentials in target URLs; NetWatch rejects URL user-info and query strings.
- Monitoring data, including DNS answers and target addresses, is stored in the local SQLite database. Protect the Docker volume and host backups accordingly.
- Private network monitoring is disabled by default. Enabling `NETWATCH_ALLOW_PRIVATE_TARGETS` allows RFC1918 IPv4 and IPv6 ULA destinations. Link-local, loopback, metadata, multicast, and reserved addresses remain blocked.
- Container-level destination filtering should still be enforced with host/network firewalls when the deployment needs a strict egress boundary.

## Implementation safeguards

NetWatch treats target fields and DNS answers as untrusted. HTTP destinations are resolved, checked, and pinned for each request; all resolved addresses must be in the allowed scope. Redirects are revalidated and bounded, TLS verification is enabled, environment proxy variables are ignored, and response bodies are not downloaded. Checks have strict timeouts and concurrency limits. No shell is invoked for target checks.

Structured check logs contain target IDs, status, and duration. They omit target URLs, credentials, DNS answers, and raw exception text. The application still needs an independent security review before a public or multi-user deployment.
