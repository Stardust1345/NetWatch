# Contributing to NetWatch

Thanks for helping improve NetWatch.

## Before you start

- Search existing issues and pull requests before starting substantial work.
- Keep changes focused and explain the user problem they solve.
- Do not add artificial commits, placeholder pull requests, or activity created only to inflate project metrics.

## Development setup

Use Python 3.12, Node.js 24, and pnpm 11. From the repository root:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test,dev]'
```

Run the backend with `uvicorn app.main:app --app-dir backend --reload`. Set `NETWATCH_API_TOKEN` and optionally `NETWATCH_DATABASE_PATH` in the shell first. For the dashboard, use `cd frontend && pnpm install --frozen-lockfile && pnpm dev`.

## Checks

Before opening a pull request, run:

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

When Docker is available, also run `NETWATCH_API_TOKEN=local-check docker compose config --quiet` and build both Dockerfiles. Describe any check you could not run.

## Pull requests

A pull request should include:

- A concise summary and technical rationale.
- Tests and the exact validation commands/results.
- Documentation updates for behavior and configuration changes.
- Known limitations and a security/operational review.

Develop on a feature branch and target `main` through a pull request. Do not merge automatically. Changes to `main` are protected by the repository ruleset.

## Security

Do not include credentials, tokens, private keys, personal data, or sensitive network logs in commits or public issues. Report suspected vulnerabilities privately as described in [SECURITY.md](SECURITY.md).
