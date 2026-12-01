"""
ersal-mojadad-gozareshat-nahaei-mehr-3nafar/requirements.py

One-off (user 2026-10-25 = 1405/08/03): the final report of every Mehr
reward that has ended is rebuilt from a FRESH download - so invoices posted /
accepted in the hours after each campaign closed are included - and sent ONLY
to پگاه خزائی, لیلا اکبرلو and میترا سرخوش, one PDF + one xlsx per reward,
each file named with the reward's full name and exact window:

  padash-zaribvosoli-5040-18-30mehr            18 -> 30 مهر  (SP.54.SPK)
  padash-zaribvosoli-hamkadeh-11-25mehr        11 -> 25 مهر  (SP.HK.SPK, own window)
  gozaresh-jame-padash-hamkadeh-mehr           11 -> 30 مهر  (SP.HK.SPK + HK.FCP)
  padash-supervisor-hamkadeh-goroh1-11-30mehr  11 -> 30 مهر  (SP.HK.SPK)
  padash-supervisor-hamkadeh-goroh2-11-30mehr  11 -> 30 مهر  (SP.HK.SPK)
  padash-sarparast-hamkadeh-11-30mehr          11 -> 30 مهر  (HK.FCP)

Every window is the source reward's own CAMPAIGN_START..CAMPAIGN_END, read
from its requirements module so the two can never drift apart. raw_paths is
keyed by downloader name, so the second SP.HK.SPK window (کارشناسان همکده,
ends 25 مهر) is fetched by builder.py itself - same approach as
gozaresh-jame-padash-hamkadeh-mehr/builder.py._karshenas_spk().
"""

import importlib

ZARIB_5040 = "padash-zaribvosoli-5040-18-30mehr"
ZARIB_HAMKADEH = "padash-zaribvosoli-hamkadeh-11-25mehr"
JAME_HAMKADEH = "gozaresh-jame-padash-hamkadeh-mehr"


def _req(reward_id):
    return importlib.import_module(f"Rewards.{reward_id}.requirements")


def get_requirements(slot_jdt):
    z5040 = _req(ZARIB_5040)
    jame = _req(JAME_HAMKADEH)
    start, end = jame.CAMPAIGN_START, jame.CAMPAIGN_END
    return [
        {"downloader": "SP.HK.SPK", "period_start": start, "period_end": end},
        {"downloader": "HK.FCP", "period_start": start, "period_end": end},
        {"downloader": "SP.54.SPK", "period_start": z5040.CAMPAIGN_START, "period_end": z5040.CAMPAIGN_END},
    ]
