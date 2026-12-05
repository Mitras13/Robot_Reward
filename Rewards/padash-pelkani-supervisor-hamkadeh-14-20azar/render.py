import csv
from pathlib import Path

from Rewards._final_report_3nafar import RECIPIENTS, _write_xlsx, fa
from Rewards._pelkani_format import (HAMKADEH_PALETTE, REPORT_CREDIT, at_minute, millions, money,
                                     summary_cards, window_at_minute, write_hamkadeh_pdf)
from core.context import shift_days
from Senders.message import OutboundMessage

from .builder import supervisor_key
from .requirements import START, CLOSE

TITLE = "پاداش پلکانی ویژه سوپروایزرهای همکده"
CHANNELS = (
    "کانال گزارشات روتین",
    "2کانال گزارشات سرپرستان همکده",
    "2 کانال گزارشات سوپروایزران همکده",
)
MANAGEMENT = tuple(recipient for recipient in RECIPIENTS
                   if recipient[0] in {"پگاه خزائی", "لیلا اکبرلو"})
DIRECTORY = Path(__file__).resolve().parents[2] / "config" / "chat_directory.csv"
OUTPUTS = Path(__file__).with_name("outputs")
GRADE_CONTACTS = {"سارا یزدی زاده", "سمیرا واقفی", "علیرضا ضیا آبادی", "سید امین طاهری"}


def supervisor_contacts():
    contacts = {}
    with DIRECTORY.open(encoding="utf-8-sig", newline="") as source:
        for contact, username in csv.reader(source):
            name, marker, _ = contact.partition(" (سوپروایزر همکده")
            key = supervisor_key(name)
            if marker or key in GRADE_CONTACTS:
                contacts[key] = (contact, username)
    return contacts


def render(report, reward_id, slot):
    end, results = report
    final = end == CLOSE
    status = "نهایی" if final else "میان‌دوره"
    title = f"{TITLE} | گزارش {status}"
    window = window_at_minute(START, end if not final else shift_days(CLOSE, -1).replace(
        hour=23, minute=59, second=59))
    rule = "مبلغ پاداش برابر پاداش بالاترین پلهٔ محقق‌شده است."
    caption = f"{title}\nبازهٔ محاسبه: {window}\n{rule}"
    contacts = supervisor_contacts()
    messages = []
    for name, collected, tiers, level, award in results:
        targets = "\n".join(f"پلهٔ {fa(index)}: هدف {money(target)} | پاداش {money(prize)}"
                            for index, (target, prize) in enumerate(tiers, 1))
        tier = fa(level) if level else "هنوز محقق نشده"
        progress = (f"{caption}\n{name}\nوصولی کل: {money(collected)}\n"
                    f"پلهٔ محقق‌شده: {tier}\nپاداش {status}: {money(award)}\n{targets}")
        if not final and level < len(tiers):
            progress += f"\nفاصله تا پلهٔ بعد: {money(tiers[level][0] - collected)}"
        contact, username = contacts.get(supervisor_key(name), (f"{name} (سوپروایزر همکده)", ""))
        messages.append(OutboundMessage(
            reward_id, slot, name, username, contact, progress, report_destination=True,
        ))

    headers = ["ردیف", "سوپروایزر", "وصولی کل (میلیون تومان)", "هدف پلهٔ ۱", "پاداش پلهٔ ۱",
               "هدف پلهٔ ۲", "پاداش پلهٔ ۲", "هدف پلهٔ ۳", "پاداش پلهٔ ۳", "پلهٔ محقق‌شده", "پاداش"]
    rows = [[index, name, millions(collected), *(millions(value) for pair in tiers for value in pair),
             level, millions(award)]
            for index, (name, collected, tiers, level, award) in enumerate(results, 1)]
    total_award = sum(row[-1] for row in results)
    total_collected = sum(row[1] for row in results)
    eligible = sum(row[3] > 0 for row in results)
    totals = ["", "جمع", millions(total_collected), *[""] * 7, millions(total_award)]
    info = [("زمان محاسبه", f"روز {at_minute(end)}"), ("بازهٔ محاسبه", window),
            ("واحد مبالغ", "میلیون تومان"), ("قاعدهٔ پاداش", rule)]
    directory = OUTPUTS / end.strftime("%Y_%m_%d_%H%M")
    directory.mkdir(parents=True, exist_ok=True)
    excel = directory / "گزارش پاداش سوپروایزرهای همکده.xlsx"
    pdf = excel.with_suffix(".pdf")
    _write_xlsx(excel, title, info, headers, rows, totals, {3, 4, 5, 6, 7, 8, 9, 11},
                final=final, money_format="#,##0.00", palette=HAMKADEH_PALETTE,
                footer=REPORT_CREDIT)
    write_hamkadeh_pdf(pdf, title, info, headers, rows, totals,
                       cards=summary_cards(total_collected, total_award, eligible, len(results)))

    destinations = [(channel, "") for channel in CHANNELS]
    if final:
        destinations.extend(MANAGEMENT)
    summary = (f"{caption}\nتعداد سوپروایزرهای مشمول: {fa(eligible)}"
               f" از {fa(len(results))}\nمجموع پاداش: {money(total_award)}")
    for contact, username in destinations:
        for path in (excel, pdf):
            messages.append(OutboundMessage(reward_id, slot, contact, username, contact,
                                            summary, image=str(path), report_destination=True))
    return messages
