# NetWatch

<p align="center">
  <img src="docs/assets/netwatch-banner.svg" alt="NetWatch — network monitoring and diagnostics" width="100%" />
</p>

<p align="center">
  <strong>Monitor. Diagnose. Understand.</strong><br/>
  Open-source network monitoring and diagnostics for home labs, self-hosters, and small teams.
</p>

<p align="center">
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-14b8a6.svg" /></a>
  <a href="https://github.com/Stardust1345/Network-Monitor-/issues"><img alt="Issues" src="https://img.shields.io/github/issues/Stardust1345/Network-Monitor-.svg" /></a>
  <a href="https://github.com/Stardust1345/Network-Monitor-/pulls"><img alt="Pull requests" src="https://img.shields.io/github/issues-pr/Stardust1345/Network-Monitor-.svg" /></a>
  <img alt="Status" src="https://img.shields.io/badge/status-planning-blue.svg" />
</p>

> **Project status: Planning / initial documentation.** NetWatch is not yet a working monitoring product. Features described below are goals, not claims about existing functionality. Implementation will be developed and tested in separate changes.

## What is NetWatch?

NetWatch aims to make network health understandable without requiring enterprise monitoring expertise. It is planned as a self-hostable platform that checks devices and services, records availability and latency, and helps users investigate common connectivity problems.

### Planned capabilities

- **Availability checks** — monitor hosts and services with configurable checks.
- **Performance history** — record latency, packet loss, and response times where supported.
- **Service checks** — DNS and HTTP(S) checks, with clear failure details.
- **Diagnostics** — guided troubleshooting that explains likely causes without overstating certainty.
- **Notifications** — alert when a monitored target changes state.
- **Dashboard** — a clear overview of current status and historical measurements.
- **Self-hosting** — a documented deployment path, initially targeting Docker Compose and Linux.

## Product direction

NetWatch will be built incrementally. The first milestone should prove a small, reliable monitoring loop before adding discovery, advanced diagnostics, or integrations.

| Area | Initial direction |
| --- | --- |
| API | Python and FastAPI |
| User interface | React and TypeScript |
| Storage | SQLite for a simple first deployment; evaluate PostgreSQL as needs grow |
| Deployment | Docker Compose |
| Testing | Automated unit and integration tests in CI |
| License | MIT, subject to the repository's LICENSE file |

These are proposed choices, not implemented components. The architecture may change as the first working prototype is designed.

## Documentation

- [Project overview](docs/OVERVIEW.md)
- [Architecture proposal](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Contributing guide](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## Development

The application code has not been added yet. The implementation plan and technical decisions will be tracked in the documentation and GitHub Issues. Please do not rely on NetWatch for production monitoring until a tested release is available.

## Contributing

Ideas, bug reports, documentation improvements, and code contributions will be welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and check existing issues before starting substantial work.

## Security

Please do not publish credentials, private IP information, logs containing secrets, or details of an unpatched vulnerability in a public issue. See [SECURITY.md](SECURITY.md).

## License

NetWatch is intended to be released under the MIT License. The license applies once the repository's LICENSE file is added.
