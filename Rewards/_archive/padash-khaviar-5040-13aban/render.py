"""Channel and expert updates share a snapshot; managers receive the final."""
from pathlib import Path
from html import escape
from Senders.message import OutboundMessage
from core.reward_helpers import render_html_to_pdf, to_fa_digits
GROUPS = ["کانال گزارشات روتین", "2کانال گزارشات سرپرستان 5040", "2 کانال گزارشات سوپروایزران 5040", "کارشناسان فروش 5040"]
MANAGERS = [("لیلا اکبرلو", "l.akbarloo"), ("پگاه خزائی", "p.khazaii"), ("میترا سرخوش", "msarkhosh")]
RULE = "ثبت و وصول کارتابلی، هر دو فقط ۱۳ آبان ۱۴۰۵ از ۰۰:۰۰ تا ۲۳:۵۹:۵۹؛ تکی ۱۰۰٬۰۰۰ و پک دوتایی ۱۵۰٬۰۰۰ تومان پاداش."
def money(value):
    return to_fa_digits(f"{int(value):,}")
def _html(report):
    table = report["table"]
    rows = "".join("<tr><td>" + "</td><td>".join([escape(str(r["کارشناس"])), money(r["single_packs"]), money(r["double_packs"]), money(r["invoices"]), money(r["prize_toman"])]) + "</td></tr>" for _, r in table.iterrows())
    rows = rows or '<tr><td colspan="5">فاکتور واجد شرایطی وجود ندارد.</td></tr>'
    status = "گزارش نهایی" if report["is_final"] else "گزارش تجمیعی"
    cutoff = to_fa_digits(report["period_end"].strftime("%Y/%m/%d %H:%M:%S"))
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
    body{{font-family:Tahoma;background:white;color:#18345b;margin:0}}
    .wrap{{width:1100px;padding:30px;box-sizing:border-box}}h1{{background:#2457a7;color:white;padding:24px;font-size:26px}}
    p{{line-height:2;font-size:17px}}table{{width:100%;border-collapse:collapse;font-size:16px}}
    th{{background:#2457a7;color:white}}td,th{{padding:12px;border:1px solid #d8e2f0;text-align:center}}
    tr:nth-child(even){{background:#eff5fc}}</style><div class="wrap">
    <h1>{status} پاداش کرم دور چشم خاویار ـ ۵۰۴۰</h1><p>{RULE}<br>داده‌ها تا: {cutoff}</p>
    <p>مجموع پاداش: <b>{money(table['prize_toman'].sum())} تومان</b> | کارشناسان مشمول: {money(len(table))}</p>
    <table><thead><tr><th>کارشناس</th><th>بسته تکی</th><th>پک دوتایی</th><th>فاکتور</th><th>پاداش (تومان)</th></tr></thead><tbody>{rows}</tbody></table><p>واحد آنالیز گزارشات</p></div></html>"""
def render(report, reward_id, slot):
    out = Path(__file__).parent / "outputs" / report["slot_jdt"].strftime("%Y_%m_%d_%H%M")
    out.mkdir(parents=True, exist_ok=True)
    html = _html(report)
    (out / "report.html").write_text(html, encoding="utf-8")
    pdf = str((out / "گزارش پاداش کرم دور چشم خاویار.pdf").resolve())
    render_html_to_pdf(html, str(out / "report.png"), pdf)
    caption = ("گزارش نهایی" if report["is_final"] else "گزارش تجمیعی") + " پاداش کرم دور چشم خاویار ۵۰۴۰ ـ ۱۳ آبان ۱۴۰۵"
    def msg(name, text, image="", chat=""):
        return OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=name, chat_user_id=chat, contact=name, text=text, image=image, sender_version="3")
    if report["is_final"]:
        return [msg(name, caption, pdf, chat) for name, chat in MANAGERS]
    messages = [msg(name, caption, pdf) for name in GROUPS]
    for _, row in report["table"].iterrows():
        name = row["کارشناس"]
        text = (f"سلام {name} عزیز 🌸\nپاداش کرم دور چشم خاویار ۵۰۴۰\n"
                f"وضعیت ثبت و وصول تا {to_fa_digits(report['period_end'].strftime('%Y/%m/%d %H:%M:%S'))}\n"
                f"بسته تکی: {money(row['single_packs'])} | پک دوتایی: {money(row['double_packs'])}\n"
                f"پاداش شما: {money(row['prize_toman'])} تومان\n{RULE}")
        messages.append(msg(name, text))
    return messages
