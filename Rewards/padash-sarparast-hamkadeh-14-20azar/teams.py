from dataclasses import dataclass
import re

from core.reward_helpers import norm_name


@dataclass(frozen=True)
class Team:
    name: str
    manager: str
    headcount: int
    targets: tuple[int, int]
    contact: str
    username: str


TEAMS = (
    Team("ایگلز* C", "شاهین قاسمی", 36, (2261, 2487),
         "مهری کرمی (سرپرست همکده)", "mehrikarami"),
    Team("زئوس* B", "شاهین قاسمی", 79, (5095, 5605),
         "امیرحسین باغبانیان (سرپرست همکده)", "a.baghbanian"),
    Team("رکورد E", "شاهین قاسمی", 47, (2994, 3293),
         "شهرزاد کلانکی (سرپرست همکده)", "sh.kalanaki2"),
    Team("نوبل C", "عرفان مهدی‌پور", 73, (4610, 5071),
         "فاطمه فریدونی (سرپرست همکده)", "ffereydooni"),
    Team("ارتش ستاره‌ها A**", "عرفان مهدی‌پور", 95, (6000, 6600),
         "آزاده غفاری  (سرپرست همکده)", "aghafary"),
    Team("پرسپولیس A**+", "عرفان مهدی‌پور", 136, (8590, 9449),
         "مهدی نفری (سرپرست فروش همکده)", "m.nafarii"),
)


def team_key(name):
    normalized = norm_name(name.replace("ي", "ی").replace("ك", "ک").replace("\u200c", " "))
    return norm_name(re.sub(r"[A-E*+]", "", normalized))
