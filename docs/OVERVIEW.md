# NetWatch — Project Overview

![NetWatch banner](assets/netwatch-banner.svg)

## Purpose

NetWatch is a self-hosted network monitoring platform for home labs, self-hosters, and small teams. It collects measurements from explicitly configured HTTP(S) endpoints and DNS names and presents their current status and recent history.

## Who it is for

- Home-lab operators who want a single overview of important services.
- Self-hosters who need simple uptime and response-time history.
- Small teams that need lightweight monitoring they can run themselves.

## Principles

1. **Evidence first:** show the measurements behind every status.
2. **Useful defaults:** start with explicit targets and bounded checks.
3. **Privacy-conscious:** keep monitoring data under the operator's control.
4. **Reliable before clever:** use predictable checks and clear failure handling.
5. **Accessible explanations:** add guidance only when supported by measured evidence.

## Available in the first MVP

- Manually configured HTTP and HTTPS URL checks.
- DNS A and AAAA lookup checks.
- SQLite persistence for current status and timestamped results.
- A React dashboard with status, latency, last-check time, and recent history.
- A health endpoint, bearer-token-protected target changes, Docker Compose deployment, and automated checks.
- Default blocks for loopback, link-local, metadata, and other non-public destinations. RFC1918/ULA monitoring requires an explicit operator setting.

The check interval is configurable from 30 seconds to 24 hours; each target has a configurable timeout. Result retention is limited by both the configured time window and a global row cap.

## Not included yet

- ICMP reachability, packet-loss measurements, or ping history.
- Alerts and notification integrations.
- A diagnosis engine or root-cause claims.
- Network discovery, port scanning, or automatic changes to network equipment.
- Multi-user accounts, role-based access, or a public-facing authentication layer.

These are roadmap items rather than current capabilities. See [ROADMAP.md](ROADMAP.md) for status and priorities.

## Deployment boundary

Docker Compose binds the dashboard to `127.0.0.1:8080` by default and does not publish the backend port. The API's read endpoints are unauthenticated, so operators must add an authenticated proxy before making the dashboard reachable from untrusted networks.
