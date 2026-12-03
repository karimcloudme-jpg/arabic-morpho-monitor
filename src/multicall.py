import json, sys, urllib.request

sys.path.insert(0, ".")
from keccak import keccak256 as keccak  # project helper

MULTI = "0xcA11bde05977b3631167028862bE2a173976CA11"
SEL = keccak(b"tryAggregate(bool,(address,bytes)[])")[:4]
UA = {"Content-Type": "application/json", "User-Agent": "morpho-watch/1.0"}


def enc_calls(pairs, require_success=False):
    n = len(pairs)
    elems = []
    for addr, data in pairs:
        a = bytes.fromhex(addr[2:].rjust(64, "0"))
        d = bytes.fromhex(data[2:]) if data.startswith("0x") else data
        pad = d + b"\x00" * ((32 - len(d) % 32) % 32)
        # tuple (address target, bytes callData): bytes start at 64
        elems.append(a + (64).to_bytes(32, "big") + len(d).to_bytes(32, "big") + pad)
    offs, cur = [], 32 * n
    for e in elems:
        offs.append(cur)
        cur += len(e)
    body = n.to_bytes(32, "big") + b"".join(o.to_bytes(32, "big") for o in offs) + b"".join(elems)
    head = (1 if require_success else 0).to_bytes(32, "big") + (64).to_bytes(32, "big")
    return "0x" + (SEL + head + body).hex()


def decode_try(hexdata, n):
    h = hexdata[2:] if hexdata.startswith("0x") else hexdata
    w = [int(h[k:k + 64], 16) for k in range(0, len(h) - (len(h) % 64), 64)]
    out = []
    for i in range(n):
        base = 2 + w[2 + i] // 32
        succ = w[base]
        off = w[base + 1] // 32
        ln = w[base + off]
        val = w[base + off + 1] if ln >= 32 else None
        out.append((succ, val))
    return out


def rpc(method, params, urls):
    last = None
    for u in urls:
        try:
            b = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
            r = urllib.request.Request(u, data=b, headers=UA)
            j = json.load(urllib.request.urlopen(r, timeout=20))
            if "error" in j:
                raise RuntimeError(j["error"])
            return j["result"]
        except Exception as e:
            last = e
    raise last


if __name__ == "__main__":
    from fast_watch import load_watchlist
    mk = load_watchlist()
    ms = list(mk.values())
    pairs = [(m["oracle"], "0xa035b1fe") for m in ms]
    urls = ["https://base-rpc.publicnode.com", "https://1rpc.io/base"]
    out = rpc("eth_call", [{"to": MULTI, "data": enc_calls(pairs)}, "latest"], urls)
    res = decode_try(out, len(pairs))
    ok = sum(1 for s, v in res if s and v)
    print("markets", len(pairs), "| ok", ok, "| failed", len(pairs) - ok)
    print("failed:", [ms[i]["label"] for i, (s, v) in enumerate(res) if not (s and v)][:6])
    print(ms[0]["label"][:22], res[0][1])
