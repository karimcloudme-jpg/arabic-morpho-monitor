#!/usr/bin/env python3
"""Liquidation logger for Morpho Blue on Base.

Polls eth_getLogs for the Liquidate event and appends every one to
liquidations.jsonl, then rewrites liquidations_summary.json (count, per-market
breakdown, last event, 24h count). Read-only: it never signs anything.

Backfill: starts at the block matching START_TS (default: when monitoring began)
and catches up to head in chunks, then keeps polling every POLL_S seconds.

Run once:      python3 liq_log.py --once
Continuous:    python3 liq_log.py            (systemd service morpho-liqlog)
Backfill more: python3 liq_log.py --since-days 30 --once
"""
import argparse
import json
import os
import sys
import time
import urllib.request

from keccak import keccak256

MORPHO = "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb"
RPCS = [
    os.environ.get("RPC_URL", ""),
    "https://base-rpc.publicnode.com",
    "https://base.gateway.tenderly.co",
    "https://mainnet.base.org",
]
RPCS = [u for u in RPCS if u]

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "liquidations.jsonl")
SUMMARY = os.path.join(HERE, "liquidations_summary.json")
CURSOR = os.path.join(HERE, "liq_cursor.json")

TOPIC = "0x" + keccak256(
    b"Liquidate(bytes32,address,address,uint256,uint256,uint256,uint256,uint256)"
).hex()

CHUNK = 2000
POLL_S = int(os.environ.get("POLL_S", "60"))
# 2026-12-02 19:44:37 +03:00 = when monitoring started
START_TS = int(os.environ.get("START_TS", "1796249275"))


def rpc(method, params, tries=4):
    last = None
    for i in range(tries):
        for url in RPCS:
            try:
                body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                                   "params": params}).encode()
                req = urllib.request.Request(url, data=body,
                                             headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    out = json.load(r)
                if "error" in out:
                    raise RuntimeError(out["error"].get("message", str(out["error"])))
                return out["result"]
            except Exception as exc:  # noqa: BLE001
                last = exc
                time.sleep(0.4 * (i + 1))
    raise RuntimeError(f"rpc {method} failed: {last}")


def block_at(ts):
    """Binary-search the first block whose timestamp >= ts."""
    lo, hi = 0, int(rpc("eth_blockNumber", []), 16)
    while lo < hi:
        mid = (lo + hi) // 2
        b = rpc("eth_getBlockByNumber", [hex(mid), False])
        if int(b["timestamp"], 16) < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


def get_logs(frm, to, tries=3):
    span = to - frm + 1
    try:
        return rpc("eth_getLogs", [{
            "address": MORPHO, "fromBlock": hex(frm), "toBlock": hex(to),
            "topics": [TOPIC],
        }])
    except Exception:
        if span <= 50 or tries <= 1:
            raise
        mid = frm + span // 2
        return get_logs(frm, mid - 1, tries - 1) + get_logs(mid, to, tries - 1)


def decode(lg, debts, colls):
    words = [lg["data"][2:][i:i + 64] for i in range(0, len(lg["data"][2:]), 64)]
    mid = lg["topics"][1]
    w = lambda i: int(words[i], 16) if i < len(words) else 0
    return {
        "block": int(lg["blockNumber"], 16),
        "ts": None,  # filled from block time in bulk pass
        "tx": lg["transactionHash"],
        "log_index": int(lg["logIndex"], 16),
        "market": mid,
        "label": debts.get(mid, mid[:10]),
        "caller": "0x" + lg["topics"][2][-40:],
        "borrower": "0x" + lg["topics"][3][-40:],
        "repaid_assets_raw": str(w(0)),
        "repaid_shares_raw": str(w(1)),
        "seized_assets_raw": str(w(2)),
        "bad_debt_assets_raw": str(w(3)),
        "bad_debt_shares_raw": str(w(4)),
    }


def load_seen():
    seen = set()
    if os.path.exists(LOG):
        with open(LOG, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                    seen.add((e["tx"], e["log_index"]))
                except Exception:
                    pass
    return seen


def market_labels():
    """marketId -> 'cbBTC/USDC 86%' from our own watchlist (no external API)."""
    out = {}
    for path in ("watchlist_all.json", "watchlist.json"):
        if os.path.exists(os.path.join(HERE, path)):
            try:
                wl = json.load(open(os.path.join(HERE, path), encoding="utf-8"))
                for m in wl.get("markets", []):
                    if m.get("market") and m.get("label"):
                        out[m["market"].lower()] = m["label"]
            except Exception:
                pass
    return out


def block_times(blocks):
    out = {}
    for b in sorted(set(blocks)):
        blk = rpc("eth_getBlockByNumber", [hex(b), False])
        out[b] = int(blk["timestamp"], 16)
    return out


def summarise():
    rows = []
    if os.path.exists(LOG):
        with open(LOG, encoding="utf-8") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    rows.sort(key=lambda r: (r["block"], r["log_index"]))
    now = int(time.time())
    by_market = {}
    for r in rows:
        by_market[r["label"]] = by_market.get(r["label"], 0) + 1
    by_caller = {}
    for r in rows:
        by_caller[r["caller"]] = by_caller.get(r["caller"], 0) + 1
    out = {
        "updated": now,
        "updated_human": time.strftime("%Y-%m-%d %H:%M:%S"),
        "count": len(rows),
        "count_24h": sum(1 for r in rows if r["ts"] and now - r["ts"] <= 86400),
        "count_7d": sum(1 for r in rows if r["ts"] and now - r["ts"] <= 7 * 86400),
        "first": rows[0] if rows else None,
        "last": rows[-1] if rows else None,
        "by_market": dict(sorted(by_market.items(), key=lambda kv: -kv[1])),
        "top_callers": dict(sorted(by_caller.items(), key=lambda kv: -kv[1])[:5]),
        "topic": TOPIC,
    }
    tmp = SUMMARY + ".tmp"
    json.dump(out, open(tmp, "w", encoding="utf-8"), indent=1)
    os.replace(tmp, SUMMARY)
    return out


def scan(start_block, end_block, labels, seen, fh):
    added = 0
    b = start_block
    pending = []
    while b <= end_block:
        to = min(b + CHUNK - 1, end_block)
        logs = get_logs(b, to)
        for lg in logs:
            rec = decode(lg, labels, None)
            key = (rec["tx"], rec["log_index"])
            if key in seen:
                continue
            seen.add(key)
            pending.append(rec)
            added += 1
        b = to + 1
    if pending:
        times = block_times([r["block"] for r in pending])
        for r in pending:
            r["ts"] = times.get(r["block"])
            r["time"] = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(r["ts"])) + "Z"
            label = labels.get(r["market"].lower())
            if label:
                r["label"] = label
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        fh.flush()
    return added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--since-days", type=float, default=None)
    ap.add_argument("--start-block", type=int, default=None)
    a = ap.parse_args()

    labels = market_labels()
    head = int(rpc("eth_blockNumber", []), 16)
    cur = {}
    if os.path.exists(CURSOR):
        try:
            cur = json.load(open(CURSOR))
        except Exception:
            cur = {}

    if a.start_block:
        start = a.start_block
    elif a.since_days:
        start = block_at(int(time.time() - a.since_days * 86400))
    elif cur.get("next_block"):
        start = cur["next_block"]
    else:
        start = block_at(START_TS)

    if start > head:
        start = head

    seen = load_seen()
    with open(LOG, "a", encoding="utf-8") as fh:
        n = scan(start, head, labels, seen, fh)
    json.dump({"next_block": head + 1, "updated": int(time.time())},
              open(CURSOR, "w"), indent=1)

    s = summarise()
    print(f"scanned {start}..{head}  new={n}  total={s['count']}  24h={s['count_24h']}")

    if a.once:
        return
    while True:
        time.sleep(POLL_S)
        try:
            head = int(rpc("eth_blockNumber", []), 16)
            start = cur_next = int(json.load(open(CURSOR))["next_block"])
            if head >= start:
                labels = market_labels() or labels
                with open(LOG, "a", encoding="utf-8") as fh:
                    n = scan(start, head, labels, seen, fh)
                json.dump({"next_block": head + 1, "updated": int(time.time())},
                          open(CURSOR, "w"), indent=1)
                s = summarise()
                print(f"{time.strftime('%H:%M:%S')} +{n} total={s['count']} 24h={s['count_24h']}")
        except Exception as exc:  # noqa: BLE001
            print("poll error:", type(exc).__name__, exc)


if __name__ == "__main__":
    sys.exit(main())
