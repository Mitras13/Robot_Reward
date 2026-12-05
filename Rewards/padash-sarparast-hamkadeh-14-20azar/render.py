from pathlib import Path

from Rewards._final_report_3nafar import _write_xlsx, fa
from Rewards._pelkani_format import (HAMKADEH_PALETTE, REPORT_CREDIT, at_minute, millions,
                                     money, summary_cards, window_at_minute, write_hamkadeh_pdf)
from Senders.message import OutboundMessage
from core.context import shift_days

from .builder import AWARDS
from .requirements import START, CLOSE, FINAL

TITLE = "پاداش ویژه سرپرستان همکده"
CHANNELS = (("کانال گزارشات روتین", ""), ("2کانال گزارشات سرپرستان همکده", ""))
FINAL_RECIPIENTS = (
    ("محمدرسول طارمی", "mrtaremi"),
    ("پگاه خزائی", "p.khazaii"),
    ("لیلا اکبرلو", "l.akbarloo"),
)
OUTPUTS = Path(__file__).with_name("outputs")
RULE = ("پاداش پلهٔ اول ۱۵ و پلهٔ دوم ۲۰ میلیون تومان است. "
        "ضریب وصولی کارتابلی هر تیم به‌ازای هر پاسخ‌داده می‌تواند حداکثر ۷٪ کمتر از ضریب کل همکده در همان بازه باشد.")
PENDING = "در انتظار بررسی ضریب"


def status(result):
    if not result.target_tier:
        return "تارگت محقق نشده"
    if result.coefficient_change is None:
        return PENDING
    if result.coefficient_change < -7:
        return "شرط ضریب محقق نشده"
    return f"پلهٔ {fa(result.target_tier)}"


def render(report, reward_id, slot):
    slot_jdt, results = report
    final = slot_jdt >= FINAL
    end = min(slot_jdt, shift_days(CLOSE, -1).replace(hour=23, minute=59, second=59))
    window = window_at_minute(START, end)
    title = f"{TITLE} | گزارش {'نهایی' if final else 'میان‌دوره'}"
    eligible = sum(result.award > 0 for result in results)
    total_paid = sum(result.total_paid for result in results)
    total_award = sum(result.award for result in results)
    pending = sum(status(result) == PENDING for result in results)
    caption = f"{title}\nبازهٔ محاسبه: {window}\n{RULE}"
    summary = (f"{caption}\nوصولی کل تیم‌ها: {money(total_paid)}\n"
               f"تعداد سرپرستان مشمول: {fa(eligible)} از {fa(len(results))}\n"
               f"مجموع پاداش: {money(total_award)}")
    if pending:
        summary += f"\nتعداد تیم‌های در انتظار بررسی ضریب: {fa(pending)}"

    messages = []
    if not final:
        for result in results:
            team = result.team
            name = team.contact.split("(")[0].strip()
            difference = ("نامشخص" if result.coefficient_change is None else
                          f"{fa(f'{float(result.coefficient_change):+.2f}'.rstrip('0').rstrip('.'))}٪")
            message = (f"{caption}\n{name} | {team.name}\n"
                       f"تعداد پاسخ‌داده: {fa(f'{result.answered:,}')}\n"
                       f"تارگت پلهٔ اول: {fa(f'{team.targets[0]:,}')} | "
                       f"تارگت پلهٔ دوم: {fa(f'{team.targets[1]:,}')}\n"
                       f"وصولی تیم: {money(result.total_paid)}\n"
                       f"اختلاف ضریب با میانگین همکده: {difference}\n"
                       f"وضعیت: {status(result)}\nپاداش: "
                       f"{PENDING if status(result) == PENDING else money(result.award)}")
            messages.append(OutboundMessage(reward_id, slot, name, team.username, team.contact,
                                            message, report_destination=True))

    info = [("زمان محاسبه", f"روز {at_minute(slot_jdt)}"), ("بازهٔ محاسبه", window),
            ("واحد مبالغ", "میلیون تومان"), ("قاعدهٔ پاداش", RULE)]
    headers = ["ردیف", "تیم", "سرپرست", "مدیر", "نفرات", "پاسخ‌داده", "تارگت اول", "تارگت دوم",
               "وصولی کل (میلیون تومان)", "اختلاف با میانگین (%)", "وضعیت پاداش", "پاداش (میلیون تومان)"]
    rows = [[index, item.team.name, item.team.contact.split("(")[0].strip(),
             item.team.manager, item.team.headcount, item.answered, *item.team.targets,
             millions(item.total_paid), round(float(item.coefficient_change), 2)
             if item.coefficient_change is not None else "—", status(item),
             "—" if status(item) == PENDING else millions(item.award)]
            for index, item in enumerate(results, 1)]
    totals = ["", "جمع", "", "", sum(row[4] for row in rows), sum(row[5] for row in rows),
              "", "", millions(total_paid), "", "", millions(total_award)]
    directory = OUTPUTS / slot_jdt.strftime("%Y_%m_%d_%H%M")
    directory.mkdir(parents=True, exist_ok=True)
    excel = directory / "گزارش پاداش ویژه سرپرستان همکده.xlsx"
    pdf = excel.with_suffix(".pdf")
    _write_xlsx(excel, title, info, headers, rows, totals, {9, 10, 12}, final=final,
                money_format="#,##0.00", palette=HAMKADEH_PALETTE, footer=REPORT_CREDIT,
                table_border_color="FFD9D9D9")
    write_hamkadeh_pdf(pdf, title, info, headers, rows, totals,
                       cards=summary_cards(total_paid, total_award, eligible, len(results)))
    for contact, username in FINAL_RECIPIENTS if final else CHANNELS:
        for path in (excel, pdf):
            messages.append(OutboundMessage(reward_id, slot, contact, username, contact, summary,
                                            image=str(path), report_destination=True))
    return messages
