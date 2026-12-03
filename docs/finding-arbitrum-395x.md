# Finding: a 395× discrepancy in published Morpho data on Arbitrum

**Date of measurement:** 2026-12-03
**Chain:** Arbitrum One (chainId 42161)
**Contract:** `0x6c247b1F6182318877311737BaC0844bAa518F5e` — exposes the Morpho Blue interface (`market(bytes32)`, selector `0x5c60e39a`), `eth_getCode` = 15,582 bytes.

---

## What the chain said

Decoding the returned struct (six `uint128` words: `supplyAssets`, `supplyShares`, `borrowAssets`, `borrowShares`, `lastUpdate`, `fee`) across the 15 markets on that address:

| Metric | Value |
|---|---|
| Largest single market, borrow side | **$45,474,741,305** (loan token, 6 decimals) |
| Sum of borrow across 15 markets | **$45,854,367,847** |
| `lastUpdate` | 1,796,243,365 — recent, not stale |
| Token decimals cross-check | 15/15 match the Morpho API ⇒ decoding is correct |

Nothing about the decode is broken: field order is right, decimals agree, timestamps advance. The numbers are *read* correctly and are still impossible.

## What independent sources said

| Source | Morpho on Arbitrum | All chains |
|---|---|---|
| DefiLlama (protocol API) | supplied **$167.7 M**, borrowed **$116.2 M** | borrowed **$4.85 B** across 93 chains |

## The gap

```
45,854,367,847 ÷ 116,152,154 = 394.8×
```

Two independent consequences, either of which is decisive:

1. **395× the real Arbitrum market.** A single address cannot hold 395 times the protocol's Arbitrum activity.
2. **9.5× the entire protocol.** The measured value is nearly ten times the borrowed amount of Morpho **on every chain combined** ($4.85B).

## Conclusion

The address at `0x6c24…8F5e` is **not a production-representative deployment** — most plausibly a test/mock deployment (or a fork) that an indexer associates with Arbitrum. Operating a liquidation bot against it would produce signals that cannot exist on the real market, and any capital deployed there would face a market that does not exist.

**Decision:** rejected as a market to operate on. Base remains the operating chain, where our reads agree with DefiLlama in magnitude (borrowed $1.77B vs our per-market sum in the same range).

## Why this belongs in the repository

Because it is the reason the dashboard validates before it renders. A monitoring tool that displays a $45.85B figure with no sanity check is more dangerous than no tool at all — the number looks authoritative, and someone acts on it. The integrity check is not a feature bolted on; it came from this finding.

## Reproduce it

```bash
# 1) the raw call
curl -s -X POST https://arb1.arbitrum.io/rpc \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[
       {"to":"0x6c247b1F6182318877311737BaC0844bAa518F5e",
        "data":"0x5c60e39a<32-byte marketId of any tracked market>"},
       "latest"]}'

# 2) the independent comparison
curl -s https://api.llama.fi/protocol/morpho-blue | \
  python3 -c "import json,sys; d=json.load(sys.stdin);
print('Arbitrum borrow-side: %.0f' % d['chainTvls']['Arbitrum-borrowed']['tvl'][-1]['totalLiquidityUSD'])"
```

Both commands are public, keyless and repeatable.
