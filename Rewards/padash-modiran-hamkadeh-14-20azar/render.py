from pathlib import Path

from Rewards._final_report_3nafar import _write_xlsx, fa
from Rewards._pelkani_format import (HAMKADEH_PALETTE, REPORT_CREDIT, at_minute, millions, money,
                                     summary_cards, window_at_minute, write_hamkadeh_pdf)
from Senders.message import OutboundMessage
from core.context import shift_days

from .builder import MANAGER_NAMES, TIERS
from .requirements import START, CLOSE, FINAL

TITLE = "پاداش ویژه مدیران همکده"
MANAGERS = (
    ("شاهین قاسمی ده چشمه(مدیر فروش همکده)", "shghasemi"),
    ("عرفان مهدی پور (مدیرفروش همکده)", "emehdipor"),
)
REPORT_RECIPIENTS = (
    ("کانال گزارشات روتین", ""),
    ("عرفان زمانی (مدیر ارشد فروش)", "e.zamani"),
    ("صبا فیضی (قائم مقام بازرگانی)", "sfeyzi"),
)
FINAL_RECIPIENTS = (
    ("پگاه خزائی", "p.khazaii"),
    ("لیلا اکبرلو", "l.akbarloo"),
    ("محمدرسول طارمی", "mrtaremi"),
)
OUTPUTS = Path(__file__).with_name("outputs")


def render(report, reward_id, slot):
    slot_jdt, paid, level, award, manager_paid = report
    final = slot_jdt >= FINAL
    end = min(slot_jdt, shift_days(CLOSE, -1).replace(hour=23, minute=59, second=59))
    window = window_at_minute(START, end)
    status = "نهایی" if final else "پایان بازه" if slot_jdt >= CLOSE else "میان‌دوره"
    tier = fa(level) if level else "محقق نشده"
    rule = "مبنای هر دو مدیر وصولی کل همکده و مبلغ پاداش بالاترین پلهٔ محقق‌شده است."
    summary = (f"{TITLE} | گزارش {status}\nبازهٔ محاسبه: {window}\n"
               f"وصولی کل همکده: {money(paid)}\nپلهٔ محقق‌شده: {tier}\n"
               f"پاداش هر مدیر: {money(award)}")
    messages = []
    if not final:
        thresholds = "\n".join(f"پلهٔ {fa(index)}: هدف {money(target)} | پاداش {money(prize)}"
                               for index, (target, prize) in enumerate(TIERS, 1))
        for contact, username in MANAGERS:
            name = contact.split("(")[0].strip()
            personal = f"{name}\n{summary}\n{thresholds}"
            if level < len(TIERS) and slot_jdt < CLOSE:
                personal += f"\nفاصله تا پلهٔ بعد: {money(TIERS[level][0] - paid)}"
            messages.append(OutboundMessage(reward_id, slot, name, username, contact, personal,
                                            report_destination=True))

    info = [("زمان محاسبه", f"روز {at_minute(slot_jdt)}"), ("بازهٔ محاسبه", window),
            ("وصولی کل همکده", money(paid)), ("واحد مبالغ جدول", "میلیون تومان"),
            ("قاعدهٔ پاداش", rule)]
    headers = ["ردیف", "نام مدیر"]
    for index in range(1, len(TIERS) + 1):
        headers.extend([f"پلهٔ {fa(index)} (هدف)", f"تحقق پلهٔ {fa(index)}"])
    headers.extend(["پاداش نهایی (میلیون تومان)", "وضعیت پاداش"])
    steps = [value for index, (target, _) in enumerate(TIERS, 1)
             for value in (millions(target), "بله" if index <= level else "خیر")]
    status_text = f"پلهٔ {fa(level)}" if level else "بدون پاداش"
    rows = [[index, name, *steps, millions(award), status_text]
            for index, name in enumerate(MANAGER_NAMES, 1)]
    totals = ["", "جمع", *([""] * 8), millions(2 * award), ""]
    notes = tuple(f"پلهٔ {fa(index)}: هدف {money(target)}، پاداش هر مدیر {money(prize)}"
                  for index, (target, prize) in enumerate(TIERS, 1))
    info.extend((f"شرط پلهٔ {fa(index)}", f"هدف {money(target)}، پاداش هر مدیر {money(prize)}")
                for index, (target, prize) in enumerate(TIERS, 1))
    directory = OUTPUTS / slot_jdt.strftime("%Y_%m_%d_%H%M")
    directory.mkdir(parents=True, exist_ok=True)
    excel = directory / "گزارش پاداش ویژه مدیران همکده.xlsx"
    pdf = excel.with_suffix(".pdf")
    _write_xlsx(excel, TITLE, info, headers, rows, totals, {3, 5, 7, 9, 11},
                final=final, money_format="#,##0.00", palette=HAMKADEH_PALETTE,
                footer=REPORT_CREDIT)
    cards = summary_cards(paid, len(rows) * award, len(rows) if level else 0, len(rows))
    cards += tuple((f"وصولی کل {name}", money(amount))
                   for name, amount in zip(MANAGER_NAMES, manager_paid, strict=True))
    write_hamkadeh_pdf(pdf, f"{TITLE} | گزارش {status}", info[:5], headers, rows, totals,
                      cards=cards, notes=notes)

    for contact, username in FINAL_RECIPIENTS if final else REPORT_RECIPIENTS:
        for path in (excel, pdf):
            messages.append(OutboundMessage(reward_id, slot, contact, username, contact, summary,
                                            image=str(path), report_destination=True))
    return messages
