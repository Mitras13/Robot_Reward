import re

POSITIVE = ("167244", "BDE8CA")
NEGATIVE = ("B42335", "F5BCC2")


def is_percent_column(header):
    return "%" in header or "٪" in header or "درصد" in header


def signed_style(value, percent=False):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if not percent and value >= 0:
            return None
        number = value
    elif isinstance(value, str):
        text = value.strip().replace("−", "-").replace("٫", ".").replace("٬", "").replace(",", "")
        percent = percent or text.endswith(("%", "٪"))
        text = text.rstrip("%٪").strip()
        if not (percent or text.startswith(("+", "-"))):
            return None
        if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", text):
            return None
        number = float(text)
    else:
        return None
    if not number:
        return None
    color, bar = POSITIVE if number > 0 else NEGATIVE
    return color, bar, min(abs(number), 100) / 100 if percent else 0
