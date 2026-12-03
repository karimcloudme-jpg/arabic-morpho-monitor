#!/usr/bin/env python3
"""Aave v3 reader — same approach as morpho_reader.py, standard library only.

Every figure comes from eth_call on the Aave v3 Pool:
    getReserveData(address)  -> 15 words; we use the two APY rates
    aToken.totalSupply()     -> supplied (interest-bearing)
    variableDebtToken.totalSupply() -> borrowed

Utilization = borrowed / supplied, which is exactly what Aave's own UI shows.
"""

import json
import os
import sys
import urllib.request

RPC = os.environ.get("RPC_URL", "https://mainnet.base.org")
POOL = "0xA238Dd80C259a72e81d7e4664a9801593F98d1c5"  # Aave v3 Pool, Base

ASSETS = [
    ("USDC",   "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", 6),
    ("WETH",   "0x4200000000000000000000000000000000000006", 18),
    ("cbBTC",  "0xcbB7C0000aB88B473b1f5aFd9ef808440eed33Bf", 8),
    ("wstETH", "0xc1CBa3fCea344f92D9239c08C0568f6F2F0ee452", 18),
]

SECONDS_PER_YEAR = 31_536_000


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(RPC, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        out = json.load(r)
    if "error" in out:
        raise RuntimeError(out["error"])
    return out["result"]


def word(blob, i):
    raw = blob[2:]
    return int(raw[i * 64:(i + 1) * 64], 16)


def addr_from_word(w):
    return "0x" + format(w & ((1 << 160) - 1), "040x")


def call(to, data):
    return rpc("eth_call", [{"to": to, "data": data}, "latest"])


def ray_apy(rate_ray):
    """Aave publishes a per-second rate in ray (1e27). Compound it over a year."""
    if not rate_ray:
        return 0.0
    per_sec = rate_ray / 1e27 / SECONDS_PER_YEAR
    return ((1 + per_sec) ** SECONDS_PER_YEAR - 1) * 100


def read_asset(sym, token, dec):
    data = "0x35ea6a75" + token[2:].rjust(64, "0")
    res = call(POOL, data)
    a_token = addr_from_word(word(res, 8))
    v_debt = addr_from_word(word(res, 10))
    supply_apy = ray_apy(word(res, 2))
    borrow_apy = ray_apy(word(res, 4))

    supplied_raw = int(call(a_token, "0x18160ddd"), 16)
    borrowed_raw = int(call(v_debt, "0x18160ddd"), 16)

    supplied = supplied_raw / 10 ** dec
    borrowed = borrowed_raw / 10 ** dec
    util = (borrowed / supplied * 100) if supplied else 0.0
    return {
        "symbol": sym,
        "supplied": supplied,
        "borrowed": borrowed,
        "utilization": util,
        "supply_apy": supply_apy,
        "borrow_apy": borrow_apy,
        "a_token": a_token,
    }


def main():
    chain = int(rpc("eth_chainId", []), 16)
    block = int(rpc("eth_blockNumber", []), 16)
    print(f"Aave v3 · chainId {chain} · block {block} · pool {POOL}\n")
    print(f"{'asset':<8}{'supplied':>18}{'borrowed':>18}{'util':>8}{'supply APY':>12}{'borrow APY':>12}")
    for sym, token, dec in ASSETS:
        try:
            r = read_asset(sym, token, dec)
        except Exception as exc:  # noqa: BLE001
            print(f"{sym:<8}ERROR {type(exc).__name__}: {exc}")
            continue
        print(
            f"{r['symbol']:<8}{r['supplied']:>18,.2f}{r['borrowed']:>18,.2f}"
            f"{r['utilization']:>7.2f}%{r['supply_apy']:>11.2f}%{r['borrow_apy']:>11.2f}%"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
