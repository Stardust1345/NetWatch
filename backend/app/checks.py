from __future__ import annotations

import asyncio
import socket
import time
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, urlunsplit

import aiohttp
import dns.asyncresolver
import dns.exception
import dns.resolver

from app.security import UnsafeTarget, is_allowed_address, parse_dns_name, parse_http_url, parse_ip


@dataclass(frozen=True)
class CheckOutcome:
    ok: bool
    details: dict[str, object]
    error: str | None = None


async def resolve_addresses(
    hostname: str, port: int, allow_private: bool, timeout_seconds: float
) -> list[str]:
    try:
        literal = parse_ip(hostname)
    except UnsafeTarget:
        literal = None
    if literal is not None:
        if not is_allowed_address(str(literal), allow_private):
            raise UnsafeTarget("Target address is outside the permitted network scope")
        return [str(literal)]

    loop = asyncio.get_running_loop()
    try:
        records = await asyncio.wait_for(
            loop.getaddrinfo(
                hostname,
                port,
                family=socket.AF_UNSPEC,
                type=socket.SOCK_STREAM,
                proto=socket.IPPROTO_TCP,
            ),
            timeout=timeout_seconds,
        )
    except (TimeoutError, OSError) as exc:
        raise OSError("DNS lookup failed or timed out") from exc

    addresses = sorted({record[4][0] for record in records})
    if not addresses:
        raise OSError("DNS lookup returned no addresses")
    # Reject the entire answer if any address is out of scope. This prevents a mixed
    # public/private response from becoming a choice of unsafe address at connect time.
    if any(not is_allowed_address(address, allow_private) for address in addresses):
        raise UnsafeTarget("Resolved address is outside the permitted network scope")
    return addresses


class PinnedResolver(aiohttp.abc.AbstractResolver):
    def __init__(self, hostname: str, addresses: list[str]) -> None:
        self.hostname = hostname.lower().rstrip(".")
        self.addresses = addresses

    async def resolve(
        self, host: str, port: int = 0, family: int = socket.AF_INET
    ) -> list[dict[str, object]]:
        if host.lower().rstrip(".") != self.hostname:
            raise OSError("Unexpected hostname lookup")
        results = []
        for value in self.addresses:
            address = parse_ip(value)
            address_family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
            if family not in (socket.AF_UNSPEC, address_family):
                continue
            results.append(
                {
                    "hostname": host,
                    "host": str(address),
                    "port": port,
                    "family": address_family,
                    "proto": socket.IPPROTO_TCP,
                    "flags": socket.AI_NUMERICHOST,
                }
            )
        if not results:
            raise OSError("No validated address for host")
        return results

    async def close(self) -> None:
        return None


async def http_request_once(
    url: str, hostname: str, addresses: list[str], timeout_seconds: float
) -> tuple[int, str | None]:
    resolver = PinnedResolver(hostname, addresses)
    timeout = aiohttp.ClientTimeout(
        total=timeout_seconds,
        connect=timeout_seconds,
        sock_connect=timeout_seconds,
        sock_read=timeout_seconds,
    )
    connector = aiohttp.TCPConnector(
        resolver=resolver,
        use_dns_cache=False,
        force_close=True,
        limit=1,
        ssl=True,
    )
    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        auto_decompress=False,
        trust_env=False,
        headers={"User-Agent": "NetWatch/0.1"},
    ) as session:
        async with session.get(url, allow_redirects=False) as response:
            status = response.status
            location = response.headers.get("Location")
            response.close()
            return status, location


async def check_http(
    url: str,
    timeout_seconds: float,
    allow_private: bool,
) -> CheckOutcome:
    current_url = url
    seen = set()
    for redirect_count in range(4):
        if current_url in seen:
            return CheckOutcome(False, {}, "Redirect loop")
        seen.add(current_url)
        try:
            parsed, hostname, port = parse_http_url(current_url)
            addresses = await resolve_addresses(hostname, port, allow_private, timeout_seconds)
            status, location = await http_request_once(
                current_url, hostname, addresses, timeout_seconds
            )
        except UnsafeTarget as exc:
            return CheckOutcome(False, {}, str(exc))
        except TimeoutError:
            return CheckOutcome(False, {}, "Request timed out")
        except (aiohttp.ClientError, OSError, ValueError):
            return CheckOutcome(False, {}, "Connection failed")

        if status in {301, 302, 303, 307, 308} and location:
            if redirect_count == 3:
                return CheckOutcome(False, {"status_code": status}, "Too many redirects")
            next_url = urljoin(current_url, location)
            next_parsed = urlsplit(next_url)
            if parsed.scheme == "https" and next_parsed.scheme == "http":
                return CheckOutcome(False, {"status_code": status}, "HTTPS downgrade blocked")
            current_url = urlunsplit(next_parsed._replace(fragment=""))
            continue

        details = {"status_code": status}
        if 200 <= status < 400:
            return CheckOutcome(True, details)
        return CheckOutcome(False, details, f"HTTP status {status}")

    return CheckOutcome(False, {}, "Too many redirects")


async def check_dns(name: str, record_type: str, timeout_seconds: float) -> CheckOutcome:
    try:
        normalized = parse_dns_name(name)
    except UnsafeTarget as exc:
        return CheckOutcome(False, {}, str(exc))

    resolver = dns.asyncresolver.Resolver(configure=True)
    started = time.monotonic()
    try:
        answer = await resolver.resolve(
            normalized,
            record_type,
            lifetime=timeout_seconds,
            search=False,
            raise_on_no_answer=True,
        )
        values = sorted({str(item) for item in answer})
        if not values:
            return CheckOutcome(False, {}, "DNS returned no records")
        return CheckOutcome(
            True,
            {
                "record_type": record_type,
                "answers": values[:32],
                "answer_count": len(values),
                "query_ms": round((time.monotonic() - started) * 1000, 2),
            },
        )
    except dns.resolver.NXDOMAIN:
        return CheckOutcome(False, {"record_type": record_type}, "DNS name does not exist")
    except dns.resolver.NoAnswer:
        return CheckOutcome(
            False, {"record_type": record_type}, "DNS returned no requested records"
        )
    except (TimeoutError, dns.exception.Timeout):
        return CheckOutcome(False, {"record_type": record_type}, "DNS query timed out")
    except dns.resolver.DNSException:
        return CheckOutcome(False, {"record_type": record_type}, "DNS resolver error")
