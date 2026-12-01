"""
elan-tamdid-padash-vosol-bastei-hamkadeh-20mehr/render.py

Same text to every recipient - wording approved by the user 2026-10-12,
text only.
"""

from Senders.message import OutboundMessage

TEXT = """سلام همکار عزیز همکده 🌸

📣 خبر خوب! 😍
🎁 «پاداش ویژه وصول کارتابلی کارشناسان همکده» تمدید شد!

⏰ این پاداش تا امروز دوشنبه ۲۰ مهر ساعت ۱۶:۰۰ ادامه داره 🔥
📌 مبنا همون قبلیه: وصول فاکتورهای کارتابلی

🎁 جدول پاداش (برای هر بسته):
🥉 بسته ۳ جلسه: ۵۰۰ هزار تومان
🥉 بسته ۴ جلسه: ۷۰۰ هزار تومان
🥈 بسته ۵ جلسه: ۹۰۰ هزار تومان
🥈 بسته ۷+۱ جلسه: ۱ میلیون و ۲۰۰ هزار تومان
🥇 بسته ۸+۱ جلسه: ۱ میلیون و ۴۰۰ هزار تومان
🥇 بسته ۱۰+۲ جلسه: ۱ میلیون و ۸۰۰ هزار تومان
🏆 بسته ۱۱+۲ جلسه: ۲ میلیون تومان
🏆 بسته ۱۲+۳ جلسه: ۲ میلیون و ۱۰۰ هزار تومان
👑 بسته ۱۴+۴ جلسه: ۲ میلیون و ۵۰۰ هزار تومان
💎 بسته ۱۵+۵ جلسه: ۲ میلیون و ۷۰۰ هزار تومان
📌 بسته ۲ جلسه‌ای مشمول نیست.

💪 هنوز فرصت داری درآمدت رو بیشتر کنی، پس از دستش نده! 🚀💰"""


def render(report, reward_id, slot):
    return [
        OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=name,
                        chat_user_id="", contact=name, text=TEXT)
        for name in report["recipients"]
    ]
