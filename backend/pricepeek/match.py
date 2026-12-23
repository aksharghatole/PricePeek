import re
import unicodedata

def tokens(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    # Treat common pack/storage spellings as equivalent without changing the unit.
    text = re.sub(r"(\d)\s+(gb|tb|mb|kg|mg|ml|g|l)\b", r"\1\2", text)
    return set(re.findall(r"[^\W_]+", text, flags=re.UNICODE))

def pack_counts(text):
    text=unicodedata.normalize("NFKC",text).casefold()
    # Common retailer hyphens, including non-breaking and en dashes.
    text=re.sub(r"[\u2010-\u2015\u2212]", "-", text)
    pattern=r"\bpack[\s-]+of[\s-]+([0-9]+)\b|\b([0-9]+)[\s-]*(?:counts?|ct|pcs|pieces|packs?)\b"
    # Canonical decimal strings avoid integer conversion of untrusted long titles.
    return {n.lstrip("0") or "0" for pair in re.findall(pattern,text) for n in pair if n}

def valid_gtin(code):
    return code.isascii() and code.isdigit() and len(code) in (8,12,13,14) and sum(int(n)*(3 if i%2 else 1) for i,n in enumerate(reversed(code)))%10==0

def condition_key(value):
    condition = unicodedata.normalize("NFKC", str(value or "")).strip().casefold().rstrip("/")
    if condition.startswith(("https://schema.org/", "http://schema.org/")):
        condition = condition.rsplit("/", 1)[-1]
    aliases = {
        "newcondition": "new", "new condition": "new",
        "usedcondition": "used", "used condition": "used",
        "refurbishedcondition": "refurbished", "refurbished condition": "refurbished",
        "damagedcondition": "damaged", "damaged condition": "damaged",
    }
    return aliases.get(condition, condition)


def classify(query, product):
    q = tokens(query)
    p = tokens(" ".join(str(product.get(k, "")) for k in ("name", "brand", "model", "gtin")))
    if not q or not q <= p:
        return "different"
    exclusions = {"case","cover","protector","compatible","refurbished","renewed","used","replica","skin"}
    if (p & exclusions) - q:
        return "different"
    condition = condition_key(product.get("condition"))
    if condition in {"used", "refurbished", "damaged"} and not q & {"used", "refurbished", "renewed", "damaged"}:
        return "different"
    # Conflicting package quantities override even an identifier match.
    requested=pack_counts(query)
    offered=pack_counts(str(product.get("name","")))
    if requested and offered and requested!=offered:
        return "different"
    gtin = str(product.get("gtin",""))
    if gtin in q and valid_gtin(gtin):
        return "identifier_match"
    # When a model identifier is in the query, do not silently include premium
    # or lite variants. Unqualified names remain candidates, never exact matches.
    model_query = any(re.search(r"[a-z]",t) and re.search(r"\d",t) and not re.fullmatch(r"\d+(gb|tb|mb|kg|mg|ml|g|l)",t) for t in q)
    if model_query and (p & {"ultra","plus","pro","max","lite","mini","fe"}) - q:
        return "different"
    return "candidate"
