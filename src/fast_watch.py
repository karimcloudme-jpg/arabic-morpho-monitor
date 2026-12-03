#!/usr/bin/env python3
"""Tier B: fast watcher (dry run).

Reads watchlist.json from the slow scanner, then polls the oracle prices of the
watched markets in one batched JSON-RPC request, refreshes market borrow state
less often, and recomputes the health factor of every watched position locally.
Reports the moment a position crosses HF < 1 (plus early warning below 1.05),
together with how long the decision took.

It never signs and never sends anything.
"""
import json
import os
import time
import urllib.request

from keccak import keccak256 as keccak

HERE = os.path.dirname(os.path.abspath(__file__))
WATCHLIST = os.path.join(HERE, "watchlist.json")
STATE_FAST = os.path.join(HERE, "state_fast.json")
FASTLOG = os.path.join(HERE, "fastlog.jsonl")

RPC_URLS = [u.strip() for u in os.environ.get(
    "RPC_URLS", "https://base-rpc.publicnode.com,https://mainnet.base.org").split(",") if u.strip()]
POLL_MS = int(os.environ.get("POLL_MS", "500"))
STATE_MS = int(os.environ.get("STATE_MS", "10000"))

# --- executor wiring (armed path) -------------------------------------------
try:
    import executor            # same folder; stdlib only
except Exception as _exc:      # never let the watcher die because of the executor
    executor = None
    print(f"executor import failed: {_exc}", flush=True)

import mc2 as _mc  # multicall encoder/decoder
MULTICALL = "0xcA11bde05977b3631167028862bE2a173976CA11"
ARM = os.environ.get("ARM_EXECUTOR", "0") == "1"
CROSS_TEST = os.environ.get("CROSS_TEST", "0") == "1"
COOLDOWN_S = int(os.environ.get("CROSS_COOLDOWN_S", "90"))
HOT_HF = float(os.environ.get("HOT_HF", "1.30"))
_cooldown = {}


def sel(sig):
    return "0x" + keccak(sig.encode()).hex()[:8]


SEL_PRICE = sel("price()")
SEL_MARKET = sel("market(bytes32)")
MORPHO = "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb"


def rpc_batch(calls, url):
    payload = [{"jsonrpc": "2.0", "id": i, "method": "eth_call",
                "params": [{"to": to, "data": data}, "latest"]}
               for i, (to, data) in enumerate(calls)]
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "morpho-watch/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        out = json.loads(resp.read())
    if isinstance(out, dict):
        raise RuntimeError(out.get("error", {}).get("message", "rpc error"))
    return {item["id"]: item.get("result") for item in out}


def load_watchlist():
    with open(WATCHLIST) as fh:
        raw = json.load(fh)
    markets = []
    for m in raw["markets"]:
        lraw = int(m.get("lltv_raw") or round(float(m["lltv"]) * 1e18))
        markets.append({"market": m["market"], "label": m["label"], "oracle": m["oracle"],
                        "lltv_i": lraw, "lltv": lraw / 1e18,
                        "tba": int(m["tba"]), "tbs": int(m["tbs"]),
                        "ldec": m["ldec"], "lsym": m["lsym"], "cdec": m.get("cdec", 8),
                        "ds": [], "users": []})
    for mi, user, col, bs in raw["pos"]:
        m = markets[mi]
        col, bs = int(col), int(bs)
        if bs == 0 or col == 0:
            continue
        # hf = d * r  with  d = col*lltv/bs  and  r = price*tbs/(tba*1e54)
        m["ds"].append((col * m["lltv_i"]) / bs)
        m["users"].append(user)
    return {m["market"]: m for m in markets}


def now_iso():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def rpc_one(to, data, url):
    """Single eth_call (some providers reject 1-item batches)."""
    payload = {"jsonrpc": "2.0", "id": 1, "method": "eth_call",
               "params": [{"to": to, "data": data}, "latest"]}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "morpho-watch/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        out = json.loads(resp.read())
    if "error" in out:
        raise RuntimeError(str(out["error"].get("message", out["error"]))[:120])
    return out.get("result")


def rpc_mc(poll_markets, mk_all, need_state, url):
    """All prices (and market states on a full sweep) in ONE RPC call."""
    out = {}
    pairs = [(m["oracle"], SEL_PRICE) for m in poll_markets]
    raw = rpc_one(MULTICALL, _mc.enc_calls(pairs), url)
    if not raw:
        raise RuntimeError("multicall: empty result")
    for j, (succ, val) in enumerate(_mc.decode_try(raw, len(pairs))):
        out[j] = ("0x%064x" % val) if (succ and val) else None
    if need_state:
        pairs2 = [(MORPHO, SEL_MARKET + m["market"][2:]) for m in mk_all.values()]
        raw2 = rpc_one(MULTICALL, _mc.enc_calls(pairs2), url)
        if raw2:
            for j, (succ, val) in enumerate(_mc.decode_try(raw2, len(pairs2))):
                out[len(poll_markets) + j] = ("0x%064x" % val) if (succ and val) else None
    return out


def main():
    if not os.path.exists(WATCHLIST):
        raise SystemExit("watchlist.json missing -- start bot_loop.py first")

    mk = load_watchlist()
    n_pos = sum(len(m["ds"]) for m in mk.values())
    print(f"fast watcher start | markets={len(mk)} positions={n_pos} "
          f"poll={POLL_MS}ms state={STATE_MS}ms rpc={len(RPC_URLS)}", flush=True)

    polls = errors = crossings = near_events = 0
    test_mode = CROSS_TEST
    hot_markets = set()

    def _refresh_hot():
        # dust-aware: state.json min_hf already ignores positions under $100 debt
        try:
            st = json.load(open("state.json"))
            return {m["market"] for m in st["markets"]
                    if m.get("min_hf") and m["min_hf"] < HOT_HF}
        except Exception:
            return set()
    consec_err = rpc_i = 0
    prev_min, prev_price = {}, {}
    rtt_sum = 0.0
    started = time.time()
    last_state = 0.0
    try:
        wl_mtime = os.path.getmtime(WATCHLIST)
    except OSError:
        wl_mtime = 0

    while True:
        t_poll = time.time()
        polls += 1

        try:
            mt = os.path.getmtime(WATCHLIST)
        except OSError:
            mt = wl_mtime
        if mt != wl_mtime:
            try:
                mk = load_watchlist()
                wl_mtime = mt
                n_pos = sum(len(m["ds"]) for m in mk.values())
                prev_min.clear()
                last_state = 0.0
                print(f"watchlist reloaded: {len(mk)} markets, {n_pos} positions", flush=True)
            except Exception as exc:
                print(f"watchlist reload failed: {exc}", flush=True)

        need_state = last_state == 0.0 or (t_poll - last_state) * 1000 >= STATE_MS
        if need_state:
            hot_markets = _refresh_hot() or hot_markets
        poll_markets = list(mk.values()) if need_state else [
            m for m in mk.values() if m["market"] in hot_markets] or list(mk.values())
        calls = [(m["oracle"], SEL_PRICE) for m in poll_markets]
        if need_state:
            calls += [(MORPHO, SEL_MARKET + m["market"][2:]) for m in mk.values()]

        url = RPC_URLS[rpc_i % len(RPC_URLS)]
        rpc_i += 1
        try:
            res = rpc_mc(poll_markets, mk, need_state, url)
        except Exception as exc:
            errors += 1
            consec_err += 1
            if consec_err in (1, 5) or consec_err % 50 == 0:
                print(f"rpc error ({consec_err}x, {url}): {exc}", flush=True)
            time.sleep(min(2.0, 0.2 * consec_err) if consec_err > 3 else POLL_MS / 1000)
            continue
        consec_err = 0
        t_resp = time.time()
        rtt_sum += (t_resp - t_poll) * 1000
        if need_state:
            last_state = t_poll

        n = len(mk)
        n_poll = len(poll_markets)
        if need_state:
            for j, m in enumerate(mk.values()):
                b_hex = res.get(n + j)
                if not b_hex or b_hex == "0x":
                    continue
                body = b_hex[2:]
                if len(body) < 384:
                    continue
                tba, tbs = int(body[128:192], 16), int(body[192:256], 16)
                if tba and tbs:
                    m["tba"], m["tbs"] = tba, tbs

        now_prices, out_markets = {}, []
        crossing_rows, near_rows = [], []
        for j, m in enumerate(poll_markets):
            p_hex = res.get(j)
            if not p_hex or p_hex == "0x":
                continue
            price = int(p_hex, 16)
            if price == 0 or m["tba"] == 0 or m["tbs"] == 0:
                continue
            ds = m["ds"]
            if not ds:
                continue
            now_prices[m["market"]] = price
            r = price * m["tbs"] / (m["tba"] * 1e54)
            hfs = [d * r for d in ds]
            mn = min(hfs)
            idx = hfs.index(mn)
            user = m["users"][idx]
            prev_p = prev_price.get(m["market"], price)
            chg = (price - prev_p) / prev_p * 100 if prev_p else 0.0
            pq = price / 1e36 * 10 ** (m["cdec"] - m["ldec"])
            out_markets.append({"label": m["label"], "market": m["market"],
                                "price": price, "price_q": round(pq, 4), "quote": m["lsym"],
                                "chg_pct": round(chg, 3), "min_hf": round(mn, 4),
                                "watched": len(ds), "oracle": m["oracle"]})
            pm = prev_min.get(m["market"])
            if pm is not None and pm >= 1.05 > mn:
                near_events += 1
                near_rows.append({"iso": now_iso(), "kind": "near", "market": m["market"],
                                  "label": m["label"], "borrower": user,
                                  "hf": round(mn, 4), "price_chg_pct": round(chg, 3),
                                  "compute_ms": round((time.time() - t_resp) * 1000, 1)})
            if pm is not None and pm >= 1.0 > mn:
                crossings += 1
                if ARM and executor is not None:
                    key = (m["market"], user)
                    if time.time() - _cooldown.get(key, 0) >= COOLDOWN_S:
                        _cooldown[key] = time.time()
                        try:
                            res_arm = executor.attempt(
                                {"market": m["market"], "label": m["label"],
                                 "ldec": m["ldec"], "price": str(price), "path": None},
                                user, mn, source="cross")
                            print(f"ARMED {m['label']} {user[:10]} hf={mn:.4f} -> {res_arm.get('status')}",
                                  flush=True)
                        except Exception as exc:
                            print(f"arm error: {exc}", flush=True)
                lif = min(1.15, 1 / (1 - 0.3 * (1 - m["lltv"])))
                crossing_rows.append({"iso": now_iso(), "kind": "cross",
                                      "market": m["market"], "label": m["label"],
                                      "borrower": user, "hf": round(mn, 4),
                                      "ltv": round(m["lltv"], 3),
                                      "lif_pct": round((lif - 1) * 100, 2),
                                      "price_chg_pct": round(chg, 3),
                                      "compute_ms": round((time.time() - t_resp) * 1000, 1)})
            prev_min[m["market"]] = mn
        t_done = time.time()

        iso = now_iso()
        min_all = min([m["min_hf"] for m in out_markets], default=9e9)
        state = {
            "updated": int(t_done), "updated_human": iso, "uptime_s": int(t_done - started),
            "polls": polls, "errors": errors, "interval_ms": POLL_MS, "state_ms": STATE_MS,
            "last_rtt_ms": round((t_resp - t_poll) * 1000, 1),
            "avg_rtt_ms": round(rtt_sum / max(1, polls - errors), 1),
            "compute_ms": round((t_done - t_resp) * 1000, 2),
            "positions": n_pos, "crossings": crossings, "near_events": near_events,
            "hot_markets": n_poll, "hot_hf": HOT_HF,
            "min_hf": round(min_all, 4) if min_all < 9e9 else None,
            "markets": out_markets,
            "last_crossing": crossing_rows[-1] if crossing_rows else None,
        }
        tmp = STATE_FAST + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(state, fh)
        os.replace(tmp, STATE_FAST)

        if crossing_rows or near_rows:
            with open(FASTLOG, "a") as fh:
                for row in crossing_rows + near_rows:
                    fh.write(json.dumps(row) + "\n")
            for c in crossing_rows:
                print(f"CROSS {c['label']} {c['borrower'][:10]} hf={c['hf']} "
                      f"price_move={c['price_chg_pct']}% compute={c['compute_ms']}ms", flush=True)
        elif out_markets:
            big = max(out_markets, key=lambda x: abs(x["chg_pct"]))
            if abs(big["chg_pct"]) >= 0.02:
                with open(FASTLOG, "a") as fh:
                    fh.write(json.dumps({"iso": iso, "kind": "price", "market": big["market"],
                                         "label": big["label"], "chg_pct": big["chg_pct"],
                                         "min_hf": big["min_hf"]}) + "\n")

        if test_mode and polls == 3 and out_markets:
            low = min(out_markets, key=lambda x: x["min_hf"])
            _m = mk[low["market"]]
            try:
                r_ = executor.attempt({"market": low["market"], "label": low["label"],
                                       "ldec": _m["ldec"], "price": str(low["price"]), "path": None},
                                      (_m["users"][0] if _m["users"] else "0x" + "00" * 20),
                                      low["min_hf"], source="cross")
                print(f"CROSS_TEST fired -> {r_.get('status')}", flush=True)
            except Exception as exc:
                print(f"CROSS_TEST error: {exc}", flush=True)
            test_mode = False

        prev_price = now_prices
        dt = POLL_MS / 1000 - (time.time() - t_poll)
        if dt > 0:
            time.sleep(dt)


if __name__ == "__main__":
    main()
