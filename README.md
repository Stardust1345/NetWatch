# NetWatch

<p align="center">
  <img src="docs/assets/netwatch-banner.svg" alt="NetWatch — network monitoring and diagnostics" width="100%" />
</p>

<p align="center">
  <strong>Monitor. Diagnose. Understand.</strong><br/>
  Open-source network monitoring for home labs, self-hosters, and small teams.
</p>

<p align="center">
  <a href="https://github.com/Stardust1345/NetWatch/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Stardust1345/NetWatch/actions/workflows/ci.yml/badge.svg" /></a>
  <a href="https://github.com/Stardust1345/NetWatch/issues"><img alt="Issues" src="https://img.shields.io/github/issues/Stardust1345/NetWatch.svg" /></a>
  <a href="https://github.com/Stardust1345/NetWatch/pulls"><img alt="Pull requests" src="https://img.shields.io/github/issues-pr/Stardust1345/NetWatch.svg" /></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-14b8a6.svg" /></a>
</p>

> **Project status: first MVP implementation.** NetWatch currently supports configured HTTP(S) and DNS checks, timestamped history, a read dashboard, and Docker Compose deployment. ICMP, alerts, and guided diagnosis remain planned. This MVP is not a hardened public monitoring service.

## What it does

- Check explicitly configured HTTP(S) endpoints and DNS A/AAAA records.
- Record status, timestamps, response time, HTTP response codes, DNS answers, and safe error summaries.
- View current status and bounded recent history in a React dashboard.
- Run checks with strict timeouts, bounded concurrency, and bounded target/result storage.
- Keep target changes behind a bearer token. Compose binds the dashboard to localhost by default.
- Block loopback, link-local, metadata, and other non-public destinations by default. Operators can deliberately enable RFC1918 and IPv6 ULA targets.

All target checks are scheduled by the backend. A newly added target is checked shortly after it is saved; the interval must be between 30 seconds and 24 hours.

## Quick start with Docker Compose

Requirements: Docker Engine and Docker Compose v2.

```sh
cp .env.example .env
```

Replace the example token in `.env` with a random value, then start NetWatch:

```sh
openssl rand -hex 32
# Copy the output into NETWATCH_API_TOKEN in .env
docker compose up --build -d
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080), enter the same API token in the dashboard, and add an HTTP(S) or DNS target. The API is reachable by the dashboard on the internal Compose network; it is not published as a host port. Results are stored in the `netwatch-data` Docker volume.

To stop NetWatch while retaining results:

```sh
docker compose down
```

To remove the stored results as well, remove the volume with `docker compose down --volumes`.

### Private network targets

Private targets are intentionally disabled by default. To monitor IPv4 RFC1918 or IPv6 ULA addresses, set `NETWATCH_ALLOW_PRIVATE_TARGETS=true` in `.env` and restart the services. Loopback, link-local, multicast, reserved, and known cloud metadata destinations remain blocked. Review the [security notes](SECURITY.md) before enabling private monitoring.

## API

The API is served under `/api`:

| Method   | Path                                  | Purpose                                                 |
| -------- | ------------------------------------- | ------------------------------------------------------- |
| `GET`    | `/api/health`                         | Backend and SQLite health                               |
| `GET`    | `/api/targets`                        | Configured targets with their latest result             |
| `POST`   | `/api/targets`                        | Add a target (bearer token required)                    |
| `DELETE` | `/api/targets/{id}`                   | Remove a target and its history (bearer token required) |
| `GET`    | `/api/targets/{id}/history?limit=100` | Read up to 1,000 recent results                         |

HTTP targets require an `http://` or `https://` URL without user-info or a query string; this MVP does not support authenticated endpoint URLs. DNS targets accept a hostname and `A` or `AAAA` record type. HTTP request redirects are followed manually, revalidated at every hop, limited to three hops, and may not downgrade HTTPS to HTTP.

Read endpoints do not require a token. Do not expose NetWatch directly to an untrusted network or the public internet. If you put it behind another proxy, add authentication for reads at that boundary too.

## Local development

Requirements: Python 3.12, Node.js 24, pnpm 11, and (for the full deployment check) Docker Compose v2.

Backend:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test,dev]'
export NETWATCH_API_TOKEN="$(openssl rand -hex 32)"
export NETWATCH_DATABASE_PATH="./netwatch.db"
uvicorn app.main:app --app-dir backend --reload
```

In a second terminal, start the dashboard development server:

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

The Vite development server proxies `/api` to `http://127.0.0.1:8000`. Open the URL printed by Vite and enter the exported API token.

Run checks from the repository root:

```sh
ruff check backend
ruff format --check backend
pytest
cd frontend
pnpm lint
pnpm format:check
pnpm typecheck
pnpm test
pnpm build
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch and pull request guidance.

## GitHub automation

Pull requests run backend and frontend checks, Docker builds, dependency review, CodeQL, container vulnerability scans, and a check that third-party workflow actions use full commit SHAs. Dependabot proposes weekly updates as ordinary pull requests; no workflow merges them automatically. A weekly maintenance workflow checks Python and JavaScript dependencies and recent failures on `main`, and opens one issue only when it finds work to review.

Releases run only for maintainer-created stable version tags such as `v0.1.0`. The workflow verifies that the tag matches both package versions, that its commit is on `main`, reruns CI, and attaches a source archive and SHA-256 checksum to the generated GitHub Release. Publishing the backend and dashboard images to GHCR is opt-in: set the repository variable `PUBLISH_DOCKER_IMAGE` to `true` after allowing Actions to write packages.

The active `Protect main` ruleset requires `Required checks`, the CodeQL analyses for Actions, JavaScript/TypeScript, and Python, `Dependency review`, and the backend and dashboard image scans. It also requires GitHub Advanced Security's `CodeQL` result. The `Required checks` aggregator covers the backend and frontend checks and both Docker builds. The ruleset requires pull requests and blocks branch deletion and force pushes. Secret scanning and push protection are enabled in the repository settings.

## Roadmap

The current scope and remaining work are tracked in [docs/ROADMAP.md](docs/ROADMAP.md) and [GitHub Issue #2](https://github.com/Stardust1345/NetWatch/issues/2). ICMP monitoring, alerts, and diagnostic guidance are not included in this MVP.

## Documentation

- [Project overview](docs/OVERVIEW.md)
- [Architecture and API](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Contributing guide](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## License

NetWatch is licensed under the [MIT License](LICENSE).
