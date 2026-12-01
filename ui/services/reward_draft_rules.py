import re
from collections import Counter
from itertools import zip_longest

import jdatetime
from Rewards import _invoices as invoices
METRICS = {
    "coefficient": "ضریب وصولی", "total": "مبلغ وصولی کل",
    "cartable": "مبلغ وصولی کارتابلی", "product": "تعداد واحد محصولات منتخب",
    "invoice": "تعداد فاکتور",
}

DEFAULT_MESSAGE = "{name} عزیز، مبلغ پاداش شما {amount} تومان است."

TIE_BREAKS = {"cartable_first": "کارتابلی، کل، نام", "total_first": "کل، کارتابلی، نام",
              "shared": "رتبهٔ مشترک برای امتیاز مساوی"}

BASE_COMMISSION = {"54": 15, "HK": 20}

WORK_MODES = {"both": "حضوری و دورکار", "onsite": "فقط حضوری", "remote": "فقط دورکار"}

COMPANIES = {"54": "۵۰۴۰", "HK": "همکده"}

KINDS = {"both": "هر دو", "cartable": "کارتابلی", "manual": "دستی"}

BASIS = {"collection": "فقط تاریخ وصول", "registered_collection": "ثبت و وصول در بازه"}

DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
PRODUCT_CODE = re.compile(r"([0-9]+)(?:\s*\(\s*[0-9]+\s*\))?")

def date_value(value):
    return jdatetime.datetime.strptime(value.translate(DIGITS), "%Y/%m/%d")

def clock(value):
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        raise ValueError("ساعت باید به شکل HH:MM باشد.")
    return value

def normalize_topic(text):
    return " ".join(str(text).translate(str.maketrans({"ي": "ی", "ك": "ک", "\u200c": " "})).casefold().split())


def product_code(value):
    match = PRODUCT_CODE.fullmatch(value.strip().translate(DIGITS))
    if not match:
        raise ValueError(f"کد «{value}» معتبر نیست. نمونهٔ کد 9370998 یا 9370998(2) است.")
    return match[1]


def pasted_rows(value, company):
    if company == "54":
        value = value.replace("\\", "\n")
    return [line.strip() for line in value.splitlines() if line.strip()]


def entered_rate_rows(form):
    return list(zip_longest(form.getlist("product_code"), form.getlist("pack_size"),
                            form.getlist("pack_amount"), fillvalue=""))


def product_rates(form, company, codes):
    if company == "54" and form.get("rates_entry") == "rows":
        rows = entered_rate_rows(form)
    else:
        rows = [line.split("|") for line in pasted_rows(form.get("item_rules", ""), company)]
    rates = []
    seen = set()
    for index, row in enumerate(rows, 1):
        if not any(part.strip() for part in row):
            continue
        if len(row) != 3:
            raise ValueError(f"ردیف {index}: کد یا موضوع، تعداد واحد در بسته و مبلغ را کامل وارد کنید.")
        key, size, amount = (part.strip() for part in row)
        if company == "54":
            try:
                key = product_code(key)
            except ValueError as error:
                raise ValueError(f"ردیف {index}: {error}") from None
        size = size.translate(DIGITS)
        amount = amount.translate(DIGITS).replace("٬", ",")
        if not re.fullmatch(r"[0-9]+", size) or not re.fullmatch(r"[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+", amount):
            raise ValueError(f"ردیف {index}: تعداد واحد و مبلغ هر بسته را به‌صورت عدد صحیح وارد کنید.")
        if len(size) > 4 or len(amount.replace(",", "")) > 13:
            raise ValueError(f"ردیف {index}: تعداد واحد یا مبلغ هر بسته خارج از محدوده است.")
        divisor, award = int(size), int(amount.replace(",", ""))
        if not 1 <= divisor <= 1000 or not 1 <= award <= 10**12:
            raise ValueError(f"ردیف {index}: تعداد واحد و مبلغ هر بسته باید مثبت و در محدوده باشند.")
        normalized = normalize_topic(key)
        if normalized in seen:
            raise ValueError(f"ردیف {index}: «{key}» تکراری است. برای هر محصول فقط یک نرخ ثبت کنید.")
        if company != "54" and key not in codes:
            raise ValueError(f"ردیف {index}: «{key}» را به فهرست موضوع‌های منتخب اضافه کنید.")
        seen.add(normalized)
        rates.append([key, divisor, award])
    if not rates:
        raise ValueError("حداقل یک محصول با تعداد واحد در بسته و مبلغ پاداش وارد کنید.")
    if company != "54" and seen != {normalize_topic(key) for key in codes}:
        raise ValueError("برای هر موضوع منتخب یک نرخ وارد کنید.")
    return rates

def period_bounds(settings):
    first = date_value(settings["from"])
    last = date_value(settings["to"])
    h1, m1 = map(int, settings.get("from_time", "00:00").split(":"))
    h2, m2 = map(int, settings.get("to_time", "23:59").split(":"))
    return first.replace(hour=h1, minute=m1), last.replace(hour=h2, minute=m2, second=59)

def preview(settings, invoice_path, roster_path, *, cutoff=None, audit=None):
    company = settings["company"]
    start, end = period_bounds(settings)
    if cutoff is not None:
        end = min(end, cutoff)
    data = invoices.collected(
        invoices.load_invoices(invoice_path, company, strict_serials=True), start, end
    )
    if settings["basis"] == "registered_collection":
        registered = invoices._ts(data["تاریخ ثبت"])
        data = data[registered.between(start.strftime(invoices._TS_FMT), end.strftime(invoices._TS_FMT))]
    data = data.loc[~data["seller"].str.contains("تست", regex=False)]
    if audit is not None:
        audit["last_collection"] = data["collected_at"].max() if not data.empty else "—"
    total = data.groupby("seller")["amount_toman"].sum().to_dict()
    cartable = data[data["cartable"]].groupby("seller")["amount_toman"].sum().to_dict()
    if settings["kind"] == "cartable":
        data = data[data["cartable"]]
    elif settings["kind"] == "manual":
        data = data[data["نوع ثبت فاکتور"].isin(("دستی", "ثبت دستی"))]
    metric = settings.get("metric", "legacy")
    if metric != "product" and settings["codes"] and company == "54":
        data = data.loc[invoices.has_product(data, settings["codes"])]
    report_invoices = data
    roster = invoices.load_sellers(roster_path, company)
    known = set(roster.loc[~roster["seller"].str.contains("تست", regex=False), "seller"])
    item_awards = {}
    counts = Counter(data["seller"])
    scores = counts
    if metric in ("total", "cartable", "coefficient"):
        amounts = data if metric == "total" else data[data["cartable"]]
        report_invoices = amounts
        scores = amounts.groupby("seller")["amount_toman"].sum().to_dict()
        if metric == "coefficient":
            answered = roster.set_index("seller")["answered"].to_dict()
            scores = {name: amount / answered[name] for name, amount in scores.items()
                      if answered.get(name, 0) > 0}
    elif metric == "product":
        column = "کد محصولات" if company == "54" else "نام پکیج به همراه تعداد"
        if column not in data:
            raise ValueError(f"فایل فاکتورها ستون «{column}» ندارد.")
        rules = [(normalize_topic(key), divisor, amount)
                 for key, divisor, amount in settings.get("item_rates", [])]
        if not rules:
            rules = [(normalize_topic(key), 1, 0) for key in settings["codes"]]
        rules.sort(key=lambda rule: -len(rule[0]))
        matched_invoices = Counter()
        matched_rows = []
        units = Counter()
        item_awards = Counter()
        for index, seller, description in zip(data.index, data["seller"], data[column]):
            # Package prices can contain commas. Split after the quantity marker.
            if company == "54":
                items = re.findall(r"([0-9]+)\(([0-9]+)\)", description)
            else:
                items = re.findall(r"(.*?)\s*با تعداد\s*-\s*(\d+)\s*[,،;]?\s*", description)
            invoice_units = invoice_award = 0
            for item, quantity in items:
                item = normalize_topic(item.strip(" ,،;"))
                rule = next((rule for rule in rules if (rule[0] == item if company == "54" else rule[0] in item)), None)
                if rule:
                    count = int(quantity) // rule[1]
                    invoice_units += count
                    invoice_award += count * rule[2]
            if invoice_units:
                matched_rows.append(index)
                matched_invoices[seller] += 1
                units[seller] += invoice_units
                item_awards[seller] += invoice_award
        counts = matched_invoices
        scores = matched_invoices if settings.get("product_count") == "invoices" else units
        report_invoices = data.loc[matched_rows]
    invoice_team = (
        report_invoices.groupby("seller")[["supervisor", "sarparast"]]
        .agg(invoices._mode).to_dict("index")
    )
    roster_team = roster.set_index("seller")[["seller_supervisor", "seller_sarparast"]].to_dict("index")
    candidates = set(settings["people"]) if settings["people"] else known | set(counts)
    if settings.get("work_mode") == "onsite":
        candidates &= set(invoices.in_person(roster)["seller"])
    elif settings.get("work_mode") == "remote":
        candidates &= set(roster.loc[roster["remote"], "seller"])
    candidates = {person for person in candidates if "تست" not in person}
    if settings.get("sales_roster_only"):
        candidates &= known
    missing = candidates - (known | set(counts))
    if missing:
        raise ValueError("اشخاص یافت نشدند: " + "، ".join(sorted(missing)))
    floor = settings.get("minimum_cartable", 0)
    tie_break = settings.get("tie_break", "cartable_first")
    first, second = (total, cartable) if tie_break == "total_first" else (cartable, total)

    def eligible(person):
        paid = cartable.get(person, 0)
        score = scores.get(person, 0)
        if total.get(person, 0) < settings.get("minimum_total", 0):
            return False
        if paid < floor or (floor and settings.get("strict_cartable") and paid == floor):
            return False
        if metric == "coefficient":
            return score > 0 or (settings.get("allow_zero_coefficient") and paid > 0)
        return score >= settings["minimum"]

    qualified_names = sorted(
        filter(eligible, candidates),
        key=lambda person: (-scores.get(person, 0), -first.get(person, 0), -second.get(person, 0), person),
    )
    ranks = {}
    previous_score = None
    for position, person in enumerate(qualified_names, 1):
        score = scores.get(person, 0)
        if tie_break != "shared" or score != previous_score:
            rank = position
        ranks[person] = rank
        previous_score = score
    result = []
    audience = settings["audience"]
    message_people = set(settings.get("message_people", ()))
    if audience == "custom":
        missing_people = message_people - candidates
        if missing_people:
            raise ValueError("این افراد در جامعهٔ گزارش پیدا نشدند: " + "، ".join(sorted(missing_people)))
    payout = settings.get("payout", "fixed")
    for person in qualified_names + sorted(candidates - set(qualified_names)):
        count = counts[person]
        score = scores.get(person, 0)
        rank = ranks.get(person)
        qualified = rank is not None
        final_commission = None
        if payout == "commission":
            base = BASE_COMMISSION[company]
            increase = next((pct for last, pct in settings["tiers"] if rank and rank <= last), 0)
            final_commission = round(base * (1 + increase / 100), 2)
            amount = round(total.get(person, 0) * (final_commission - base) / 100)
            qualified = increase > 0
        elif payout == "cash_rank":
            amount = next((award for last, award in settings["tiers"] if rank and rank <= last), 0)
            qualified = amount > 0
        elif payout == "per_unit":
            amount = count * settings["rate"] if qualified else 0
        elif payout == "item_rates":
            amount = item_awards.get(person, 0) if qualified else 0
        elif payout == "report":
            amount = 0
        else:
            amount = (count * settings["rate"] if metric == "legacy" else settings["rate"]) if qualified else 0
        show_message = audience == "all" or (audience == "eligible" and qualified)
        if audience == "custom":
            show_message = person in message_people
        if payout != "report" and show_message:
            message = re.sub(r"\{(name|count|amount)\}", lambda match: {
                "name": person, "count": str(count), "amount": f"{amount:,}",
            }[match[1]], settings["message"])
        else:
            message = ""
        team = invoice_team.get(person, {})
        registered_team = roster_team.get(person, {})
        result.append({
            "person": person, "rank": rank, "count": count, "score": score,
            "amount": amount, "message": message, "commission": final_commission, "qualified": qualified,
            "supervisor": team.get("supervisor") or registered_team.get("seller_supervisor", ""),
            "sarparast": team.get("sarparast") or registered_team.get("seller_sarparast", ""),
        })
    return result


def form_values(form):
    values = form.to_dict()
    values["codes"] = form.get("codes", "").splitlines()
    values["message_people"] = form.get("message_people", "").splitlines()
    values["tiers"] = list(zip_longest(form.getlist("tier_rank"), form.getlist("tier_increase"), fillvalue=""))
    values["rate_rows"] = entered_rate_rows(form)
    values["report_formats"] = form.getlist("report_formats")
    values["report_recipient_names"] = form.getlist("report_recipients")
    return values


def validate_delivery(form, directory, *, activating=True):
    mode = form.get("send_mode", "personal")
    if mode not in ("personal", "report", "both"):
        raise ValueError("نوع ارسال پاداش را انتخاب کنید.")
    if mode == "personal":
        return {"send_mode": mode}
    formats = set(form.getlist("report_formats"))
    if formats - {"xlsx", "pdf"} or (activating and not formats):
        raise ValueError("حداقل یکی از قالب‌های اکسل و PDF را برای ارسال گزارش انتخاب کنید.")
    names = list(dict.fromkeys(
        line.strip() for value in form.getlist("report_recipients")
        for line in value.splitlines() if line.strip()
    ))
    if len(names) > 20 or (activating and not names):
        raise ValueError("در بخش «گیرندگان فایل گزارش» حداقل یک نام از فهرست انتخاب کنید یا یوزرنیم دقیق را با @ وارد کنید.")
    resolved = {
        name: name[1:] if re.fullmatch(r"@[A-Za-z0-9._-]{1,128}", name) else directory.get(name)
        for name in names
    }
    unknown = [name for name, username in resolved.items() if not username]
    if unknown:
        raise ValueError("این مقصدهای گزارش در دفترچهٔ ربات ثبت نشده‌اند: " + "، ".join(unknown))
    recipients = {}
    for name, username in resolved.items():
        recipients.setdefault(username.casefold(), [name, username])
    return {"send_mode": mode, "report_formats": sorted(formats),
            "report_recipients": list(recipients.values())}


def validate_schedule(form, settings, now, previous=None):
    send_from = form.get("send_from", "").strip()
    send_to = form.get("send_to", "").strip()
    schedule_times = form.get("times", "").strip()
    enabled = form.get("enabled") == "1"
    if not any((send_from, send_to, schedule_times, enabled)):
        return {"enabled": False}
    if enabled and not all((send_from, send_to, schedule_times)):
        raise ValueError("برای زمان‌بندی، تاریخ شروع، تاریخ پایان و ساعت ارسال را کامل وارد کنید.")
    try:
        first = date_value(send_from) if send_from else None
        last = date_value(send_to) if send_to else None
    except ValueError:
        raise ValueError("تاریخ ارسال را به شکل سال/ماه/روز شمسی وارد کنید.") from None
    if first and last and not 0 <= (last.togregorian() - first.togregorian()).days <= 370:
        raise ValueError("بازهٔ ارسال باید مرتب و حداکثر ۳۷۱ روز باشد.")
    slots = set()
    for token in re.split(r"[,،;؛|\n]+", schedule_times):
        token = token.strip().translate(DIGITS)
        if token:
            try:
                slots.add(clock(token.zfill(5)))
            except ValueError:
                raise ValueError(f"ساعت ارسال «{token}» معتبر نیست. نمونه: 15:30.") from None
    slots = sorted(slots)
    if schedule_times and not slots:
        raise ValueError("حداقل یک ساعت ارسال وارد کنید.")
    if len(slots) > 24:
        raise ValueError("حداکثر ۲۴ ساعت ارسال در روز قابل ثبت است.")
    send_from = first.strftime("%Y/%m/%d") if first else ""
    send_to = last.strftime("%Y/%m/%d") if last else ""
    scheduled_at = now.strftime("%Y/%m/%d %H:%M")
    if enabled:
        if settings["payout"] == "report" and settings.get("send_mode", "personal") != "report":
            raise ValueError("برای مدل «فقط رتبه‌بندی و گزارش»، نوع ارسال را «فقط فایل گزارش» انتخاب کنید.")
        final_slot = f"{send_to} {slots[-1]}"
        if final_slot <= scheduled_at:
            raise ValueError(f"آخرین نوبت ارسال ({final_slot}) گذشته است. ساعت آینده انتخاب کنید یا «ذخیره بدون ارسال» را بزنید.")
        if final_slot < period_bounds(settings)[0].strftime("%Y/%m/%d %H:%M"):
            raise ValueError("آخرین نوبت ارسال قبل از شروع بازهٔ محاسبه است. تاریخ و ساعت ارسال را اصلاح کنید.")
    schedule = {"send_from": send_from, "send_to": send_to, "times": slots, "enabled": enabled}
    if enabled and previous and all(previous.get(key) == value for key, value in schedule.items()):
        scheduled_at = previous.get("scheduled_at", scheduled_at)
    return {**schedule, "scheduled_at": scheduled_at}


def validate_draft(form):
    def fields(key):
        return [line.strip() for line in form.get(key, "").splitlines() if line.strip()]

    settings = {key: form.get(key, "").strip() for key in (
        "company", "kind", "basis", "from", "to", "audience", "message"
    )}
    if form.get("send_mode") == "report":
        settings["audience"] = "eligible"
    name = form.get("name", "").strip()
    metric = form.get("metric", "invoice")
    if (not name or settings["company"] not in COMPANIES
            or (settings["kind"] not in KINDS and not (not settings["kind"] and metric in ("cartable", "coefficient")))
            or settings["basis"] not in BASIS or settings["audience"] not in ("all", "eligible", "custom")):
        raise ValueError("مشخصات پاداش معتبر نیست.")
    try:
        first, last = (date_value(settings[key]) for key in ("from", "to"))
    except ValueError:
        raise ValueError("تاریخ شمسی را به شکل سال/ماه/روز وارد کنید.") from None
    if not 0 <= (last.togregorian() - first.togregorian()).days <= 370:
        raise ValueError("بازه باید مرتب و حداکثر ۳۷۱ روز باشد.")
    settings["from"] = first.strftime("%Y/%m/%d")
    settings["to"] = last.strftime("%Y/%m/%d")
    for key, default in (("from_time", "00:00"), ("to_time", "23:59")):
        settings[key] = clock(form.get(key) or default)
    if period_bounds(settings)[1] < period_bounds(settings)[0]:
        raise ValueError("پایان بازهٔ فاکتور پیش از آغاز است.")
    settings["tie_break"] = form.get("tie_break", "cartable_first")
    settings["allow_zero_coefficient"] = form.get("allow_zero_coefficient") == "1"
    settings["strict_cartable"] = form.get("strict_cartable") == "1"
    settings["sales_roster_only"] = form.get("sales_roster_only") == "1"
    if settings["tie_break"] not in TIE_BREAKS:
        raise ValueError("قاعدهٔ رتبه‌بندی معتبر نیست.")
    settings["metric"] = metric
    if settings["metric"] not in METRICS:
        raise ValueError("روش محاسبه را انتخاب کنید.")
    if settings["metric"] in ("cartable", "coefficient"):
        if settings["kind"] == "manual":
            raise ValueError("معیار ضریب یا وصولی کارتابلی با فاکتور دستی سازگار نیست.")
        settings["kind"] = "cartable"
    settings["people"] = []
    settings["message_people"] = list(dict.fromkeys(fields("message_people"))) if settings["audience"] == "custom" else []
    if settings["audience"] == "custom" and not settings["message_people"]:
        raise ValueError("برای مخاطبان دلخواه، حداقل یک نام وارد کنید.")
    settings["message"] = settings["message"] or DEFAULT_MESSAGE
    company = settings["company"]
    settings["work_mode"] = form.get("work_mode", "both")
    settings["payout"] = form.get("payout", "fixed")
    if settings["work_mode"] not in WORK_MODES or settings["payout"] not in ("fixed", "commission", "cash_rank", "per_unit", "item_rates", "report"):
        raise ValueError("جامعهٔ کارشناسان یا نحوهٔ پرداخت معتبر نیست.")
    settings["product_count"] = form.get("product_count", "quantity")
    if settings["product_count"] not in ("quantity", "invoices"):
        raise ValueError("واحد شمارش محصول معتبر نیست.")
    settings["codes"] = []
    if metric == "product" and (company != "54" or settings["payout"] != "item_rates"):
        codes = pasted_rows(form.get("codes", ""), company)
        if company == "54":
            codes = [product_code(code) for code in codes]
        settings["codes"] = list(dict.fromkeys(codes))
        if not settings["codes"]:
            raise ValueError("حداقل یک کد محصول یا موضوع بسته وارد کنید.")
    settings["minimum_cartable"] = int(form.get("minimum_cartable") or 0)
    if not 0 <= settings["minimum_cartable"] <= 10**12:
        raise ValueError("حداقل وصول کارتابلی خارج از محدوده است.")
    settings["item_rates"] = []
    if settings["payout"] == "item_rates":
        if settings["metric"] != "product" or settings["product_count"] != "quantity":
            raise ValueError("نرخ جداگانه فقط با شمارش تعداد بسته یا واحد محصول قابل استفاده است.")
        settings["item_rates"] = product_rates(form, company, settings["codes"])
        if company == "54":
            settings["codes"] = [key for key, _, _ in settings["item_rates"]]
    settings["minimum_total"] = int(form.get("minimum_total") or 0)
    settings["minimum"] = 1 if settings["metric"] == "coefficient" else int(form.get("minimum") or 1)
    settings["rate"] = int(form.get("rate") or 0) if settings["payout"] in ("fixed", "per_unit") else 0
    if not 0 <= settings["minimum_total"] <= 10**12 or not 1 <= settings["minimum"] <= 10**12:
        raise ValueError("حداقل وصول کل و حد نصاب معیار را بررسی کنید.")
    if settings["payout"] in ("fixed", "per_unit") and not 1 <= settings["rate"] <= 10**12:
        raise ValueError("مبلغ پاداش باید مثبت و در محدوده باشد.")
    settings["tiers"] = []
    if settings["payout"] in ("commission", "cash_rank"):
        for index, (rank, increase) in enumerate(zip_longest(
                form.getlist("tier_rank"), form.getlist("tier_increase"), fillvalue=""), 1):
            if not rank and not increase:
                continue
            try:
                pair = (int(rank), float(increase) if settings["payout"] == "commission" else int(increase))
            except ValueError:
                raise ValueError(f"پلکان {index}: رتبه و درصد افزایش را کامل و عددی وارد کنید.") from None
            max_award = 100 * (100 / BASE_COMMISSION[company] - 1) if settings["payout"] == "commission" else 10**12
            if not 1 <= pair[0] <= 10000 or not 0 < pair[1] <= max_award:
                raise ValueError(f"پلکان {index}: پایان رتبه یا مبلغ / درصد پلکان خارج از محدوده است.")
            settings["tiers"].append(pair)
        ranks = [rank for rank, _ in settings["tiers"]]
        if not ranks or sorted(set(ranks)) != ranks:
            raise ValueError("حداقل یک پلکان وارد کنید. پایان رتبه‌ها باید یکتا و صعودی باشد.")
    return name, settings
