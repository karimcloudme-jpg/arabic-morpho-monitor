# طلب منحة — لوحة مراقبة Morpho بالعربية (Arabic Morpho Monitor)

> **تقديم إلى:** Ethereum Foundation ESP · Arbitrum Foundation Grants · Optimism Retro Funding
> **المبلغ المطلوب:** $5,000 لمدة 3 أشهر
> **الحالة:** أداة تعمل الآن على السلسلة الحقيقية، مفتوحة المصدر.
> **المستودع:** https://github.com/karimcloudme-jpg/arabic-morpho-monitor

---

## 1) باختصار (One-liner)

**لوحة مراقبة عربية بالكامل (RTL، بلا JavaScript) لسوق الإقراض Morpho على Base، مع فاحص سلامة بيانات يكشف الأرقام المستحيلة قبل أن يُبنى عليها قرار مالي.**

الرابط الحيّ: `http://147.93.59.145:37553/` — يعمل الآن.

---

## 2) المشكلة

1. **أدوات DeFi موجهة للناطقين بالإنجليزية.** المستخدم العربي يقرأ أرقامًا لا يفهم سياقها، ولا يجد شرحًا للـLLTV أو صحة المركز أو الفائدة المتغيرة.
2. **الأرقام المنشورة قد تكون خاطئة.** كشفنا نشرًا يعرض **$45.85 مليار** اقتراض على Arbitrum بينما الحقيقي **$116 مليون** — فرق **395 ضعفًا**. لو بنى أحد قرارًا على ذلك الرقم لخسر المال.
3. **لا توجد أداة مجانية تعرض حالة أسواق Morpho بالعربية لغير التقنيين.**

---

## 3) ما بُني فعلًا (لا وعود — قياسات)

| البند | الدليل |
|---|---|
| لوحة عربية RTL، بلا JS، تعمل على هاتف | `http://147.93.59.145:37553/` (200 OK، 12 KB) |
| قراءة مباشرة من عقد Morpho على Base | `0xBBBB…FFCb` عبر `market(bytes32)` |
| تغطية الأسواق | **42 سوقًا** مرصودة، **18** منها بمسار سعر مؤكد |
| قياس التصفيات | **248 حدث تصفية في 90 يومًا**، منها **93 رابحًا** بقيمة **$20,704** |
| محرّك تنبؤ مبكر | `HF_pred = HF_now × (سعر CEX / سعر الأوراكل)` — 8/8 مصادر أسعار متصلة |
| فاحص سلامة البيانات | مقارنة القراءة على السلسلة مع DefiLlama — كشف فرق **395×** |
| استهلاك الموارد | ≤ 512 MB RAM، بلا قاعدة بيانات، بلا اعتماد على خدمات مدفوعة |

---

## 4) ما يميّزها

- **عربية أصلًا، لا ترجمة.** كل مصطلح مشروح في مكانه (LLTV، Liquidation Bonus، HF).
- **بلا JavaScript:** صفحة واحدة تُقرأ بأي متصفح قديم، لا تتبع، لا إعلانات، لا تسجيل.
- **التحقق قبل العرض:** كل رقم معروض مع مصدره وطريقة حسابه؛ والأرقام المستحيلة تُرفض ولا تُعرض.
- **قابلة للتشغيل الذاتي:** سكربت واحد + متغير بيئة = نسختك الخاصة.

---

## 5) خطة العمل — 3 أشهر

| الشهر | المخرج |
|---|---|
| **1** | تعميم اللوحة على سلاسل أخرى (Optimism، Arbitrum، Polygon) + فاحص سلامة آلي يومي |
| **2** | نسخة إنجليزية + دليل مستخدم مصوّر + نشر على GitHub بترخيص MIT |
| **3** | توثيق كامل، اختبارات، ونشر على استضافة عامة دائمة + تقرير أثر بالأرقام |

---

## 6) الميزانية ($5,000)

| البند | المبلغ |
|---|---|
| تطوير (120 ساعة) | $3,000 |
| استضافة وRPC (3 أشهر) | $240 |
| دليل مصوّر + ترجمة | $400 |
| مراجعة أمنية خارجية للسكربتات | $600 |
| احتياطي | $760 |
| **الإجمالي** | **$5,000** |

---

## 7) الاستدامة

- الكود مفتوح المصدر (MIT) — لا احتكار.
- التشغيل لا يحتاج تمويلًا مستمرًا: خادم واحد رخيص.
- ما بعد المنحة: نسخة مستضافة مجانية + دعم تطوعي، بلا اشتراكات.

---

## 8) الفريق

**Karim Bouchibane** — مطوّر فردي، يعمل على Morpho/Base منذ أشهر، بنى المحرّك واللوحة والفاحص بالكامل.
- GitHub: https://github.com/karimcloudme-jpg/arabic-morpho-monitor
- البريد: karimcloudme@gmail.com
- الهاتف: +974 6699 9180
- الموقع: قطر (UTC+3)

لا فريق تسويق، لا شركة.

---

## 9) الشفافية

- كل رقم في هذا الطلب مأخوذ من قراءة مباشرة على السلسلة أو من واجهة DefiLlama العامة.
- الأرقام التي لم تُقس بعد مذكورة كتقديرات صريحة، لا كحقائق.
- لم يُستخدم أي مال حقيقي في التشغيل حتى الآن (وضع DRY_RUN) — المشروع أداة مراقبة لا صندوق استثمار.

---

# English Version

## Arabic Morpho Monitor — Grant Application

**Requested:** $5,000 over 3 months · **Live now:** `http://147.93.59.145:37553/`

### One-liner
A fully Arabic (RTL), zero-JavaScript dashboard for the Morpho lending market on Base, with a data-integrity checker that catches impossible on-chain numbers before anyone builds a financial decision on them.

### Problem
1. DeFi tooling is English-first; Arabic readers see numbers without context (LLTV, health factor, utilization).
2. Published data can be wrong: we found a deployment reporting **$45.85B borrowed on Arbitrum** against a real **$116M** — a **395× discrepancy**.
3. No free Arabic tool shows Morpho market health to non-technical users.

### What is already built (measured, not promised)
| Item | Evidence |
|---|---|
| Arabic RTL dashboard, no JS, mobile-friendly | `:37553/` → 200 OK, 12 KB |
| Direct on-chain reads | `market(bytes32)` on `0xBBBB…FFCb` (Base) |
| Market coverage | **42 markets** tracked, **18** with a confirmed price route |
| Liquidation dataset | **248 events / 90 days**, **93 profitable**, **$20,704** total |
| Early-warning engine | `HF_pred = HF_now × (CEX price / oracle price)`, 8/8 feeds live |
| Integrity checker | on-chain read vs DefiLlama — caught a **395×** gap |
| Footprint | ≤512 MB RAM, no database, no paid dependencies |

### Why it matters
- **Arabic-first, not translated.** Every term explained inline.
- **No JavaScript, no tracking, no signup.**
- **Verification before display:** every figure carries its source and formula; impossible numbers are rejected.
- **Self-hostable:** one script + one env var.

### Roadmap
1. **Month 1** — multi-chain (Optimism, Arbitrum, Polygon) + daily automated integrity check.
2. **Month 2** — English build, illustrated user guide, public MIT release on GitHub.
3. **Month 3** — hardening, tests, permanent public hosting, impact report with metrics.

### Budget ($5,000)
Development 120 h — $3,000 · Hosting & RPC (3 mo) — $240 · Guide & translation — $400 · External security review — $600 · Contingency — $760.

### Sustainability
MIT-licensed, single cheap server, no recurring funding required, no subscriptions.

### Team
**Karim Bouchibane** — independent developer, building on Morpho/Base.
Email: karimcloudme@gmail.com · Phone: +974 6699 9180 · Based in Qatar (UTC+3).

### Transparency
Every figure comes from a direct on-chain read or the public DefiLlama API. Unmeasured items are labelled as estimates. The project has not moved real funds; it is a monitoring tool, not an investment vehicle.
