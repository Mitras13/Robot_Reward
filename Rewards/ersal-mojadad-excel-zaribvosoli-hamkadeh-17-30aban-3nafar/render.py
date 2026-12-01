"""
One xlsx per recipient - see Rewards/_final_report_3nafar.py.

Own render (not final.render_zarib): this competition has a 30-million
وصولی کارتابلی entry floor (unranked rows) and its extra income is on وصولی
کارتابلی, not وصولی کل.
"""

from Rewards import _final_report_3nafar as final

TITLE = "رقابت ویژه ضریب وصولی کارشناسان همکده"
SUBJECT = ("رقابت کارشناسان فروش همکده بر اساس ضریب وصولی کارتابلی با کف ورود ۳۰ میلیون تومان "
           "وصولی کارتابلی و افزایش پله‌ای پورسانت")


def render(report, reward_id, slot):
    b = report["builder"]
    table = report["table"]
    base = b.BASE_COMMISSION_PCT

    tiers, first = [], 1
    for last, inc in b.TIERS:
        span = final.fa(first) if first == last else f"{final.fa(first)} تا {final.fa(last)}"
        tiers.append(f"رتبه {span}: {final.fa(format(b.final_commission_pct(inc), 'g'))}٪")
        first = last + 1
    rule = (f"کف ورود {final.fa(b.MIN_CARTABLE_MILLION)} میلیون تومان وصولی کارتابلی؛ رتبه‌بندی بر اساس ضریب وصولی "
            f"(تساوی: وصولی کارتابلی بیشتر)؛ پورسانت پایه {final.fa(base)}٪، {final.fa(b.REWARDED_COUNT)} نفر برتر: "
            + "، ".join(tiers) + "؛ مبلغ مازاد = وصولی کل (کارتابلی و دستی) × (پورسانت نهایی − پایه)")

    rows = []
    for _, r in table.iterrows():
        ranked = b.has_rank(r["rank"])
        rows.append([
            int(r["rank"]) if ranked else "-", r["کارشناس"], r["supervisor"], round(float(r["paid_coe"]), 2),
            int(round(float(r["cartable_paid"]) * 1_000_000)), int(round(float(r["paid"]) * 1_000_000)),
            "عبور کرده" if ranked else "زیر کف",
            float(r["increase_pct"]), float(r["final_commission_pct"]), int(r["extra_toman"]),
        ])
    headers = ["رتبه", "کارشناس", "سوپروایزر", "ضریب وصولی", "وصولی کارتابلی (تومان)", "وصولی کل (تومان)",
               "وضعیت عبور از کف", "افزایش پورسانت (%)", "پورسانت نهایی (%)", "مبلغ مازاد بر پورسانت - پاداش خالص (تومان)"]
    extra_total = sum(r[9] for r in rows)
    totals = ["جمع", "", "", "", sum(r[4] for r in rows), sum(r[5] for r in rows), "", "", "", extra_total]
    summary = [("کارشناسان فعال", len(rows)),
               ("عبور از کف ورود", int(report["n_qualified"])),
               ("کارشناسان مشمول پاداش", min(int(report["n_qualified"]), b.REWARDED_COUNT)),
               ("مجموع مازاد بر پورسانت - پاداش خالص (تومان)", extra_total)]
    return final._finish(report, __file__, reward_id, slot, TITLE, SUBJECT, rule, summary,
                         headers, rows, totals, {5, 6, 10})
