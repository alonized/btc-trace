"""btc-trace: quick look at a bitcoin address: type, balance, history and who it paid / got paid by.

Uses the free mempool.space API (no key). Read-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timezone

__version__ = "0.1.0"
API = "https://mempool.space/api"
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _b58check(s: str) -> bytes | None:
    n = 0
    for c in s:
        if c not in B58:
            return None
        n = n * 58 + B58.index(c)
    raw = n.to_bytes(25, "big") if n.bit_length() <= 200 else None
    if raw is None:
        return None
    if hashlib.sha256(hashlib.sha256(raw[:-4]).digest()).digest()[:4] != raw[-4:]:
        return None
    return raw


def _bech32_ok(s: str) -> int | None:
    """Returns the bech32 constant (1 = bech32, 0x2bc830a3 = bech32m) if the checksum is valid."""
    s = s.lower()
    if "1" not in s:
        return None
    hrp, data = s.rsplit("1", 1)
    if hrp not in ("bc", "tb") or len(data) < 6 or any(c not in BECH32 for c in data):
        return None
    vals = [BECH32.index(c) for c in data]
    gen = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]
    chk = 1
    for v in [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp] + vals:
        b = chk >> 25
        chk = (chk & 0x1ffffff) << 5 ^ v
        for i in range(5):
            chk ^= gen[i] if (b >> i) & 1 else 0
    return chk if chk in (1, 0x2bc830a3) else None


def address_type(addr: str) -> str | None:
    if addr[:3].lower() in ("bc1", "tb1"):
        c = _bech32_ok(addr)
        if c is None:
            return None
        if addr[3].lower() == "p":
            return "taproot (P2TR)"
        return "native segwit (P2WPKH)" if len(addr) == 42 else "native segwit script (P2WSH)"
    raw = _b58check(addr)
    if raw is None:
        return None
    return {0x00: "legacy (P2PKH)", 0x05: "script / nested segwit (P2SH)", 0x6f: "testnet (P2PKH)", 0xc4: "testnet (P2SH)"}.get(raw[0])


def _get(path: str):
    req = urllib.request.Request(API + path, headers={"User-Agent": "btc-trace/0.1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def counterparties(addr: str, txs: list[dict]) -> tuple[Counter, Counter]:
    """Addresses that sent to / received from this one, weighted by tx count."""
    paid_by, paid_to = Counter(), Counter()
    for tx in txs:
        ins = {v.get("prevout", {}).get("scriptpubkey_address") for v in tx.get("vin", [])} - {None}
        outs = {v.get("scriptpubkey_address") for v in tx.get("vout", [])} - {None}
        if addr in ins:
            paid_to.update(outs - {addr})
        elif addr in outs:
            paid_by.update(ins)
    return paid_by, paid_to


def sats(n: int) -> str:
    return f"{n / 1e8:,.8f} BTC"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="btc-trace", description="look up a bitcoin address")
    ap.add_argument("address")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    a = ap.parse_args(argv)
    kind = address_type(a.address)
    if not kind:
        print("not a valid bitcoin address (bad checksum or format)", file=sys.stderr)
        return 2
    info = _get(f"/address/{a.address}")
    txs = _get(f"/address/{a.address}/txs")
    cs, ms = info["chain_stats"], info["mempool_stats"]
    bal = cs["funded_txo_sum"] - cs["spent_txo_sum"] + ms["funded_txo_sum"] - ms["spent_txo_sum"]
    times = [t["status"]["block_time"] for t in txs if t.get("status", {}).get("block_time")]
    by, to = counterparties(a.address, txs)
    res = {"address": a.address, "type": kind, "balance_sats": bal, "received_sats": cs["funded_txo_sum"],
           "tx_count": cs["tx_count"] + ms["tx_count"],
           "last_seen": datetime.fromtimestamp(max(times), timezone.utc).isoformat() if times else None,
           "received_from": by.most_common(a.top), "sent_to": to.most_common(a.top),
           "explorer": f"https://mempool.space/address/{a.address}"}
    if a.json:
        print(json.dumps(res, indent=2)); return 0
    print(f"\n{a.address}\n  type        {kind}\n  balance     {sats(bal)}\n  received    {sats(cs['funded_txo_sum'])}"
          f"\n  txs         {res['tx_count']}" + (f"\n  last tx     {res['last_seen'][:10]}" if res["last_seen"] else ""))
    for label, items in (("got from", res["received_from"]), ("sent to", res["sent_to"])):
        for i, (ad, n) in enumerate(items):
            print(f"  {label if i == 0 else '':<12}{ad}  ×{n}")
    print(f"  explorer    {res['explorer']}")
    if len(txs) >= 25:
        print("  (counterparties are from the latest 25 transactions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
