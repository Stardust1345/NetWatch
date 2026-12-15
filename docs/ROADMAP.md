# NetWatch Roadmap

Items are complete only when implemented, tested, and documented. The central public plan is [GitHub Issue #2](https://github.com/Stardust1345/NetWatch/issues/2).

## Milestone 0 — Project foundation

- [x] Initial README and planning documentation
- [x] Contribution and security guidance
- [x] Confirm the first implementation stack and deployment approach

## Milestone 1 — First monitoring loop

- [x] FastAPI backend and SQLite schema
- [x] Manually configured HTTP(S) and DNS A/AAAA targets
- [x] Strict timeouts, bounded concurrency, and safe HTTP redirect handling
- [x] SSRF protections with an explicit RFC1918/ULA opt-in
- [x] Timestamped result persistence and current-status/history API
- [x] Automated backend and frontend tests and CI
- [x] Dashboard for live status, response time, and recent history
- [x] Local development and Docker Compose instructions

## Milestone 2 — Dashboard and operations

- [x] Status overview and target cards
- [x] Target history view with measured response times
- [x] Backend health endpoint
- [x] Structured JSON check logs
- [ ] Operational metrics and retention controls in the UI

## Milestone 3 — Network diagnostics

- [ ] ICMP reachability where supported and permitted
- [ ] Latency and packet-loss summaries
- [ ] Guided troubleshooting based on measured evidence

## Milestone 4 — Alerts and first stable release

- [ ] Configurable status-transition alerts
- [ ] Notification integration(s)
- [ ] Threat model and independent security review
- [ ] Complete deployment guide and release acceptance criteria
- [ ] First stable release after maintainer review

## Engineering automation

- [x] MVP CI for backend, frontend, and Docker builds
- [x] Dependency review, CodeQL, Dependabot, and weekly maintenance checks
- [x] Maintainer-tagged release workflow
- [x] Require CI, CodeQL, dependency review, and container scans in the protected `main` ruleset

## Explicitly out of scope for the MVP

- Automatic network discovery or intrusive port scans.
- Automatic router, firewall, or endpoint changes.
- Unsupported root-cause claims.
- Replacing enterprise observability platforms.
