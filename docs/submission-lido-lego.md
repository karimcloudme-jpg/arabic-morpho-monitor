# Lido LEGO application — Pebble ($5,000)

*Prepared 2026-12-03. Everything below is either already shipped and running, or a deliverable with a date.*

---

## 1. Message to send on Telegram (copy-paste)

> Hi — I'm Karim, an independent developer in Doha. I build Arabic-language, zero-JavaScript risk tooling for lending markets, already live and open source.
>
> I'd like to apply for a **Pebble (≤$10k)** to make **wstETH liquidation risk visible in Arabic** on Morpho and Aave (Ethereum + Base): who is close to liquidation, in plain Arabic, no wallet and no JavaScript.
>
> Live now: http://147.93.59.145:37553/ · Code: https://github.com/karimcloudme-jpg/arabic-morpho-monitor
>
> Full pitch below — happy to send it here or post it on research.lido.fi, whichever you prefer.

## 2. Proposal — LEGO's own template

### Title
**Arabic Lido Risk Monitor — wstETH liquidation risk, readable by 400 million Arabic speakers**

### Author(s)
Karim Bouchibane — independent developer, Doha (UTC+3).
GitHub: https://github.com/karimcloudme-jpg · Email: karimcloudme@gmail.com

Relevant background: wrote and shipped the on-chain readers, the Arabic dashboard and the data-integrity checker in this repository, without any external library — the tool has been running against Base mainnet since early December 2026.

### Purpose

**How it aids Lido.** wstETH is one of the most widely used collateral assets in DeFi lending. When its holders approach liquidation, they need to know *before* the auction — and today that information exists only in English, in dashboards that require JavaScript, a wallet connection, or an account. There is no Arabic-language liquidation-risk tool for wstETH markets. Arabic is spoken by ~400 million people, and no Lido or lending-market transparency tool serves them.

A monitor that shows, in Arabic, which wstETH-backed positions are close to liquidation does three things for Lido:
1. **Reduces forced selling of wstETH** — borrowers who understand their risk top up instead of being liquidated, which reduces wstETH market pressure.
2. **Grows the Arabic-speaking wstETH holder base** — the first Lido-adjacent tool that speaks their language.
3. **Makes Lido's collateral risk legible to researchers and journalists** in a region where English-only data is a barrier.

**Why it is credible rather than hypothetical.** The hard part is already done and verifiable:
- On-chain reader for **Morpho Blue** (`market(bytes32)`) — 42 Base markets, no dependencies: `python3 src/morpho_reader.py`
- On-chain reader for **Aave v3** (`getReserveData`) — supplied/borrowed/utilization/APY compounded from ray rates: `python3 src/aave_reader.py`
- A public Arabic dashboard, no JavaScript, no login: http://147.93.59.145:37553/
- A published data-integrity finding (an interface contract reporting 395× the real market) that explains why the tool verifies before it displays: `docs/finding-arbitrum-395x.md`

### Summary

Ship an Arabic wstETH risk view on top of the working readers: per-market supply/borrow/utilization for wstETH, a list of positions with health factor below 1.2, and plain-Arabic explanations of LLTV, health factor and liquidation bonus. Public, static, no wallet, no tracking, MIT licensed — deployed on the existing server within 12 weeks, with a one-command install for anyone to run their own copy.

### Details — milestones, timeline, budget

| # | Weeks | Deliverable | Done when |
|---|---|---|---|
| 1 | 1–4 | wstETH coverage on Morpho Blue + Aave v3 (Ethereum mainnet and Base) | `wstETH` rows appear for every market that lists it, cross-checked against DefiLlama within 2% |
| 2 | 5–8 | Arabic liquidation-risk table: positions with HF < 1.2, refreshed every 5 minutes | Page loads with JS disabled; figures reproducible from a documented `eth_call` |
| 3 | 9–12 | Arabic daily risk digest + deployment guide (docker/compose or one script) + documentation | A second person can deploy from the README alone; digest published 7 consecutive days |

**Budget: $5,000**
- 120 hours × $25/hour = $3,000 — development, testing, Arabic copy
- 12 weeks × $25 hosting/RPC = $300
- Remaining $1,700 — external review of the Arabic explanations by a native-speaking technical writer, and the security review of the read-only contract path

No marketing spend, no token, no custody of user funds. Lido is not asked for anything beyond the grant.

**Numbers already measured** (not estimates): Aave v3 on Base at block 65,382,936 — USDC supplied 182,493,696.15 / borrowed 168,506,464.11 (92.34% utilization, supply APY 4.61%, borrow APY 5.57%); WETH 102,044.59 supplied, 77.95% utilized. Reproduce with `python3 src/aave_reader.py`.

### Links

- Live dashboard (Arabic, no login): http://147.93.59.145:37553/
- English application page: http://147.93.59.145:37553/apply
- Repository (MIT): https://github.com/karimcloudme-jpg/arabic-morpho-monitor

---

## 3. After approval (LEGO step 03)

LEGO asks for the proposal to be shared on `research.lido.fi`. The text in §2 is already in their template shape — paste it as a new topic titled *"Arabic Lido Risk Monitor — wstETH liquidation risk in Arabic (Pebble)"*, category **Grants**, and link it back in the Telegram thread.
