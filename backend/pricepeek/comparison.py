"""Do not group title matches as identical products."""
from collections import defaultdict
from .match import valid_gtin, tokens
import re
import unicodedata

def retailer_key(value):
    return ' '.join(unicodedata.normalize('NFKC', str(value or '')).casefold().split())

def condition_key(value):
    key = retailer_key(value)
    if key.startswith(("https://schema.org/", "http://schema.org/")):
        key = key.rsplit("/", 1)[-1]
    aliases = {"newcondition": "new", "usedcondition": "used",
               "refurbishedcondition": "refurbished", "damagedcondition": "damaged"}
    return aliases.get(key, key) or "unknown"

def normalize_quantity(number):
    whole, _, fraction = number.partition('.')
    return (whole.lstrip('0') or '0') + ('.' + fraction.rstrip('0') if fraction.rstrip('0') else '')

def variant_signature(offer):
    name=retailer_key(offer.get('name'))
    words=tokens(name)
    suffixes=tuple(sorted(words & {'ultra','plus','pro','max','lite','mini','fe','refurbished','renewed','used'}))
    packs=tuple(sorted({int(n) for pair in re.findall(r'\bpack\s+of\s+(\d+)\b|\b(\d+)\s*(?:count|ct|pcs|pieces|pack)\b',name) for n in pair if n}))
    # Explicit storage and volume/weight evidence must agree; unknown is not equivalent.
    # Keep units distinct rather than guessing conversions (e.g. GB vs TB).
    capacities=tuple(sorted({(normalize_quantity(number), unit) for number,unit in re.findall(r'(?<![\w.])([0-9]+(?:\.[0-9]+)?)\s*(gb|tb|mb|kg|mg|ml|g|l)\b',name)}))
    return suffixes,packs,capacities

def assign_groups(offers):
    buckets=defaultdict(list)
    for offer in offers:
        offer.pop("comparison_group",None)
        gtin=str(offer.get("gtin") or "")
        if not valid_gtin(gtin) or not int(gtin):
            continue
        # GTINs of different lengths may represent the same item when zero padded.
        # Keep different explicitly reported variants/conditions separate.
        variant=retailer_key(offer.get("variant"))
        condition=condition_key(offer.get("condition"))
        key=(gtin.zfill(14),variant,condition,variant_signature(offer))
        buckets[key].append(offer)
    count=0
    for key,items in sorted(buckets.items()):
        # Never mix explicit retailer identities with unverified provider names.
        explicit = [x for x in items if retailer_key(x.get("retailer"))]
        eligible = explicit if explicit else [x for x in items if retailer_key(x.get("source"))]
        sources={retailer_key(x.get("retailer")) or retailer_key(x.get("source")) for x in eligible}
        if len(sources)<2:
            continue
        count+=1
        for item in eligible:
            item["comparison_group"]="gtin-"+str(count)
    return count
