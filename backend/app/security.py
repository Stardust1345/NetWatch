from __future__ import annotations

import ipaddress
import re
from urllib.parse import SplitResult, urlsplit

IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address

_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$", re.IGNORECASE)
_METADATA_HOSTS = {
    "metadata",
    "metadata.google",
    "metadata.google.internal",
    "metadata.azure.internal",
    "metadata.aws.internal",
    "instance-data",
}
_METADATA_IPS = {
    ipaddress.ip_address("169.254.169.254"),
    ipaddress.ip_address("169.254.170.2"),
    ipaddress.ip_address("100.100.100.200"),
    ipaddress.ip_address("fd00:ec2::254"),
}
_PRIVATE_NETWORKS = tuple(
    ipaddress.ip_network(cidr)
    for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")
)


class UnsafeTarget(ValueError):
    """A target is malformed or resolves to a destination outside the configured scope."""


def normalize_hostname(hostname: str) -> str:
    if not hostname or "%" in hostname:
        raise UnsafeTarget("Invalid hostname")
    try:
        normalized = hostname.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise UnsafeTarget("Invalid hostname") from exc
    if len(normalized) > 253 or not normalized:
        raise UnsafeTarget("Invalid hostname")
    try:
        ipaddress.ip_address(normalized)
        return normalized
    except ValueError:
        pass
    labels = normalized.split(".")
    if any(not _LABEL.fullmatch(label) for label in labels):
        raise UnsafeTarget("Invalid hostname")
    if normalized in _METADATA_HOSTS or any(
        normalized.endswith("." + blocked) for blocked in _METADATA_HOSTS
    ):
        raise UnsafeTarget("Metadata destinations are blocked")
    return normalized


def parse_http_url(value: str) -> tuple[SplitResult, str, int]:
    if len(value) > 2048:
        raise UnsafeTarget("URL is too long")
    if any(ord(char) <= 32 or ord(char) == 127 for char in value):
        raise UnsafeTarget("URL contains whitespace or control characters")
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise UnsafeTarget("Invalid URL") from exc
    if parsed.scheme not in {"http", "https"} or not hostname:
        raise UnsafeTarget("Only HTTP and HTTPS URLs are supported")
    if parsed.username is not None or parsed.password is not None:
        raise UnsafeTarget("URL credentials are not allowed")
    if parsed.netloc.endswith(":"):
        raise UnsafeTarget("Invalid URL port")
    if parsed.query:
        raise UnsafeTarget("URL query strings are not supported")
    if parsed.fragment:
        raise UnsafeTarget("URL fragments are not allowed")
    hostname = normalize_hostname(hostname)
    if port == 0:
        raise UnsafeTarget("Invalid URL port")
    return parsed, hostname, port or (443 if parsed.scheme == "https" else 80)


def parse_dns_name(value: str) -> str:
    if len(value) > 253 or ":" in value or "/" in value or "@" in value:
        raise UnsafeTarget("Invalid DNS name")
    normalized = normalize_hostname(value)
    try:
        ipaddress.ip_address(normalized)
    except ValueError:
        return normalized
    raise UnsafeTarget("DNS checks require a hostname")


def parse_ip(value: str) -> IPAddress:
    if "%" in value:
        raise UnsafeTarget("Scoped IP addresses are not allowed")
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise UnsafeTarget("Invalid IP address") from exc
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        return address.ipv4_mapped
    return address


def is_allowed_address(value: str, allow_private: bool) -> bool:
    try:
        address = parse_ip(value)
    except UnsafeTarget:
        return False
    if address in _METADATA_IPS:
        return False
    if address.is_loopback or address.is_link_local or address.is_multicast:
        return False
    if address.is_unspecified or address.is_reserved:
        return False
    if address.is_global:
        return True
    return allow_private and any(address in network for network in _PRIVATE_NETWORKS)


def validate_literal_target(hostname: str, allow_private: bool) -> None:
    try:
        address = parse_ip(hostname)
    except UnsafeTarget:
        return
    if not is_allowed_address(str(address), allow_private):
        raise UnsafeTarget("Target address is outside the permitted network scope")
