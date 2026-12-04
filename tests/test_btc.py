from btc_trace import address_type, counterparties


def test_known_addresses():
    assert address_type("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa") == "legacy (P2PKH)"          # genesis
    assert address_type("3J98t1WpEZ73CNmQviecrnyiWrnqRhWNLy") == "script / nested segwit (P2SH)"
    assert address_type("bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq") == "native segwit (P2WPKH)"
    assert address_type("bc1p5d7rjq7g6rdk2yhzks9smlaqtedr4dekq08ge8ztwac72sfr9rusxg3297") == "taproot (P2TR)"


def test_bad_checksums():
    assert address_type("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNb") is None
    assert address_type("bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdx") is None
    assert address_type("hello") is None


def test_counterparties():
    me = "bc1me"
    txs = [
        {"vin": [{"prevout": {"scriptpubkey_address": "A"}}], "vout": [{"scriptpubkey_address": me}]},
        {"vin": [{"prevout": {"scriptpubkey_address": "A"}}], "vout": [{"scriptpubkey_address": me}, {"scriptpubkey_address": "A"}]},
        {"vin": [{"prevout": {"scriptpubkey_address": me}}], "vout": [{"scriptpubkey_address": "B"}, {"scriptpubkey_address": me}]},
    ]
    by, to = counterparties(me, txs)
    assert by == {"A": 2} and to == {"B": 1}
