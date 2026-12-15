# NetWatch Architecture

This document describes the first implemented MVP. It will change as the product grows.

## Components and data flow

1. The dashboard sends target changes to the FastAPI backend with a bearer token.
2. SQLite stores target configuration and check results.
3. A single-process scheduler claims due targets, queues a bounded number of tasks, and runs no more than the configured number concurrently.
4. HTTP(S) requests and DNS queries use strict per-check timeouts. Results are normalized and stored with UTC timestamps and response time.
5. The dashboard reads current state and recent result history from the API.

The MVP uses Python 3.12, FastAPI, `aiohttp`, dnspython, SQLite, React, TypeScript, Vite, and Docker Compose. SQLite is appropriate for the initial single-instance deployment. Multiple API replicas are not supported because scheduling is in-process.

## API

All endpoints are under `/api`:

| Method | Path | Behavior |
| --- | --- | --- |
| `GET` | `/health` | Checks that SQLite can answer a query |
| `GET` | `/targets` | Lists targets and each latest result |
| `POST` | `/targets` | Adds a target; requires `Authorization: Bearer …` |
| `DELETE` | `/targets/{id}` | Deletes a target and its result history; requires a bearer token |
| `GET` | `/targets/{id}/history?limit=N` | Returns up to 1,000 most recent results |

Target fields are `name`, `kind` (`http` or `dns`), `address`, `record_type` (`A` or `AAAA`, DNS only), `interval_seconds` (30–86,400), and `timeout_seconds` (0.5–15). HTTP results include the response code; DNS results include the requested record type and up to 32 answers. Errors are short, sanitized messages.

If `NETWATCH_API_TOKEN` is unset, target changes return `503`; read-only routes remain available. The token is compared in constant time and is not stored in SQLite. The dashboard stores the entered token in browser local storage.

## Network safety

Monitoring endpoints can otherwise be abused as a request proxy. NetWatch applies these controls before every HTTP(S) connection:

- Only HTTP and HTTPS URLs are accepted; user-info, query strings, fragments, whitespace/control characters, malformed ports, and oversized URLs are rejected. Authenticated endpoint checks are not implemented.
- Hostnames are normalized and resolved by the backend. Every returned address must be in scope; mixed public/private answers are rejected.
- The vetted address list is pinned into the HTTP connector for that request, avoiding a second DNS lookup between validation and connection.
- Loopback, link-local, multicast, unspecified, reserved, and known metadata destinations remain blocked, even when private monitoring is enabled.
- IPv4 RFC1918 and IPv6 ULA addresses are allowed only when `NETWATCH_ALLOW_PRIVATE_TARGETS=true`.
- Redirects are disabled in the HTTP client and processed one at a time. Each destination is revalidated, redirects are limited to three, and HTTPS-to-HTTP downgrades are blocked.
- TLS certificate verification remains enabled; environment proxy settings are ignored; response bodies are not consumed.
- No shell commands are used. Target count, check interval, timeout, concurrency, DNS answer count, API history size, and result storage are bounded.

DNS checks query only the configured A or AAAA name through the system resolver. They do not connect to returned addresses. Use only DNS names the operator intends to query.

## Storage and operations

The backend database defaults to `/data/netwatch.db`; set `NETWATCH_DATABASE_PATH` to change it. Docker Compose stores this file in a named volume. Results older than `NETWATCH_RETENTION_DAYS` are removed hourly, and a global cap of 500,000 rows bounds storage further. The API health endpoint checks database connectivity.

Application logs are JSON. Check events include target ID, status, and elapsed time, not target URLs, DNS answers, credentials, or raw exception messages. Nginx serves the dashboard and proxies `/api` over the private Compose network. Only port 8080 is published, bound to localhost by default.

## Current limitations

- The scheduler is process-local and intended for one backend instance.
- Read endpoints have no built-in authentication. Do not expose them to untrusted users or the public internet.
- Private monitoring is an explicit operator choice, but operators should still restrict which subnets the container can reach using host and network firewall rules.
- ICMP, alert delivery, user accounts, and multi-instance coordination are not implemented.
