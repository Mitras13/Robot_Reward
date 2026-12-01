"""PDF of in-person experts above the hall average, to the routine 5040 chats."""

import base64
import os

from core.reward_helpers import render_html_to_pdf
from Senders.message import OutboundMessage

ROUTINE_RECIPIENTS = [
    "کانال گزارشات روتین",
    "2کانال گزارشات سرپرستان 5040",
    "2 کانال گزارشات سوپروایزران 5040",
    "کارشناسان فروش 5040",
]
_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs")
_LOGO_PATH = os.path.join(_HERE, "assets", "logo_icon.png")
_FONTS = r"C:\Windows\Fonts"
_FILE_BASENAME = "گزارش پاداش ویژه امروز کارشناسان حضوری 5040 - کرم گلودی"
_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_MONTHS = ["", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
_MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


def _fa(value):
    return str(value).translate(_FA)


def _num(value):
    return _fa(f"{int(round(value)):,}")


def _when(jdt, seconds=False):
    fmt = "%H:%M:%S" if seconds else "%H:%M"
    return f"{_fa(jdt.day)} {_MONTHS[jdt.month]} ساعت {_fa(jdt.strftime(fmt))}"


def _b64(path):
    with open(path, "rb") as stream:
        return base64.b64encode(stream.read()).decode("ascii")


def _report_html(report):
    winners = report["winners"]
    floors = report["sellers_by_floor"]
    window = (f"بازه: <b>{_when(report['period_start'])} تا "
              f"{_when(report['campaign_end'], seconds=True)}</b>")
    cutoff = ("📌 <b>نتیجه نهایی</b>" if report["is_final"]
              else f"🕒 داده‌ها تا: <b>{_when(report['period_end'])}</b>")
    cards = [
        ("میانگین وصولی کارتابلی سالن حضوری", _num(report["average_toman"]), "تومان"),
        ("کارشناسان حضوری دارای وصولی", _num(report["sellers_count"]), "نفر"),
        ("کارشناسان بالاتر از میانگین", _num(len(winners)), "نفر 🎁"),
        ("مبلغ کل وصولی کارتابلی سالن", _num(report["total_amount_toman"]), "تومان"),
    ]
    card_html = "".join(f'<div class="card"><div>{k}</div><b>{v}</b><small>{u}</small></div>' for k, v, u in cards)
    rows = []
    for i, row in winners.iterrows():
        pos = i + 1
        bg = "#eef5ff" if pos % 2 else "#f8fbff"
        rows.append(
            f'<tr style="background:{bg}"><td>{_MEDALS.get(pos, "")} {_fa(pos)}</td>'
            f'<td class="name">{row["کارشناس"]}</td><td>{row["floor"]}</td>'
            f'<td>{row["supervisor"]}</td><td>{row["sarparast"]}</td>'
            f'<td>{_fa(int(row["count"]))}</td><td><b>{_num(row["amount_toman"])}</b></td>'
            f'<td>{_num(row["amount_toman"] / row["count"]) if row["count"] else "-"}</td>'
            f'<td class="prize">🎁 کرم گلودی</td></tr>')
    body = "".join(rows) or '<tr><td colspan="9" class="empty">هنوز کارشناسی بالاتر از میانگین نیست.</td></tr>'
    css = f"""@font-face {{font-family:Y;src:url(data:font/ttf;base64,{_b64(os.path.join(_FONTS, 'W_yekan.ttf'))}) format('truetype');font-weight:normal}}
    @font-face {{font-family:Y;src:url(data:font/ttf;base64,{_b64(os.path.join(_FONTS, 'W_yekan Bold.ttf'))}) format('truetype');font-weight:bold}}
    @font-face {{font-family:Y;src:local('Tahoma');font-weight:normal;unicode-range:U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212}}
    @font-face {{font-family:Y;src:local('Tahoma Bold');font-weight:bold;unicode-range:U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212}}
    body {{margin:0;font-family:Y,Tahoma,sans-serif;color:#232323}} .wrap {{width:1100px;padding-bottom:26px}}
    .band {{background:linear-gradient(135deg,#2f6fed,#1c4fbf);padding:30px;text-align:center;color:white}}
    .title {{font-size:30px;font-weight:bold}} .sub {{font-size:20px;margin-top:12px;color:#dce9ff}}
    .pills {{display:flex;justify-content:center;gap:12px;margin-top:18px}} .pill {{background:#ffffff25;border:1px solid #ffffff70;border-radius:24px;padding:10px 20px}}
    .cards {{display:flex;gap:14px;margin:22px 30px 0}} .card {{flex:1;text-align:center;background:#f5f9ff;border:1px solid #cfe0fb;border-radius:14px;padding:14px 8px;color:#1c4fbf}}
    .card b {{display:block;font-size:24px;margin:6px}} .card small {{color:#5b7fc7}}
    .rule {{margin:16px 30px 0;padding:12px 16px;background:#fff8e6;border:1px solid #f3dc9b;border-radius:12px;color:#7a5a00;text-align:center}}
    table {{width:calc(100% - 60px);margin:18px 30px 0;border-collapse:collapse}} th {{background:#1c4fbf;color:white;padding:12px 5px}}
    td {{text-align:center;padding:9px 5px;border-bottom:1px solid #e3ebf7}} td.name {{text-align:right;font-weight:bold}} td.prize {{font-weight:bold;color:#1c4fbf}}
    .empty {{padding:24px;color:#8a7a66}} .foot {{margin:22px 30px 0;padding-top:12px;border-top:2px solid #2f6fed;text-align:center;color:#1c4fbf}}
    """
    rule = (f"🎯 شرط: وصول کارتابلی امروز بالاتر از میانگین وصولی سالن حضوری (همکف و منفی یک) - "
            f"کارشناسان حضوری دارای وصولی: همکف {_fa(floors.get('همکف', 0))} نفر، منفی یک {_fa(floors.get('منفی یک', 0))} نفر")
    logo = _b64(_LOGO_PATH)
    return f"""<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><style>{css}</style><body><div class="wrap"><header class="band">
    <div style="display:flex;align-items:center;justify-content:center;gap:16px"><div style="background:#fff;border-radius:14px;padding:7px 14px"><img style="height:46px;display:block" src="data:image/png;base64,{logo}"></div><div class="title">🎁 پاداش ویژه امروز کارشناسان حضوری ۵۰۴۰ 🔥</div></div>
    <div class="sub">دوشنبه ۱۸ آبان - هدیه: کرم رفع فوری چین و چروک گلودی</div><div class="pills"><div class="pill">📅 {window}</div><div class="pill">{cutoff}</div></div></header>
    <section class="cards">{card_html}</section><div class="rule">{rule}</div>
    <table><thead><tr><th>ردیف</th><th>کارشناس</th><th>سالن</th><th>سوپروایزر</th><th>سرپرست</th>
    <th>تعداد وصولی کارتابلی</th><th>مبلغ وصولی کارتابلی (تومان)</th><th>میانگین مبلغ هر وصولی (تومان)</th><th>هدیه</th></tr></thead><tbody>{body}</tbody></table>
    <div class="foot">واحد سازنده گزارش: <b>واحد آنالیز گزارشات</b></div></div></body></html>"""


def render(report, reward_id, slot):
    stamp = report["slot_jdt"].strftime("%Y_%m_%d_%H%M")
    out_dir = os.path.join(_OUTPUT_DIR, stamp)
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = os.path.join(out_dir, f"{_FILE_BASENAME}.pdf")
    render_html_to_pdf(_report_html(report), os.path.join(out_dir, f"{_FILE_BASENAME}.png"), pdf_path)
    # Non-empty, per-slot caption: the sender's duplicate-batch fingerprint is
    # contact+caption only, so an empty caption made every slot after the
    # first look like an already-sent batch and get skipped (1405/08/18).
    caption = ("📌 نتیجه نهایی پاداش ویژه امروز کارشناسان حضوری ۵۰۴۰" if report["is_final"]
               else f"📊 پاداش ویژه امروز کارشناسان حضوری ۵۰۴۰ - وضعیت {_when(report['slot_jdt'])}")
    caption += "\n🎁هدیه کرم رفع فوری چین و چروک گلودی"
    return [
        OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=recipient,
                        chat_user_id="", contact=recipient, text=caption, image=pdf_path,
                        report_destination=True)
        for recipient in ROUTINE_RECIPIENTS
    ]
