# Arabic Morpho Monitor

**An Arabic-first, zero-JavaScript dashboard for the Morpho lending market on Base — with a data-integrity checker that refuses to display numbers that fail a sanity check.**

Live demo: <http://147.93.59.145:37553/> · English application: <http://147.93.59.145:37553/apply>

[العربية](#العربية) · [English](#english)

---

## English

### What it does

Reads lending-market state **directly from the chain** — Morpho Blue (`market(bytes32)`) and Aave v3 (`getReserveData(address)`) — decodes the structs with no external libraries, and renders a single static HTML page in Arabic (RTL) that explains every number in place: LLTV, utilization, health factor, liquidation bonus, supply/borrow APY.

- **No JavaScript.** One page, readable on any phone, works with JS disabled.
- **No signup, no wallet, no tracking.**
- **No dependencies.** Python standard library only.
- **Verification before display.** Figures are cross-checked against an independent source; impossible values are rejected instead of shown.

### Measured scope (Base mainnet)

| Metric | Value |
|---|---|
| Markets tracked | 42 |
| Markets with a confirmed price route | 18 |
| Liquidation events analysed | 248 in 90 days (93 profitable, $20,704 total) |
| Footprint | ≤512 MB RAM, one small VPS, no database |

### Quick start

```bash
git clone https://github.com/karimcloudme-jpg/arabic-morpho-monitor.git
cd arabic-morpho-monitor
python3 src/morpho_reader.py            # 42 Morpho markets on Base
python3 src/aave_reader.py              # Aave v3 reserves on Base
RPC_URL=https://your-rpc python3 src/aave_reader.py
```

Sample output (real, reproducible):

```
chainId 8453  block 65378901
cbBTC/USDC 86%      supply 1,624,998,511.06  borrow 1,421,644,542.22  util 87.49%  lltv 86.00%
WETH/USDC 86%       supply   100,633,461.21  borrow    88,093,102.45  util 87.54%  lltv 86.00%
```

### Aave v3 — same reader, different protocol

```
Aave v3 · chainId 8453 · block 65382936 · pool 0xA238Dd80C259a72e81d7e4664a9801593F98d1c5

asset             supplied          borrowed    util  supply APY  borrow APY
USDC        182,493,696.15    168,506,464.11  92.34%       4.61%       5.57%
WETH            102,044.59         79,543.22  77.95%       1.30%       1.97%
cbBTC             3,580.39             89.56   2.50%       0.01%       0.63%
wstETH            8,558.31             89.52   1.05%       0.00%       0.01%
```

APYs are compounded from Aave's per-second ray rates over 31,536,000 seconds — not copied from any API.

### The integrity finding

While measuring a second deployment we found a Morpho-interface contract on Arbitrum reporting **$45.85B borrowed across 15 markets**. The real total for Morpho on Arbitrum, per DefiLlama, is **$116M** — a **395× discrepancy**. The dashboard's design follows from that: *a number is shown only after it survives a check*. Details: [`docs/finding-arbitrum-395x.md`](docs/finding-arbitrum-395x.md).

### Layout

```
src/morpho_reader.py   standalone Morpho reader (stdlib only)
src/aave_reader.py     standalone Aave v3 reader (stdlib only)
data/markets.json      42 Base markets: id, label, oracle, feeds, decimals, LLTV
docs/application-en.md grant application (English)
docs/application-ar.md grant application (Arabic)
```

### License

MIT — see [LICENSE](LICENSE).

---

## العربية

### ما تفعله

تقرأ حالة أسواق Morpho Blue **مباشرة من السلسلة** (`market(bytes32)`)، وتفكّ البنية بلا أي مكتبة خارجية، وتعرض صفحة HTML عربية واحدة (RTL) تشرح كل رقم في مكانه: LLTV، نسبة الاستغلال، صحة المركز، مكافأة التصفية.

- **بلا JavaScript** — صفحة واحدة تُقرأ على أي هاتف.
- **بلا تسجيل، بلا محفظة، بلا تتبع.**
- **بلا اعتماديات** — مكتبة بايثون القياسية فقط.
- **تحقّق قبل العرض** — يُرفض الرقم المستحيل ولا يُعرض.

### النطاق المقيس (Base)

| البند | القيمة |
|---|---|
| الأسواق المرصودة | 42 |
| أسواق بمسار سعر مؤكد | 18 |
| أحداث تصفية محلَّلة | 248 في 90 يومًا (93 رابحًا، $20,704) |
| البصمة | ≤512 MB ذاكرة، خادم صغير واحد، بلا قاعدة بيانات |

### التشغيل

```bash
python3 src/morpho_reader.py
```

### اكتشاف سلامة البيانات

عقد بواجهة Morpho على Arbitrum يعرض **$45.85 مليار** اقتراضًا، والحقيقي **$116 مليون** (DefiLlama) — فرق **395 ضعفًا**. التفاصيل في [`docs/finding-arbitrum-395x.md`](docs/finding-arbitrum-395x.md).

### الترخيص

MIT.
## Liquidation feed (Base, market-wide)

`src/liq_log.py` polls `eth_getLogs` for Morpho's `Liquidate` event on Base and appends every
event to `liquidations.jsonl`, then rewrites `liquidations_summary.json`
(total, 24h, 7d, per-market, top callers). Read-only, stdlib only.

```bash
python3 src/liq_log.py --since-days 7 --once   # backfill
python3 src/liq_log.py                         # keep polling every 60 s
```

Measured on 2026-12-03: **140 liquidations in 7 days** (45 in the last 24 h) across 23 markets.
The event signature is `Liquidate(bytes32,address,address,uint256,uint256,uint256,uint256,uint256)` —
five trailing `uint256`, not six; the longer signature matches nothing on-chain.
