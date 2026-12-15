# Security Policy

## Scope

NetWatch is currently in its planning and early development stage. It is not yet suitable as a production security or availability control.

## Reporting a vulnerability

Please do not publish exploitable vulnerability details, credentials, private keys, or sensitive network information in a public issue. Use GitHub's private vulnerability reporting feature for this repository if it is enabled. Otherwise, contact the repository maintainer privately through GitHub.

Include:
- A concise description of the issue.
- Affected version or commit, if known.
- Reproduction steps that do not expose third-party systems or data.
- Potential impact and suggested mitigation, if known.

Please allow maintainers reasonable time to investigate and prepare a fix before public disclosure.

## Security expectations

The project should treat user-supplied hosts, URLs, ports, DNS responses, and notification settings as untrusted input. Security review is required before exposing monitoring functionality to untrusted users or the public internet.
