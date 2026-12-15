import asyncio

import dns.resolver
import pytest
from app import checks
from app.checks import CheckOutcome
from app.security import UnsafeTarget


@pytest.mark.asyncio
async def test_http_success_records_only_status_and_revalidates_each_redirect(monkeypatch) -> None:
    resolved: list[str] = []
    requested: list[str] = []
    responses = [(302, "https://status.example.net/health"), (204, None)]

    async def resolve(hostname, port, allow_private, timeout_seconds):
        resolved.append(hostname)
        return ["93.184.216.34"]

    async def fetch(url, hostname, addresses, timeout_seconds):
        requested.append(url)
        assert addresses == ["93.184.216.34"]
        return responses.pop(0)

    monkeypatch.setattr(checks, "resolve_addresses", resolve)
    monkeypatch.setattr(checks, "http_request_once", fetch)
    result = await checks.check_http("https://example.com/", 2, allow_private=False)

    assert result == CheckOutcome(True, {"status_code": 204})
    assert resolved == ["example.com", "status.example.net"]
    assert requested == ["https://example.com/", "https://status.example.net/health"]


@pytest.mark.asyncio
async def test_http_blocks_private_dns_answer_before_connecting(monkeypatch) -> None:
    async def resolve(hostname, port, allow_private, timeout_seconds):
        raise UnsafeTarget("Resolved address is outside the permitted network scope")

    async def fetch(*args, **kwargs):
        raise AssertionError("unsafe destination must not be requested")

    monkeypatch.setattr(checks, "resolve_addresses", resolve)
    monkeypatch.setattr(checks, "http_request_once", fetch)
    result = await checks.check_http("https://public.example/", 2, allow_private=False)

    assert not result.ok
    assert result.error == "Resolved address is outside the permitted network scope"


@pytest.mark.asyncio
async def test_resolution_rejects_mixed_public_and_private_answers(monkeypatch) -> None:
    loop = asyncio.get_running_loop()

    async def mixed_answer(hostname, port, **kwargs):
        return [
            (2, 1, 6, "", ("93.184.216.34", port)),
            (2, 1, 6, "", ("10.0.0.8", port)),
        ]

    monkeypatch.setattr(loop, "getaddrinfo", mixed_answer)
    with pytest.raises(UnsafeTarget, match="outside the permitted network scope"):
        await checks.resolve_addresses("public.example", 443, False, 2)


@pytest.mark.asyncio
async def test_http_blocks_https_downgrade(monkeypatch) -> None:
    async def resolve(hostname, port, allow_private, timeout_seconds):
        return ["93.184.216.34"]

    async def fetch(*args, **kwargs):
        return 301, "http://example.com/insecure"

    monkeypatch.setattr(checks, "resolve_addresses", resolve)
    monkeypatch.setattr(checks, "http_request_once", fetch)
    result = await checks.check_http("https://example.com/", 2, allow_private=False)

    assert not result.ok
    assert result.error == "HTTPS downgrade blocked"


@pytest.mark.asyncio
async def test_dns_success_returns_bounded_measurement(monkeypatch) -> None:
    class FakeResolver:
        async def resolve(self, name, record_type, **kwargs):
            assert name == "example.com"
            assert record_type == "A"
            return ["8.8.8.8", "1.1.1.1"]

    monkeypatch.setattr(checks.dns.asyncresolver, "Resolver", lambda **kwargs: FakeResolver())
    result = await checks.check_dns("Example.com.", "A", 2)

    assert result.ok
    assert result.details["record_type"] == "A"
    assert result.details["answers"] == ["1.1.1.1", "8.8.8.8"]
    assert result.details["answer_count"] == 2
    assert isinstance(result.details["query_ms"], float)


@pytest.mark.asyncio
async def test_dns_nxdomain_is_reported_without_resolver_details(monkeypatch) -> None:
    class FakeResolver:
        async def resolve(self, *args, **kwargs):
            raise dns.resolver.NXDOMAIN()

    monkeypatch.setattr(checks.dns.asyncresolver, "Resolver", lambda **kwargs: FakeResolver())
    result = await checks.check_dns("missing.example", "A", 2)

    assert not result.ok
    assert result.error == "DNS name does not exist"


@pytest.mark.asyncio
async def test_dns_timeout_is_reported(monkeypatch) -> None:
    class FakeResolver:
        async def resolve(self, *args, **kwargs):
            raise TimeoutError

    monkeypatch.setattr(checks.dns.asyncresolver, "Resolver", lambda **kwargs: FakeResolver())
    result = await checks.check_dns("example.com", "A", 1)

    assert not result.ok
    assert result.error == "DNS query timed out"
