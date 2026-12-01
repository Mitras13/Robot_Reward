"""Generate scheduled reward attachments from the panel's calculation rows."""

from html import escape
from pathlib import Path

from Rewards._final_report_3nafar import _write_xlsx, exact_window, fa
from Senders.message import OutboundMessage

OUTPUTS = Path(__file__).resolve().parents[1] / "outputs" / "manual-reports"
FORMAT_NAMES = {"xlsx": "اکسل", "pdf": "PDF"}


def _write_pdf(path, title, info, headers, rows, totals):
    from playwright.sync_api import sync_playwright

    def cells(values, tag="td"):
        return "".join(
            f"<{tag}>{escape(fa(f'{value:,}') if isinstance(value, (int, float)) else str(value))}</{tag}>"
            for value in values
        )

    details = "".join(f"<p><strong>{escape(label)}</strong> {escape(fa(value))}</p>"
                      for label, value in info)
    body = "".join(f"<tr>{cells(row)}</tr>" for row in rows)
    html = f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
<style>
body {{ font: 12px Tahoma, sans-serif; color: #17243b; }}
h1 {{ font-size: 22px; background: #2457a7; color: white; padding: 14px; }}
p {{ margin: 8px 0; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 16px; }}
th {{ background: #2457a7; color: white; }}
td, th {{ padding: 7px; border: 1px solid #d6e0ef; text-align: center; }}
td:nth-child(n+2):nth-child(-n+4) {{ text-align: right; overflow-wrap: anywhere; }}
tbody tr:nth-child(odd), .total {{ background: #eff5fc; }}
.total {{ font-weight: bold; }}
tr {{ break-inside: avoid; }}
</style>
<h1>{escape(title)}</h1>{details}
<table><thead><tr>{cells(headers, "th")}</tr></thead>
<tbody>{body}<tr class="total">{cells(totals)}</tr></tbody></table></html>"""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        try:
            page = browser.new_page()
            page.set_content(html)
            page.pdf(path=str(path), format="A4", landscape=True, print_background=True,
                     margin={"top": "12mm", "bottom": "12mm", "left": "10mm", "right": "10mm"})
        finally:
            browser.close()


def messages(settings, results, reward_id, slot, slot_jdt, start, end):
    from ui.services.reward_draft_rules import COMPANIES, METRICS

    title = settings["report_title"]
    window = exact_window(start, end)
    date_basis = "ثبت و وصول" if settings["basis"] == "registered_collection" else "وصول"
    invoice_kind = {"cartable": " کارتابلی", "manual": " دستی", "both": ""}[settings["kind"]]
    subject = f"{title} بر اساس {date_basis} فاکتور{invoice_kind}"
    score_label = ("تعداد بستهٔ کامل" if settings["payout"] == "item_rates"
                   else METRICS.get(settings["metric"], "معیار"))
    headers = ["رتبه", "کارشناس", "سوپروایزر", "سرپرست", "تعداد فاکتور",
               score_label, "پورسانت نهایی (%)", "پاداش (تومان)"]
    rows = [
        [int(row["rank"]), row["person"], row.get("supervisor") or "ثبت نشده",
         row.get("sarparast") or "ثبت نشده", int(row["count"]), round(float(row["score"]), 2),
         row["commission"] if row["commission"] is not None else "", int(row["amount"])]
        for row in results if row["rank"] is not None
    ]
    totals = ["جمع", "", "", "", sum(row[4] for row in rows), "", "", sum(row[-1] for row in rows)]
    info = [("شرکت", COMPANIES[settings["company"]]), ("موضوع", subject), ("بازهٔ محاسبه", window),
            ("کارشناسان رتبه‌بندی‌شده", len(rows)), ("مجموع پاداش (تومان)", totals[-1])]
    directory = OUTPUTS / reward_id / slot_jdt.strftime("%Y_%m_%d_%H%M")
    directory.mkdir(parents=True, exist_ok=True)
    outbound = []
    for extension in settings["report_formats"]:
        path = directory / f"گزارش پاداش.{extension}"
        if extension == "xlsx":
            # Names come from the sales CSV. Store any formula-like name as text.
            safe_rows = [[("'" + value) if isinstance(value, str) and value.startswith("=") else value
                          for value in row] for row in rows]
            _write_xlsx(path, title, info, headers, safe_rows, totals, {8}, final=False)
        else:
            _write_pdf(path, title, info, headers, rows, totals)
        caption = f"گزارش {FORMAT_NAMES[extension]} {title}\nموضوع: {subject}\nبازه: {window}"
        outbound.extend(
            OutboundMessage(reward_id, slot, name, username, name, caption,
                            image=str(path), report_destination=True)
            for name, username in settings["report_recipients"]
        )
    return outbound
