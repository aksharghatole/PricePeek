import json
from fastapi.testclient import TestClient
from pricepeek.api import app
from pricepeek.extract import extract
from pricepeek.match import classify

def sample(**changes):
    product = {"@type":"Product", "name":"Logitech G304", "brand":{"name":"Logitech"},
               "offers":{"@type":"Offer","price":"2499.50","priceCurrency":"INR","url":"/p/123"}}
    product["offers"].update(changes)
    return '<script type="application/ld+json">'+json.dumps(product)+'</script>'

def test_extract():
    offer = extract(sample(), "https://example.com/search")[0]
    assert offer["price_paise"] == 249950
    assert offer["url"] == "https://example.com/p/123"
    assert classify("Logitech G304", offer) == "candidate"

def test_reject_invalid_prices_and_links():
    for changes in ({"price":"NaN"}, {"price":"-1"}, {"priceCurrency":"USD"}, {"url":"https://evil.example/p"}, {"@type":"AggregateOffer"}):
        assert extract(sample(**changes), "https://example.com/search") == []

def test_matching():
    assert classify("Galaxy S25 256GB", {"name":"Galaxy S25 128GB"}) == "different"
    assert classify("Logitech G304", {"name":"Logitech G304 case"}) == "different"
    assert classify("Logitech G304", {"name":"Logitech G304", "condition":"RefurbishedCondition"}) == "different"
    assert classify("4006381333931", {"name":"Item","gtin":"4006381333931"}) == "identifier_match"

def test_disabled_sources_never_invent_prices(monkeypatch):
    from pricepeek import crowcrowcrow
    monkeypatch.setenv('PRICEPEEK_CCC_DISABLED','1')
    with TestClient(app) as client:
        r = client.get("/v1/search", params={"q":"Logitech G304"})
        assert r.status_code == 200
        data = r.json()
        assert data["offers"] == []
        assert all(s["status"] == "not_validated" for s in data["sources"])
        assert client.get("/health").json()["enabled_sources"] == 0


def test_extract_all_schema_gtin_lengths():
    for field, code in (
        ("gtin8", "96385074"),
        ("gtin12", "012345678905"),
        ("gtin13", "4006381333931"),
        ("gtin14", "10012345678902"),
        ("gtin", "4006381333931"),
    ):
        product = {"@type":"Product", "name":"Example product", field:code,
                   "offers":{"@type":"Offer","price":"10.00","priceCurrency":"INR"}}
        html = '<script type="application/ld+json">'+json.dumps(product)+'</script>'
        result = extract(html, "https://example.com/search")
        assert len(result) == 1
        assert result[0]["gtin"] == code
        assert classify(code, result[0]) == "identifier_match"


def test_extract_prefers_specific_gtin_when_multiple_fields_are_present():
    product = {"@type":"Product", "name":"Example product",
               "gtin8":"96385074", "gtin13":"4006381333931",
               "offers":{"@type":"Offer","price":"10.00","priceCurrency":"INR"}}
    html = '<script type="application/ld+json">'+json.dumps(product)+'</script>'
    result = extract(html, "https://example.com/search")
    assert result[0]["gtin"] == "4006381333931"


def test_extract_accepts_schema_org_type_urls_and_type_arrays():
    product = {
        "@type": "https://schema.org/Product",
        "name": "Example product",
        "offers": {
            "@type": ["Thing", "http://schema.org/Offer"],
            "price": "10.00",
            "priceCurrency": "INR",
        },
    }
    html = '<script type="application/ld+json">'+json.dumps(product)+'</script>'
    result = extract(html, "https://example.com/search")
    assert len(result) == 1
    assert result[0]["name"] == "Example product"


def test_extract_rejects_unrelated_or_malformed_type_urls():
    for kind in (
        "https://evil.example/Product",
        "https://schema.org.evil.example/Product",
        "https://schema.org/Product?redirect=1",
    ):
        product = {
            "@type": kind,
            "name": "Example product",
            "offers": {"@type":"https://schema.org/Offer","price":"10.00","priceCurrency":"INR"},
        }
        html = '<script type="application/ld+json">'+json.dumps(product)+'</script>'
        assert extract(html, "https://example.com/search") == []


def test_extract_skips_malformed_preferred_gtin_and_falls_back_to_valid_value():
    product = {
        "@type": "Product",
        "name": "Example product",
        "gtin14": "not-a-gtin",
        "gtin13": "4006381333931",
        "offers": {"@type": "Offer", "price": "10.00", "priceCurrency": "INR"},
    }
    html = '<script type="application/ld+json">'+json.dumps(product)+'</script>'
    result = extract(html, "https://example.com/search")
    assert result[0]["gtin"] == "4006381333931"
    assert classify("4006381333931", result[0]) == "identifier_match"


def test_extract_does_not_accept_boolean_or_invalid_gtin_values():
    product = {
        "@type": "Product",
        "name": "Example product",
        "gtin14": True,
        "gtin13": "1234567890123",
        "offers": {"@type": "Offer", "price": "10.00", "priceCurrency": "INR"},
    }
    html = '<script type="application/ld+json">'+json.dumps(product)+'</script>'
    result = extract(html, "https://example.com/search")
    assert result[0]["gtin"] == ""


def test_safe_batch_isolates_provider_errors_without_swallowing_cancellation():
    import asyncio
    from pricepeek.api import safe_batch

    async def broken():
        raise RuntimeError("unexpected provider response")

    async def cancelled():
        raise asyncio.CancelledError()

    async def run():
        result = await safe_batch(broken(), "Example Store", "https://example.com/search")
        assert result == {
            "source": "Example Store",
            "status": "unavailable",
            "search_url": "https://example.com/search",
            "offers": [],
        }
        try:
            await safe_batch(cancelled(), "Example Store", "https://example.com/search")
        except asyncio.CancelledError:
            pass
        else:
            raise AssertionError("request cancellation must propagate")

    asyncio.run(run())


def test_search_cache_hit_refreshes_lru_recency():
    from time import monotonic
    from pricepeek import api

    api.cache.clear()
    api.cache["older"] = (monotonic(), {"query": "older", "offers": []})
    api.cache["recent"] = (monotonic(), {"query": "recent", "offers": []})
    try:
        with TestClient(api.app) as client:
            response = client.get("/v1/search", params={"q": "older"})
        assert response.status_code == 200
        assert response.json()["cached"] is True
        assert list(api.cache) == ["recent", "older"]
    finally:
        api.cache.clear()
