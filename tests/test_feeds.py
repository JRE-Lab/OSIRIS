import asyncio

import httpx
import pytest

from backend.core.config import settings
from backend.feeds import gdelt_feed, ofac_feed
from backend.feeds.ais_feed import AISFeed
from backend.feeds.gdelt_feed import GDELTFeed
from backend.feeds.ofac_feed import OFACFeed


@pytest.fixture
def fake_web(monkeypatch):
    """Answer the feeds' web requests from a function instead of the internet."""

    def install(module, handler):
        real = httpx.AsyncClient
        monkeypatch.setattr(
            module.httpx, "AsyncClient",
            lambda **kw: real(transport=httpx.MockTransport(handler), follow_redirects=kw.get("follow_redirects", False)),
        )

    return install


def test_made_up_ships_are_labelled(monkeypatch):
    monkeypatch.setattr(settings, "aisstream_api_key", "")
    feed = AISFeed()
    signals = asyncio.run(feed.run_cycle())
    assert signals and all(s["summary"].startswith("[SAMPLE]") and s["raw_data"]["sample"] for s in signals)
    assert feed.get_status().status == "sample"


def test_failed_feed_reports_an_error(fake_web):
    fake_web(gdelt_feed, lambda request: httpx.Response(429))
    feed = GDELTFeed()
    assert asyncio.run(feed.run_cycle()) == []
    assert feed.get_status().status == "error"


def test_ofac_follows_the_treasury_redirect(fake_web):
    def handler(request):
        if request.url.host == "www.treasury.gov":
            return httpx.Response(302, headers={"location": "https://example.test/sdn.csv"})
        return httpx.Response(200, text='1,"SAMPLE COMPANY",entity,"IRAN"\n')

    fake_web(ofac_feed, handler)
    signals = asyncio.run(OFACFeed().run_cycle())
    assert any("SAMPLE COMPANY" in s["summary"] for s in signals)
