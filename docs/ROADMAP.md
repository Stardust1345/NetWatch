# NetWatch Roadmap

This roadmap describes intended work. Items are not complete until implemented, tested, and documented.

## Milestone 0 — Project foundation
- [x] Initial project README and planning documentation
- [x] Contribution and security guidance
- [ ] Confirm product requirements and supported deployment platforms
- [ ] Agree on initial API and data model

## Milestone 1 — First monitoring loop
- [ ] Create backend application skeleton
- [ ] Add target configuration API
- [ ] Implement HTTP(S) checks with timeout handling
- [ ] Implement DNS checks
- [ ] Persist check results and expose history
- [ ] Add automated tests and CI
- [ ] Document local development and Docker deployment

## Milestone 2 — Dashboard and operations
- [ ] Build status overview
- [ ] Add target detail and history views
- [ ] Add service health endpoint
- [ ] Add structured logs and basic metrics

## Milestone 3 — Network diagnostics
- [ ] Add ICMP reachability where supported
- [ ] Add latency and packet-loss summaries
- [ ] Add guided diagnostic explanations grounded in measurements

## Milestone 4 — Alerts and stable release
- [ ] Add configurable state-transition alerts
- [ ] Add notification integration(s)
- [ ] Threat-model and security review
- [ ] Publish deployment guide and release notes
- [ ] Tag first stable release only after acceptance criteria are met

## Community and maintenance
- Review incoming issues and pull requests on their merits.
- Keep roadmap changes tied to user feedback and real defects.
- Publish releases when there is a meaningful, tested change—not to create artificial activity.
