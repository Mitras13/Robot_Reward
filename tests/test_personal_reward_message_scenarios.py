import importlib
import unittest
from unittest.mock import patch

import jdatetime
import pandas as pd


RENDERERS = (
    importlib.import_module("Rewards.payam-karshenasan-zaribvosoli-hamkadeh-1-30azar.render"),
    importlib.import_module("Rewards.payam-karshenasan-zaribvosoli-5040-1-30azar.render"),
)


def _row(renderer, name, rank, floor_gap_toman=0, paid_coe=1.0):
    builder = renderer.builder
    valid_rank = rank is not None
    return {
        "کارشناس": name,
        "rank": float(rank) if valid_rank else float("nan"),
        "qualified": valid_rank,
        "paid_coe": paid_coe,
        "paid": 80.0,
        "cartable_paid": (builder.MIN_CARTABLE_MILLION if valid_rank
                          else builder.MIN_CARTABLE_MILLION - floor_gap_toman / 1_000_000),
        "increase_pct": builder.increase_pct_for_rank(rank),
        "final_commission_pct": builder.final_commission_pct(builder.increase_pct_for_rank(rank)),
        "extra_toman": 0,
        "floor_gap_toman": floor_gap_toman,
    }


class PersonalRewardMessageScenarioTests(unittest.TestCase):
    def test_5040_personal_messages_are_not_cancelled_by_a_low_qualified_count(self):
        renderer = RENDERERS[1]
        row = _row(renderer, "Low Qualified", None, floor_gap_toman=2_500_000)
        report = {
            "n_qualified": 1,
            "slot_jdt": jdatetime.datetime(1405, 9, 3, 17, 10),
            "period_end": jdatetime.datetime(1405, 9, 3, 17, 10),
            "table": pd.DataFrame([row]),
        }
        with patch.object(renderer, "_previous_ranks", return_value=None):
            messages = renderer.render(report, "test-reward", "17:10")
        self.assertEqual(len(messages), 1)

    def test_hamkadeh_extra_reward_uses_total_paid_not_cartable_paid(self):
        builder = importlib.import_module(
            "Rewards.padash-zaribvosoli-hamkadeh-17-30aban.builder"
        )
        paid_million = 50
        cartable_million = 30
        final_pct = builder.final_commission_pct(200)
        extra = builder.extra_toman(paid_million, final_pct)
        expected = int(round(paid_million * 1_000_000 * (final_pct - builder.BASE_COMMISSION_PCT) / 100))
        self.assertEqual(extra, expected)
        self.assertNotEqual(extra, int(round(cartable_million * 1_000_000 * (final_pct - builder.BASE_COMMISSION_PCT) / 100)))

    def test_site_is_not_treated_as_an_expert_in_both_campaign_builders(self):
        builders = (
            importlib.import_module("Rewards.payam-karshenasan-zaribvosoli-hamkadeh-1-30azar.builder"),
            importlib.import_module("Rewards.payam-karshenasan-zaribvosoli-5040-1-30azar.builder"),
            importlib.import_module("Rewards.padash-zaribvosoli-hamkadeh-1-30azar.builder"),
            importlib.import_module("Rewards.padash-zaribvosoli-5040-1-30azar.builder"),
        )
        for builder in builders:
            with self.subTest(builder=builder.__name__):
                self.assertFalse(builder._is_expert_name("سایت"))
                self.assertFalse(builder._is_expert_name("سایت همکده"))
                self.assertFalse(builder._is_expert_name("همکده"))
                self.assertTrue(builder._is_expert_name("کارشناس نمونه RW"))

    def test_all_statuses_and_transitions_are_rendered_for_both_campaigns(self):
        for renderer in RENDERERS:
            with self.subTest(renderer=renderer.__name__):
                builder = renderer.builder
                threshold = builder.REWARDED_COUNT
                rows = [
                    _row(renderer, "First Agent", 1),
                    _row(renderer, "Lost First", 2),
                    _row(renderer, "Eligible Agent", 3),
                    _row(renderer, "Not Yet", None, floor_gap_toman=2_500_000),
                    _row(renderer, "Near Reward", threshold + 3),
                ]
                previous = {
                    "First Agent": 2,
                    "Lost First": 1,
                    "Eligible Agent": 3,
                    "Not Yet": None,
                    "Near Reward": threshold + 12,
                    "Missing Former First": 1,
                }
                report = {
                    "slot_jdt": jdatetime.datetime(1405, 9, 2, 15, 0),
                    "period_end": jdatetime.datetime(1405, 9, 2, 15, 0),
                    "table": pd.DataFrame(rows),
                }
                with patch.object(renderer, "_previous_ranks", return_value=previous):
                    messages = renderer.render(report, "test-reward", "15:00")

                self.assertEqual(len(messages), 6)
                texts = {message.panel_user_id: message.text for message in messages}
                self.assertIn("تبریک", texts["First Agent"])
                self.assertIn("رتبه فعلی", texts["Lost First"])
                self.assertIn("پورسانت", texts["Eligible Agent"])
                self.assertIn("وصولی شما", texts["Not Yet"])
                self.assertIn("هدف بعدی", texts["Near Reward"])
                self.assertIn("پاداش اضافه رتبه‌ای محاسبه نمی‌شود", texts["Missing Former First"])

    def test_exit_is_detected_even_when_current_rank_is_missing(self):
        for renderer in RENDERERS:
            with self.subTest(renderer=renderer.__name__):
                self.assertEqual(renderer._classify(None, 2), "EXIT")


if __name__ == "__main__":
    unittest.main()
