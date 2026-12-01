# Robot_Reward

> **قبل از هر تغییری بخون:** این پروژه قراره اکثر اوقات دست کسی باشه که فقط
> می‌خواد یک **پاداش جدید اضافه کند** یا یک پاداش موجود را روشن/خاموش کند.
> هیچ AI (چه Claude چه هر ابزار دیگری) حق ندارد معماری اصلی پروژه
> (main.py، tick.py، core/، Senders/، ui/، یا شکل فایل‌های config/) را تغییر
> دهد مگر این‌که کاربر **صریحاً و روشن** همین را از او خواسته باشد. اگر
> درخواست کاربر مبهم بود («یه پاداش جدید بساز»، «این رو درست کن»)، همیشه فرض
> کن منظورش کار در همان چارچوبِ یک پاداش است، نه تغییر معماری - و اگر شک
> داری، بپرس. جزئیات کامل: [.claude/rules/scope-boundaries.md](.claude/rules/scope-boundaries.md)

## این پروژه چیست

یک ربات خودکار است که برای هر «پاداش» (طرح ویژه/رتبه‌بندی شرکتی)، داده‌ی
مربوطه را از پنل‌های شرکت دانلود می‌کند، محاسبه‌ی همان پاداش را انجام می‌دهد،
و پیام شخصی‌سازی‌شده را برای هر نفر از طریق پیام‌رسان داخلی (پیام‌رسان.py)
ارسال می‌کند - همه‌چیز زمان‌بندی‌شده و بدون دخالت دستی.

## نقشه‌ی معماری

```mermaid
flowchart TD
    Main[main.py] --> Tick[tick.py]
    Main --> Tokens[بررسی توکن‌ها]
    Main --> Panel[پنل Flask]
    Main --> Sender[ترد ارسال]
    Config[config/rewards.csv] --> Tick
    Tick --> Runner[core/reward_runner.py]
    Runner --> Download[API_Downloader]
    Runner --> Campaign[محاسبه و ساخت پیام در Rewards]
    Runner --> Outbox[صف پایدار ارسال]
    Outbox --> Sender
    Panel --> Drafts[پیش‌نویس دستی و پیش‌نمایش CSV]
    Drafts --> DraftStore[(SQLite پیش‌نویس‌ها)]
    Panel --> Broadcast[پیام انبوه]
    Broadcast --> Jobs[core/broadcast_jobs.py]
```

```
main.py            نقطه‌ی ورود واقعی - فرآیند دائمی. سه ترد پس‌زمینه
                    (تیک هر ۲ ثانیه، چک توکن هر ۱۵ دقیقه، ترد سندر) را
                    استارت می‌زند، بعد پنل Flask را سرو می‌کند (بلاک می‌شود).
tick.py            یک تیک: config/rewards.csv را می‌خواند، برای هر پاداش
                    فعال چک می‌کند اسلاتی due هست یا نه، و اجراش را می‌فرستد.
                    main.py هر ۲ ثانیه همین را صدا می‌زند.

core/
  reward_runner.py  اجرای کامل پایپ‌لاین یک پاداش (دانلود→محاسبه→رندر) در
                    ترد خودش - هیچ‌وقت برای اضافه‌کردن پاداش جدید ویرایش
                    نمی‌شود.
  scheduling.py     مینی‌زبان schedule.csv (days,times) + منطق کچ‌آپ‌وان‌س.
  runlog.py         لاگ عمومی/دووم‌دار هر اجرا (run/item) - پایه‌ی هم
                    resume-after-crash و هم دیتای زنده‌ی داشبورد.
  slot_log.py       تاریخچه‌ی وضعیت هر اسلات (running/done/failed/skipped).
  live_state.py     وضعیت لحظه‌ای (چه دانلودی الان در جریانه) - فقط برای
                    نمایش، هیچ تصمیمی از روی این گرفته نمی‌شود.

Rewards/{id}/       هر پاداش کاملاً مستقل و ایزوله. قرارداد ۴ فایلی:
  schedule.csv        days,times (چه روز/ساعتی اجرا شود)
  requirements.py     get_requirements(slot_jdt) -> چه داده‌ای از کجا بگیر
  builder.py          build(raw_paths, slot_jdt) -> report (منطق محاسبه)
  render.py           render(report, reward_id, slot) -> پیام‌های نهایی
  (نمونه‌ی کامل کامنت‌گذاری‌شده: Rewards/TEMPLATE/)

API_Downloader/     دانلودرهای مشترک (یک ماژول به ازای هر منبع/شرکت).
Senders/            موتور ارسال مشترک - payamresan.py آداپتور اصلی است؛
                    send_message.py (v1) و send_message_v2.py (v2) دو
                    پیاده‌سازی موازی‌اند، پرچم فعال: config/sender_version.txt.
ui/                 پنل Flask (چند صفحه، blueprints + templates + static).
                    صفحه‌ی وضعیت زنده (/) و تنظیمات (/settings).
config/             rewards.csv (فهرست پاداش‌ها) + sender_version.txt.
logs/               همه‌چیز runtime - machine-local، هیچ‌وقت commit نمی‌شود.
```

## برای اضافه کردن یک پاداش جدید

از اسکیل `add-reward` استفاده کن (خودکار فعال می‌شود وقتی بگویی «می‌خوام
یه پاداش جدید بسازم») - این اسکیل با پرسیدن سوال، همه‌ی چیزی که برای ساخت
یک پاداش کامل لازم است را از کاربر می‌گیرد و پوشه‌اش را می‌سازد. جزئیات:
[.claude/skills/add-reward/SKILL.md](.claude/skills/add-reward/SKILL.md)

## قواعد کلیدی

- **فایل‌های وندوری را دست‌نزن مگر عمدی و مستندشده** -
  [.claude/rules/vendored-files.md](.claude/rules/vendored-files.md)
- **قرارداد زبان/انکدینگ**: فارسی فقط در UI/محتوای پیام، لاگ‌ها انگلیسی؛
  encoding هر فایل کانفیگ باید با خواننده‌ی همان فایل یکی باشد -
  [.claude/rules/encoding.md](.claude/rules/encoding.md)
- **قرارداد git** - [.claude/rules/git-conventions.md](.claude/rules/git-conventions.md)
- **مرز دامنه‌ی کار AI** (معماری vs. کار روی یک پاداش) -
  [.claude/rules/scope-boundaries.md](.claude/rules/scope-boundaries.md)

- **پورت‌های ممنوع روی این سرور**: هیچ پنل یا سرویسی نباید روی `8765`،
  `5000`، `9000` یا `8080` بالا بیاید (قبلاً استفاده شده‌اند). پنل همین پروژه
  روی `8770` است (`DASHBOARD_PORT` در `main.py`).

## دستورات رایج

- اجرای دائمی: `main.bat` (یا `pythonw main.py`)
- تست یک تیک به‌تنهایی: `run_tick.bat` (یا `python tick.py`)
- ری‌استارت امن (بعد از تغییر کد): از دستور `/restart-app` استفاده کن -
  خودش قبل از ری‌استارت چک می‌کند batch در حال ارسالی وجود نداشته باشد.
- **مهم:** پایتون کد را هنگام اجرا لود می‌کند و دیگر hot-reload نمی‌کند -
  بعد از هر ویرایش `.py`، باید فرآیند را ری‌استارت کنی تا تغییرات واقعاً
  اعمال شوند.
