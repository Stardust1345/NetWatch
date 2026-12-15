import pytest
from app.security import (
    UnsafeTarget,
    is_allowed_address,
    parse_dns_name,
    parse_http_url,
    validate_literal_target,
)


@pytest.mark.parametrize("address", ["8.8.8.8", "2606:4700:4700::1111"])
def test_public_addresses_are_allowed(address: str) -> None:
    assert is_allowed_address(address, allow_private=False)


@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "169.254.169.254",
        "169.254.170.2",
        "100.100.100.200",
        "::1",
        "fe80::1",
        "fd00:ec2::254",
        "::ffff:127.0.0.1",
    ],
)
def test_sensitive_addresses_remain_blocked_with_private_opt_in(address: str) -> None:
    assert not is_allowed_address(address, allow_private=True)


def test_private_monitoring_requires_operator_opt_in() -> None:
    assert not is_allowed_address("10.2.3.4", allow_private=False)
    assert is_allowed_address("10.2.3.4", allow_private=True)
    assert is_allowed_address("fd12:3456::1", allow_private=True)


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/file",
        "http://user:password@example.com/",
        "https://example.com/health?token=private",
        "http://example.com:0/",
        "http://example.com:99999/",
        "http://example.com\r\n@evil.test/",
        "http://127.0.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/",
    ],
)
def test_unsafe_http_urls_are_rejected(url: str) -> None:
    with pytest.raises(UnsafeTarget):
        _, hostname, _ = parse_http_url(url)
        validate_literal_target(hostname, allow_private=False)


def test_hostname_is_normalized_and_dns_name_is_validated() -> None:
    assert parse_http_url("https://ExAmPle.com./health")[1] == "example.com"
    assert parse_dns_name("Example.COM.") == "example.com"
    with pytest.raises(UnsafeTarget):
        parse_dns_name("bad_name.example")
