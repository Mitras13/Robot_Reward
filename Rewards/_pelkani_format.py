from html import escape
from pathlib import Path

from Rewards._final_report_3nafar import _date, fa
from Rewards._reward_cell_style import is_percent_column, signed_style

# Brand colors for reward attachments: Hamkadeh red, 5040 blue.
HAMKADEH_PALETTE = ("A31A37", "BF2544", "FCE9ED")
REPORT_CREDIT = "تهیه شده توسط واحد آنالیز گزارشات"


def at_minute(moment):
    return f"{_date(moment)} ساعت {fa(moment.strftime('%H:%M'))}"


def window_at_minute(start, end):
    return f"از {at_minute(start)} تا {at_minute(end)}"


def millions(toman):
    return round(toman / 1_000_000, 2)


def money(toman):
    if not toman:
        return "۰ تومان"
    value = f"{millions(toman):,.2f}".rstrip("0").rstrip(".")
    return f"{fa(value.replace('.', '٫').replace(',', '٬'))} میلیون تومان"


def summary_cards(collected, award, eligible, participant_count):
    return (
        ("وصولی کل", money(collected)),
        ("مجموع پاداش", money(award)),
        ("تعداد مشمولان پاداش", fa(eligible)),
        ("تعداد افراد بررسی‌شده", fa(participant_count)),
    )


def write_hamkadeh_pdf(path, title, info, headers, rows, totals, *, cards=(), notes=()):
    import pymupdf

    dark, accent, tint = HAMKADEH_PALETTE
    css = f"""
    body {{font-family: sans-serif; font-size: 10pt; color: #301922;}}
    h1 {{background-color: #{dark}; color: white; font-size: 19pt; padding: 10pt;}}
    p {{margin: 4pt 0;}}
    table {{width: 100%; margin-top: 12pt;}}
    th {{background-color: #{accent}; color: white;}}
    td, th {{border: 1px solid #E8BFC9; padding: 5pt; text-align: center;}}
    .shade {{background-color: #{tint};}}
    .cards td {{width: 25%; background-color: #{tint}; padding: 8pt; color: #{dark};}}
    .cards b {{font-size: 13pt;}}
    """

    bars = {}

    def cells(values, tag="td"):
        entries = []
        for header, value in zip(headers, values):
            percent = tag == "td" and is_percent_column(header)
            text = f"{value:,.2f}".rstrip("0").rstrip(".") if isinstance(value, (int, float)) else str(value)
            if percent and isinstance(value, (int, float)):
                text = f"{'+' if value > 0 else ''}{text}٪"
            style = signed_style(value, percent) if tag == "td" else None
            attrs = 'dir="rtl"'
            if style:
                color, bar, fraction = style
                attrs = f'dir="ltr" style="color:#{color};font-weight:bold"'
                if fraction:
                    identifier = f"percent-{len(bars)}"
                    attrs += f' id="{identifier}"'
                    bars[identifier] = (bar, fraction)
            entries.append(f'<{tag} {attrs}>{escape(fa(text))}</{tag}>')
        # Set the visual column order explicitly for right-to-left readers.
        return "".join(reversed(entries))

    details = "".join(f'<p dir="rtl"><b>{escape(label)}</b> {escape(value)}</p>'
                      for label, value in info)
    def card_row(items):
        cells = "".join(
            f'<td dir="rtl" style="width:{100 / len(items):g}%">'
            f'{escape(label)}<br><b>{escape(value)}</b></td>'
            for label, value in reversed(items)
        )
        return f'<table class="cards"><tr>{cells}</tr></table>'

    overview = "".join(card_row(cards[index:index + 4]) for index in range(0, len(cards), 4))
    footer = "".join(f'<p dir="rtl">{escape(note)}</p>' for note in notes)
    footer += f'<p dir="rtl"><b>{escape(REPORT_CREDIT)}</b></p>'
    with pymupdf.open() as document:
        offset = 0
        while True:
            bars.clear()
            batch = rows[offset:offset + (12 if offset == 0 else 19)]
            body = "".join(f'<tr class="{("shade" if index % 2 == 0 else "")}">{cells(row)}</tr>'
                           for index, row in enumerate(batch))
            last_page = offset + len(batch) == len(rows)
            if last_page:
                body += f'<tr class="shade">{cells(totals)}</tr>'
            heading = f'<h1 dir="rtl">{escape(title)}</h1>{overview}{details}' if offset == 0 else ""
            html = (f'{heading}<table><tr>{cells(headers, "th")}</tr>{body}</table>'
                    f'{footer if last_page else ""}')
            page = document.new_page(width=842, height=595)
            box = page.rect + (24, 22, -24, -22)
            spare, scale = page.insert_htmlbox(box, html, css=css, scale_low=0.75)
            if spare < 0:
                raise ValueError(f"PDF report page {document.page_count} does not fit")
            if bars:
                story = pymupdf.Story(html=html, user_css="body {margin:1px;}" + css)
                story.place(pymupdf.Rect(0, 0, box.width / scale, box.height / scale),
                            flags=pymupdf.mupdf.FZ_PLACE_STORY_FLAG_NO_OVERFLOW)

                def draw_bar(position):
                    if position.open_close != 1 or position.id not in bars:
                        return
                    bar, fraction = bars[position.id]
                    x0, y0, x1, y1 = position.rect
                    cell = pymupdf.Rect(box.x0 + (x0 - 4) * scale, box.y0 + (y0 - 4) * scale,
                                        box.x0 + (x1 + 4) * scale, box.y0 + (y1 + 4) * scale)
                    cell.x0 = cell.x1 - fraction * cell.width
                    rgb = tuple(int(bar[index:index + 2], 16) / 255 for index in (0, 2, 4))
                    page.draw_rect(cell, color=None, fill=rgb, fill_opacity=0.45)

                story.element_positions(draw_bar, {})
            if last_page:
                break
            offset += len(batch)
        document.save(Path(path))
