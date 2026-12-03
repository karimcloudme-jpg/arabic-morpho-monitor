#!/usr/bin/env python3
"""Arabic page: every liquidation event observed on Morpho Blue / Base.

Reads liquidations_summary.json + the tail of liquidations.jsonl.
No JavaScript, no login, no external assets.
"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SUMMARY = os.path.join(HERE, "liquidations_summary.json")
LOG = os.path.join(HERE, "liquidations.jsonl")

CSS = """
:root{--bg:#0b1020;--card:#131a30;--line:#25304d;--fg:#e8edf7;--mut:#93a0bd;--acc:#4ade80;--warn:#fbbf24}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font-family:"Segoe UI",Tahoma,Arial,sans-serif;direction:rtl;line-height:1.75}
.wrap{max-width:1000px;margin:0 auto;padding:22px 18px 60px}
h1{font-size:26px;margin:0 0 6px}
h2{font-size:19px;margin:30px 0 10px;border-right:4px solid var(--acc);padding-right:10px}
.sub{color:var(--mut);font-size:14px;margin-bottom:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:18px 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}
.kpi .n{font-size:30px;font-weight:700;color:var(--acc);direction:ltr;text-align:right}
.kpi .l{color:var(--mut);font-size:13px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:14px}
th,td{padding:9px 10px;border-bottom:1px solid var(--line);text-align:right}
th{color:var(--mut);font-weight:600;font-size:13px}
td.mono,th.mono{font-family:Consolas,monospace;direction:ltr;text-align:left;font-size:12.5px}
.note{background:var(--card);border:1px solid var(--line);border-right:4px solid var(--warn);border-radius:10px;padding:12px 14px;margin:16px 0;font-size:14px;color:#dbe3f2}
a{color:#7dd3fc}
.foot{color:var(--mut);font-size:12.5px;margin-top:26px}
"""


def _rows(n):
    if not os.path.exists(LOG):
        return []
    with open(LOG, encoding="utf-8") as f:
        lines = f.readlines()[-n:]
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def render():
    try:
        s = json.load(open(SUMMARY, encoding="utf-8"))
    except Exception:
        s = {}
    total = s.get("count", 0)
    d24 = s.get("count_24h", 0)
    d7 = s.get("count_7d", 0)
    first = (s.get("first") or {}).get("time", "—")
    last = (s.get("last") or {}).get("time", "—")
    by_market = s.get("by_market") or {}
    callers = s.get("top_callers") or {}

    mk = "".join(
        f"<tr><td>{html.escape(k)}</td><td class='mono'>{v}</td></tr>"
        for k, v in list(by_market.items())[:14]
    )
    rows = list(reversed(_rows(25)))
    ev = "".join(
        "<tr>"
        f"<td class='mono'>{html.escape(str(r.get('time','')))}</td>"
        f"<td>{html.escape(str(r.get('label','')))}</td>"
        f"<td class='mono'>{html.escape(str(r.get('borrower',''))[:12])}</td>"
        f"<td class='mono'>{html.escape(str(r.get('caller',''))[:12])}</td>"
        f"<td class='mono'>{html.escape(str(r.get('seized_assets_raw',''))[:14])}</td>"
        "</tr>"
        for r in rows
    ) or "<tr><td colspan='5'>لا أحداث بعد.</td></tr>"
    cl = "".join(
        f"<tr><td class='mono'>{html.escape(k[:12])}</td><td class='mono'>{v}</td></tr>"
        for k, v in callers.items()
    ) or "<tr><td colspan='2'>—</td></tr>"

    return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>التصفيات على Morpho — Base</title><style>{CSS}</style></head><body><div class="wrap">
<h1>التصفيات الفعلية على Morpho Blue — Base</h1>
<div class="sub">كل حدث <code>Liquidate</code> مسجَّل من السلسلة مباشرة (عقد Morpho <span class="mono">0xBBBB…FFCb</span>) — ليس تقديرًا ولا بيانات واجهة.</div>

<div class="grid">
  <div class="kpi"><div class="n">{total}</div><div class="l">إجمالي التصفيات المسجّلة</div></div>
  <div class="kpi"><div class="n">{d24}</div><div class="l">آخر 24 ساعة</div></div>
  <div class="kpi"><div class="n">{d7}</div><div class="l">آخر 7 أيام</div></div>
  <div class="kpi"><div class="n" style="font-size:18px">{html.escape(str(last))}</div><div class="l">آخر تصفية (UTC)</div></div>
</div>

<div class="note"><b>تنبيه مهم:</b> هذه التصفيات نفّذها منفّذون آخرون. نحن لم ننفّذ أي تصفية — البوت في وضع <span class="mono">DRY_RUN</span> والعقد لم يُنشر بعد. الصفحة تقيس السوق، لا أداءنا.</div>

<h2>التوزيع حسب السوق</h2>
<table><thead><tr><th>السوق</th><th class="mono">عدد التصفيات</th></tr></thead><tbody>{mk}</tbody></table>

<h2>آخر 25 حدثًا</h2>
<table><thead><tr><th class="mono">الوقت UTC</th><th>السوق</th><th class="mono">المقترض</th><th class="mono">المنفّذ</th><th class="mono">المصادر (خام)</th></tr></thead><tbody>{ev}</tbody></table>

<h2>أكثر المنفّذين نشاطًا</h2>
<table><thead><tr><th class="mono">العنوان</th><th class="mono">عدد</th></tr></thead><tbody>{cl}</tbody></table>

<div class="foot">بداية التسجيل: {html.escape(str(first))} · المصدر: eth_getLogs على Base · الموضوع <span class="mono">0xa4946ede…7e41</span><br>
<a href="/">← اللوحة الرئيسية</a> · <a href="/v2">قرار V2</a> · <a href="/grant">طلب المنحة</a></div>
</div></body></html>"""
