# NetWatch — Project Overview

![NetWatch banner](assets/netwatch-banner.svg)

## Purpose

NetWatch is a planned self-hosted network monitoring and diagnostics platform for home labs, self-hosters, and small teams. Its goal is to make availability and connectivity measurements easy to understand and act on.

## Who it is for

- Home-lab operators who want a single overview of important devices and services.
- Self-hosters who need simple uptime and latency history.
- Small teams that need lightweight monitoring without a complex enterprise stack.

## Principles

1. **Evidence first:** show the measurements behind every status and diagnosis.
2. **Useful defaults:** get a basic monitor running with minimal configuration.
3. **Privacy-conscious:** keep monitoring data under the operator's control.
4. **Reliable before clever:** prioritize predictable checks and clear failure handling.
5. **Accessible explanations:** translate technical symptoms into understandable guidance.

## Conceptual topology

![Conceptual NetWatch network topology](assets/network-topology.svg)

The diagram is a planning illustration. It does not represent existing functionality.

## Initial scope

The first usable milestone should support manually configured targets and a small set of checks: ICMP reachability where permitted, DNS resolution, and HTTP(S) response checks. Results should include timestamps, durations, and explicit error information.

Automatic network discovery, complex alert routing, and AI-assisted diagnosis should wait until the core monitoring loop is reliable.

## Non-goals for the first milestone

- Replacing enterprise observability suites.
- Performing intrusive network scans by default.
- Changing router, firewall, or endpoint configuration automatically.
- Claiming root cause when only symptoms have been measured.
