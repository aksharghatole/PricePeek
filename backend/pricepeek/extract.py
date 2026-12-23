"""Conservative parsing of schema.org Product/Offer JSON-LD."""
import json
import re
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup
from .match import valid_gtin


def nodes(value):
    if isinstance(value, list):
        for item in value:
            yield from nodes(item)
    elif isinstance(value, dict):
        yield value
        if "@graph" in value:
            yield from nodes(value["@graph"])


def has_type(obj, name):
    kind = obj.get("@type", [])
    for candidate in kind if isinstance(kind, list) else [kind]:
        if candidate == name:
            return True
        if isinstance(candidate, str):
            parsed = urlsplit(candidate)
            if (parsed.scheme in ("http", "https") and
                    parsed.hostname == "schema.org" and
                    parsed.path.rstrip("/").rsplit("/", 1)[-1] == name and
                    not parsed.query and not parsed.fragment):
                return True
    return False


def schema_gtin(product):
    """Return the most specific checksum-valid GTIN, ignoring malformed fields."""
    for key in ("gtin14", "gtin13", "gtin12", "gtin8", "gtin"):
        value = product.get(key)
        if isinstance(value, (str, int)) and not isinstance(value, bool):
            code = str(value)
            if valid_gtin(code):
                return code
    return ""


def same_host(url, base):
    a, b = urlsplit(url), urlsplit(base)
    return (a.scheme == "https" and a.netloc == b.netloc and
            a.hostname is not None and a.username is None and a.password is None)


def extract(html, page_url):
    soup = BeautifulSoup(html, "html.parser")
    result = []
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            payload = json.loads(script.string or script.get_text())
        except (ValueError, TypeError, RecursionError):
            continue
        for product in nodes(payload):
            if not has_type(product, "Product"):
                continue
            name = product.get("name")
            if not isinstance(name, str) or not name.strip():
                continue
            brand = product.get("brand", "")
            if isinstance(brand, dict):
                brand = brand.get("name", "")
            offers = product.get("offers", [])
            for offer in offers if isinstance(offers, list) else [offers]:
                if not isinstance(offer, dict) or not has_type(offer, "Offer"):
                    continue
                if offer.get("priceCurrency") != "INR":
                    continue
                try:
                    price = Decimal(str(offer.get("price")))
                    if not price.is_finite() or not Decimal("0") < price <= Decimal("100000000"):
                        continue
                    if price != price.quantize(Decimal("0.01")):
                        continue
                except (InvalidOperation, ValueError):
                    continue
                link = offer.get("url") or product.get("url") or page_url
                if not isinstance(link, str):
                    continue
                link = urljoin(page_url, link)
                if not same_host(link, page_url):
                    continue
                result.append({
                    "name": name.strip()[:300], "brand": str(brand)[:100],
                    "model": str(product.get("mpn") or product.get("model") or "")[:100],
                    "gtin": schema_gtin(product),
                    "price_paise": int(price * 100), "currency": "INR",
                    "availability": str(offer.get("availability", "unknown")).split("/")[-1],
                    "condition": str(offer.get("itemCondition", "unknown")).split("/")[-1],
                    "url": link,
                })
    return result
