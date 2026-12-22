from pricepeek.comparison import assign_groups

def offer(source,**extra):
    return {"gtin":"4006381333931","source":source,"name":"Example X100","condition":"unknown",**extra}

def test_cross_store_only():
    items=[offer("A"),offer("B"),offer("A",variant="red"),offer("C",condition="UsedCondition")]
    assert assign_groups(items)==1
    assert items[0]["comparison_group"]==items[1]["comparison_group"]
    assert "comparison_group" not in items[2] and "comparison_group" not in items[3]

def test_title_and_same_retailer_not_enough():
    items=[offer("A",gtin=""),offer("B",gtin=""),offer("C"),offer("c")]
    assert assign_groups(items)==0
    assert all("comparison_group" not in x for x in items)

def test_zero_padding_and_invalid():
    items=[offer("A"),offer("B",gtin="04006381333931"),offer("C",gtin="4006381333932")]
    assert assign_groups(items)==1
    assert "comparison_group" not in items[2]

def test_conflicting_title_variants_even_with_same_gtin():
    items=[offer("A"),offer("B"),offer("C",name="Example X100 Pro"),offer("D",name="Example X100 pack of 2"),offer("E",name="Example X100 refurbished")]
    assert assign_groups(items)==1
    assert all("comparison_group" not in x for x in items[2:])

def test_equivalent_explicit_pack_counts():
    items=[offer("A",name="Example X100 pack of 2"),offer("B",name="Example X100 2 pcs"),offer("C",name="Example X100 3 pack"),offer("D",name="Example X100")]
    assert assign_groups(items)==1
    assert items[0]["comparison_group"]==items[1]["comparison_group"]
    assert all("comparison_group" not in x for x in items[2:])

def test_same_explicit_retailer_across_providers_is_not_cross_store():
    items=[offer("Provider A",retailer="Shop"),offer("Provider B",retailer=" shop ")]
    assert assign_groups(items)==0
    assert all("comparison_group" not in x for x in items)

def test_distinct_explicit_retailers_from_one_provider():
    items=[offer("Provider A",retailer="Shop A"),offer("Provider A",retailer="Shop B")]
    assert assign_groups(items)==1


def test_mixed_retailer_evidence_cannot_create_cross_store_group():
    items=[offer("Provider A",retailer="Shop"),offer("Provider B")]
    assert assign_groups(items)==0
    assert all("comparison_group" not in x for x in items)

def test_explicit_cross_store_group_excludes_unknown_retailer():
    items=[offer("Provider A",retailer="Shop A"),offer("Provider A",retailer="Shop B"),offer("Provider C")]
    assert assign_groups(items)==1
    assert items[0]["comparison_group"]==items[1]["comparison_group"]
    assert "comparison_group" not in items[2]


def test_retailer_unicode_and_whitespace_aliases():
    items=[offer("Provider A",retailer="Shop  One"),offer("Provider B",retailer="Ｓｈｏｐ One")]
    assert assign_groups(items)==0
    assert all("comparison_group" not in x for x in items)


def test_legacy_group_excludes_offers_without_source_identity():
    items=[offer("A"),offer("B"),offer("  "),offer(None)]
    items[2]["comparison_group"]="stale"
    assert assign_groups(items)==1
    assert items[0]["comparison_group"]==items[1]["comparison_group"]
    assert all("comparison_group" not in x for x in items[2:])


def test_condition_aliases_preserve_distinct_product_conditions():
    items=[offer("A",condition="NewCondition"),offer("B",condition="https://schema.org/NewCondition"),offer("C",condition="new"),offer("D",condition="used"),offer("E",condition="refurbished"),offer("F",condition=" ")]
    assert assign_groups(items)==1
    assert len({x["comparison_group"] for x in items[:3]})==1
    assert all("comparison_group" not in x for x in items[3:])


def test_explicit_variant_uses_unicode_and_whitespace_normalization():
    items=[offer("A",variant="  Red  Matte  "), offer("B",variant="ＲＥＤ MATTE"), offer("C",variant="Red Gloss"), offer("D",variant="")]
    assert assign_groups(items)==1
    assert items[0]["comparison_group"]==items[1]["comparison_group"]
    assert all("comparison_group" not in item for item in items[2:])


def test_fullwidth_title_variants_and_pack_counts():
    items=[offer('A'),offer('B'),offer('C',name='Example X100 ＰＲＯ'),offer('D',name='Example X100 pack of ２'),offer('E',name='Example X100 2 pcs')]
    assert assign_groups(items)==2
    assert items[0]['comparison_group']==items[1]['comparison_group']
    assert items[3]['comparison_group']==items[4]['comparison_group']
    assert items[0]['comparison_group']!=items[3]['comparison_group']
    assert 'comparison_group' not in items[2]


def test_explicit_capacity_keeps_same_gtin_variants_separate():
    items=[offer('A',name='Example X100 128GB'),offer('B',name='Example X100 １２８ GB'),offer('C',name='Example X100 256GB'),offer('D'),offer('E',name='Example X100 128GB 8GB RAM')]
    assert assign_groups(items)==1
    assert items[0]['comparison_group']==items[1]['comparison_group']
    assert all('comparison_group' not in item for item in items[2:])


def test_decimal_capacity_and_distinct_units():
    items=[offer('A',name='Example 1.50 L'),offer('B',name='Example 01.5L'),offer('C',name='Example 1500 mL'),offer('D',name='Example 1.0 L')]
    assert assign_groups(items)==1
    assert items[0]['comparison_group']==items[1]['comparison_group']
    assert all('comparison_group' not in item for item in items[2:])


def test_hyphenated_pack_markers_and_long_counts():
    items=[offer('A',name='Example X100 2-pack'),offer('B',name='Example X100 pack-of-02'),offer('C',name='Example X100 ２‑pack'),offer('D',name='Example X100 3-pack'),offer('E'),offer('F',name='Example X100 pack of '+ '9'*5000)]
    assert assign_groups(items)==1
    assert len({x['comparison_group'] for x in items[:3]})==1
    assert all('comparison_group' not in x for x in items[3:])


def test_pack_conflict_overrides_identifier_match():
    from pricepeek.match import classify, pack_counts
    assert pack_counts('pack-of-02')==pack_counts('２‑pack')=={'2'}
    item=offer('A',name='Example X100 2-pack or 3-pack')
    assert classify('4006381333931 2-pack',item)=='different'
    assert classify('4006381333931 2-pack',offer('A',name='Example X100 2-pack'))=='identifier_match'


def test_distinct_valid_gtins_never_share_a_comparison_group():
    # Both identifiers are checksum-valid, but identify different products.
    items=[
        offer("Store A",gtin="4006381333931"),
        offer("Store B",gtin="4006381333931"),
        offer("Store C",gtin="5901234123457"),
        offer("Store D",gtin="5901234123457"),
    ]
    assert assign_groups(items)==2
    assert items[0]["comparison_group"]==items[1]["comparison_group"]
    assert items[2]["comparison_group"]==items[3]["comparison_group"]
    assert items[0]["comparison_group"]!=items[2]["comparison_group"]


def test_human_readable_condition_labels_match_schema_aliases():
    items=[
        offer("A",condition="New"),
        offer("B",condition="New Condition"),
        offer("C",condition="https://schema.org/NewCondition"),
        offer("D",condition="Used Condition"),
        offer("E",condition="https://schema.org/UsedCondition"),
        offer("F",condition="Refurbished Condition"),
        offer("G",condition="Damaged Condition"),
    ]
    assert assign_groups(items)==2
    assert len({items[i]["comparison_group"] for i in (0,1,2)})==1
    assert items[3]["comparison_group"]==items[4]["comparison_group"]
    assert items[3]["comparison_group"]!=items[0]["comparison_group"]
    assert all("comparison_group" not in items[i] for i in (5,6))
