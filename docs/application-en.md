# Arabic Morpho Monitor

### A fully Arabic, zero-JavaScript dashboard for the Morpho lending market on Base — with a data-integrity checker that catches impossible on-chain numbers before anyone acts on them.

**Grant requested:** $5,000 USD over 3 months
**Target programs:** Ethereum Foundation ESP · Arbitrum Foundation Grants · Optimism Retro Funding
**Live now:** http://147.93.59.145:37553/
**Repository:** https://github.com/karimcloudme-jpg/arabic-morpho-monitor
**Applicant:** Karim Bouchibane · karimcloudme@gmail.com · +974 6699 9180 · Qatar (UTC+3)

---

## 1. Problem

**1. DeFi tooling is English-first.** An Arabic reader looking at Morpho sees `LLTV 86%`, `HF 1.0088`, `utilization 87.5%` with no explanation of what happens at 1.0, or why a position becomes liquidatable. The information exists; the comprehension does not.

**2. Published on-chain data can be wrong — and nobody checks.** While measuring a second chain we found a deployment reporting **$45.85 billion borrowed on Arbitrum**. The real figure from DefiLlama is **$116 million** — a **395× discrepancy**. A dashboard that displays that number without validation is worse than no dashboard.

**3. There is no free Arabic tool that shows Morpho market health to non-technical users** — no signup, no wallet connection, no JavaScript required.

---

## 2. What is already built — measured, not promised

| Component | Evidence |
|---|---|
| Arabic RTL dashboard, no JavaScript, phone-friendly | `:37553/` returns 200 OK, 12 KB, renders with JS disabled |
| Direct on-chain reads | `market(bytes32)` on Morpho `0xBBBB…FFCb` (Base) |
| Market coverage | **42 markets** tracked, **18** with a confirmed price route |
| Liquidation dataset | **248 liquidation events in 90 days**, **93 profitable**, **$20,704** total seized value |
| Early-warning engine | `HF_pred = HF_now × (CEX price / oracle price)` — 8/8 price feeds connected |
| Data-integrity checker | on-chain read vs DefiLlama API — caught a **395×** gap on a real deployment |
| Footprint | ≤512 MB RAM, no database, no paid dependencies, one small VPS |

This is not a prototype. The system has been running against Base mainnet continuously, in read-only mode, while every component was validated against independent sources.

---

## 3. Why it matters

- **Arabic-first, not translated.** Each term (LLTV, liquidation bonus, health factor, utilization) is explained in place, in one sentence, in Arabic.
- **No JavaScript, no tracking, no signup.** One static page, readable on any device, including old phones on slow connections.
- **Verification before display.** Every figure carries its source and formula. Numbers that fail a sanity check are rejected, not shown — a policy that already prevented a decision built on a 395×-wrong figure.
- **Self-hostable.** One Python script plus one environment variable. No vendor lock-in, no subscription.

---

## 4. Roadmap — 3 months

**Month 1 — Multi-chain and automated integrity checks**
- Extend the reader to Optimism, Arbitrum and Polygon (same Morpho interface, per-chain config).
- Run the integrity checker daily against DefiLlama; publish a public log of discrepancies found.
- Deliverable: 4-chain dashboard + daily integrity report page.

**Month 2 — English build, documentation, open source**
- English counterpart of the dashboard with a language switch.
- Illustrated user guide (Arabic + English) explaining how to read each number.
- Public MIT-licensed release on GitHub with a one-command install.
- Deliverable: public repository + guide.

**Month 3 — Hardening and permanent hosting**
- Tests for the decoding layer (struct layout, decimals, rounding) against known markets.
- External security review of the query and rendering code.
- Permanent public hosting, uptime monitoring, and a written impact report with real usage numbers.
- Deliverable: stable public instance + impact report.

---

## 5. Budget — $5,000

| Item | Amount | Detail |
|---|---|---|
| Development | $3,000 | 120 hours across three months at $25/hour |
| Hosting & RPC | $240 | VPS + Alchemy plan, 3 months |
| Guide & translation | $400 | Illustrated user guide, Arabic and English |
| External security review | $600 | Independent review of decoding and rendering code |
| Contingency | $760 | Unforeseen chain changes, RPC migration |
| **Total** | **$5,000** | |

No salary line beyond development hours; no marketing spend; no token, no fund, no custody of user assets.

---

## 6. Sustainability

- **MIT license** — the code stays public and forkable regardless of future funding.
- **Running cost is a single cheap server.** No database, no indexing infrastructure, no recurring paid services required for the core dashboard.
- **After the grant:** the public instance stays free, funded by low hosting cost and voluntary support. No subscriptions, no paywall, no token.

---

## 7. Team

**Karim Bouchibane** — independent developer, Qatar (UTC+3).
Built the reader, the dashboard, the early-warning engine and the integrity checker end to end.
GitHub: https://github.com/karimcloudme-jpg/arabic-morpho-monitor
Email: karimcloudme@gmail.com · Phone: +974 6699 9180

No team, no company, no marketing department. One developer who needed this tool in Arabic and built it.

---

## 8. Transparency

- Every number in this application comes from a direct on-chain read or the public DefiLlama API.
- Items that were not measured are labelled as estimates, not stated as facts.
- The project has **not** moved real funds. It runs in read-only / dry-run mode; it is a monitoring and verification tool, not an investment vehicle.
- The 395× finding is documented with the contract address, the raw call, and the comparison source — it can be reproduced by anyone.

---

## 9. What success looks like

| Metric | Target after 3 months |
|---|---|
| Chains covered | 4 (Base, Optimism, Arbitrum, Polygon) |
| Markets tracked | 150+ |
| Integrity checks published | Daily, with a public discrepancy log |
| Languages | Arabic + English |
| Install time for a self-hoster | Under 10 minutes, one command |
| Cost to end user | Zero |
