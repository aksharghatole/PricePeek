# Cross-retailer evidence record

Use one copy of this record for each candidate source and one comparison record for each proposed cross-retailer match. This is an audit worksheet, not evidence of approval. A blank field is unknown; do not infer it.

## Source authorization record

| Field | Evidence |
|---|---|
| Retailer legal/display name | |
| Canonical retailer domain | |
| Storefront / API endpoint | |
| Official documentation or terms URL | |
| Access model (anonymous, OAuth, API key, other) | |
| Explicit permission basis for automated access and intended use | |
| Redistribution / display permission, if applicable | |
| Rate limit and documented request budget | |
| Robots / access restrictions checked (date and paths) | |
| Redirect, login, CAPTCHA or anti-bot behavior | |
| Reviewer and review date | |
| Decision | Pending / approved for bounded test / link-only / rejected |
| Approval scope and expiry / re-review trigger | |

Do not activate a source while authorization, intended-use permission, or rate limits are unknown. Public reachability alone is not permission. Never work around access controls.

## Product observation record

Create one row per observation; preserve the raw provider payload separately where permitted.

| Field | Observation A | Observation B |
|---|---|---|
| Observation timestamp (UTC) | | |
| Actual retailer name shown on retailer page | | |
| Canonical retailer product URL / host | | |
| Provider / aggregator label | | |
| Product title | | |
| GTIN as reported | | |
| GTIN checksum and format validation | | |
| Variant / model / pack size | | |
| Condition | | |
| Currency and displayed amount | | |
| Price type (regular, sale, conditional, unknown) | | |
| Shipping / fees | | |
| Availability / stock | | |
| Location or market constraints | | |
| Direct retailer page manually checked? | | |
| Difference between observation and retailer page | | |

Do not convert unknown shipping, fees, availability, location or conditional pricing into zero or certainty. An observed listing price is not a checkout total.

## Cross-retailer identity review

- [ ] Both observations come from distinct actual retailer storefronts, not two providers or aggregators relabelling one retailer.
- [ ] Each actual retailer identity is supported by the product-page host and/or authoritative source metadata.
- [ ] The same valid GTIN is explicitly reported by both sources; no title-derived or inferred identifiers.
- [ ] Variant, pack size, model, condition and other reported distinguishing attributes are compatible.
- [ ] Duplicate listings from one retailer count only once.
- [ ] Observation timestamps and source attribution are retained.
- [ ] Unknown price components and availability are displayed as unknown.
- [ ] Manual retailer-page checks support the recorded observation.

**Decision:** Verified identifier match / Not a match / Inconclusive

**Reviewer notes and evidence links:**

## Reporting rules

A verified identifier match means the same valid identifier and compatible reported attributes were observed from two distinct, authorized retailer sources. It does not guarantee identical fulfilment, location-specific availability, checkout price, or product equivalence beyond the evidence recorded here. Keep unmatched listings separate. If no authorized overlapping GTIN is found, record the blocker and leave the source disabled; do not manufacture a positive example.
