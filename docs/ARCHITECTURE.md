# Architecture Proposal

> This is a proposal for the first implementation. It is not a description of code that already exists.

## High-level flow

1. An operator configures a target and check interval.
2. A scheduler queues a check.
3. A check runner performs a bounded network request.
4. The result is normalized with timestamps, duration, status, and safe error details.
5. The storage layer persists the result.
6. The API exposes current state and history to the dashboard.
7. An alert evaluator emits notifications when configured state transitions occur.

## Proposed components

| Component | Responsibility | Candidate technology |
| --- | --- | --- |
| API | Configuration and read endpoints | Python / FastAPI |
| Check runner | ICMP, DNS, HTTP(S) checks | Python |
| Scheduler | Run checks with bounded concurrency | Start simple; evaluate APScheduler or asyncio |
| Storage | Targets, check results, alert rules | SQLite initially |
| Web UI | Status overview and history | React / TypeScript |
| Deployment | Reproducible self-hosting | Docker Compose |

## Design constraints

- Every check must have a timeout and bounded resource use.
- Never execute shell commands by interpolating user-controlled target values.
- Validate target types and restrict unsafe destinations where appropriate.
- Avoid storing credentials in plaintext; do not log secrets.
- Use UTC timestamps internally.
- Separate check execution from API request handling.
- Make failures observable without crashing the scheduler.
- Provide health checks for NetWatch itself.

## Security and network safety

Network monitoring can be abused as a scanning or request-proxy service. The implementation must therefore:
- Require explicit operator configuration for targets in the first release.
- Avoid arbitrary URL fetching to private or link-local destinations unless the operator deliberately enables and understands that scope.
- Validate hostnames, IP ranges, ports, and redirect behavior.
- Prevent shell injection and unsafe DNS rebinding patterns.
- Document the permissions required for ICMP checks; provide an unprivileged alternative where possible.

## Open decisions

- Whether a separate agent is needed for remote networks.
- Whether SQLite remains sufficient for the first stable release.
- Which notification channels belong in the first milestone.
- How to support Windows and macOS hosts in addition to Linux.
