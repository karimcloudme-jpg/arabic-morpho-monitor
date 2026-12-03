#!/usr/bin/env python3
"""Arabic Morpho Monitor — standalone reader.

Reads the Morpho Blue market state directly from an EVM RPC, with no
dependencies beyond the Python standard library. Every number printed here
comes from a single eth_call; nothing is scraped or estimated.

Usage:
    python3 morpho_reader.py                       # Base mainnet, built-in markets
    RPC_URL=https://... python3 morpho_reader.py    # any Morpho deployment

Morpho market struct (Blue):
    supplyAssets (uint128) supplyShares (uint128)
    borrowAssets (uint128) borrowShares (uint128)
    lastUpdate   (uint128) fee          (uint128)

Selector market(bytes32) = 0x5c60e39a
"""

import json
import os
import sys
import urllib.request

MORPHO = "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb"  # Base mainnet
RPC = os.environ.get("RPC_URL", "https://mainnet.base.org")

# A handful of real Base markets: marketId -> (label, loan decimals, collateral decimals, lltv%)
MARKETS = {
    "0x5c60e39a": "see data/markets.json for the full tracked list",
}


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(
        RPC, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        out = json.load(r)
    if "error" in out:
        raise RuntimeError(out["error"])
    return out["result"]


def word(hexblob, index):
    """Extract the index-th 32-byte word from a hex blob (0x-prefixed)."""
    raw = hexblob[2:]
    return int(raw[index * 64:(index + 1) * 64], 16)


def read_market(market_id):
    data = "0x5c60e39a" + market_id[2:].rjust(64, "0")
    res = rpc("eth_call", [{"to": MORPHO, "data": data}, "latest"])
    vals = [word(res, i) for i in range(6)]
    return {
        "supply_assets": vals[0],
        "supply_shares": vals[1],
        "borrow_assets": vals[2],
        "borrow_shares": vals[3],
        "last_update": vals[4],
        "fee": vals[5],
    }


def main():
    markets = json.load(open("data/markets.json", encoding="utf-8")) if os.path.exists(
        "data/markets.json"
    ) else []
    if not markets:
        print("data/markets.json not found — nothing to read.")
        return 1

    chain = int(rpc("eth_chainId", []), 16)
    block = int(rpc("eth_blockNumber", []), 16)
    print(f"chainId {chain}  block {block}  rpc {RPC}\n")

    for m in markets:
        mid, label = m["market"], m["label"]
        ldec = int(m.get("ldec", 6))
        try:
            s = read_market(mid)
        except Exception as exc:  # noqa: BLE001 - report verbatim, never invent
            print(f"{label:<28} ERROR {type(exc).__name__}: {exc}")
            continue
        supply = s["supply_assets"] / 10 ** ldec
        borrow = s["borrow_assets"] / 10 ** ldec
        util = (borrow / supply * 100) if supply else 0.0
        lltv = int(m.get("lltv_raw", 0)) / 1e16
        print(
            f"{label:<28} supply {supply:>18,.2f}  borrow {borrow:>18,.2f}  "
            f"util {util:6.2f}%  lltv {lltv:5.2f}%  ts {s['last_update']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
