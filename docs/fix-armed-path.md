# إصلاح مسار الاختراق (CROSS → المنفّذ)

_آخر تحديث: 2026-12-03_

## المشكلة التي كانت تمنع أي ربح

`execution.jsonl` كان يحتوي **3,543 محاولة**، وكلها:

| الحقل | القيمة | المعنى |
|---|---|---|
| `source` | `events` × 3,543 | المنفّذ يعمل بعد حدث `Liquidate` أي **بعد** أن يصفّي غيرنا |
| `mode` | `dry` × 3,543 | لا نشر ولا تنفيذ |
| `status` | `no_contract` × 3,543 | لا يوجد عقد منفّذ أصلًا |

`fast_watch.py` كان يحسب الاختراق (`CROSS`: تحوّل HF من فوق 1.0 إلى تحته بين استطلاعين) ويطبعه، لكنه **لا يستدعي `executor.attempt`** — كان مسارًا معلّقًا بلا مستهلك.

## ما أُصلح اليوم

### 1) وصل CROSS بالمنفّذ

في `fast_watch.py` أصبح كل اختراق حقيقي يُسلَّم إلى `executor.attempt(..., source="cross")`:

```python
if pm is not None and pm >= 1.0 > mn:
    crossings += 1
    if ARM and executor is not None:
        key = (m["market"], user)
        if time.time() - _cooldown.get(key, 0) >= COOLDOWN_S:
            _cooldown[key] = time.time()
            executor.attempt({"market": m["market"], "label": m["label"],
                              "ldec": m["ldec"], "price": str(price), "path": None},
                             user, mn, source="cross")
```

- `ARM_EXECUTOR=1` يفعّل التسليم (يبقى 0 حتى يُنشر العقد).
- `CROSS_COOLDOWN_S=90` يمنع تكرار المحاولة على نفس المقترض في كل استطلاع (700 مللي ثانية).

**إثبات فعلي** (تشغيل اختباري `CROSS_TEST=1`):

```json
{"market": "RLP/USDC 86%", "hf": 0.0087, "source": "cross", "status": "no_contract"}
```

أول سجل في تاريخ البوت يحمل `source="cross"` بدل `events`.

### 2) إصلاح عمى الـ RPC (السبب الخفي)

كان المراقب يرسل **42 استدعاءً منفصلًا** كل 350 مللي ثانية → ~120 طلبًا/ثانية على عقدة عامة ⇒ عاصفة `429 Too Many Requests`
(قِيست: **144 خطأ في 431 استطلاعًا**، أي ثلث الوقت أعمى — وهو بالضبط وقت الموجة).

الحل: **Multicall3** (`0xcA11bde05977b3631167028862bE2a173976CA11`) عبر `tryAggregate`:

- كل أسعار الأوراكل الـ42 في **استدعاء واحد**.
- فحص الأسواق (آخر 10 ثوانٍ) أيضًا في استدعاء واحد.
- الاستطلاع أصبح 700 مللي ثانية.

**النتيجة المقيسة:** `polls=128 · errors=0` (كانت 144/431).

### 3) اللوحة تعرض حالة المراقب السريع

`/api/state` صار يحمل مفتاح `fast` (polls, errors, crossings, hot_markets, min_hf) وسطر الحالة في الصفحة الرئيسية يعرض:
`سريع: 42 سوقًا · أخطاء 0 · اختراقات N`.

## ما يبقى (وهو ليس برمجيًا)

| الخطوة | الحالة | العائق |
|---|---|---|
| نشر `MorphoLiquidator` على Base | جاهز (`contracts/MorphoLiquidator.sol` + `deploy.py`) | المحفظة **0 wei** — يلزم ~0.00005 ETH غاز |
| `LIQUIDATOR=` في `bot.env` ثم `ARM_EXECUTOR=1` | جاهز | ينتظر النشر |
| مسار المبادلة `path` | `None` ⇒ `no_path` | يلزم بناء مسار Uniswap v3 لكل سوق (SwapRouter02)` |

بعد الخطوات الثلاث يصبح `status` في السجل إما `sent` أو سبب فشل حقيقي (مثل `slippage`)، لا `no_contract`.
