import importlib
import unittest
from unittest.mock import patch

import jdatetime

report_5040 = importlib.import_module("Rewards.padash-zaribvosoli-5040-1-30azar.render")
report_hamkadeh = importlib.import_module("Rewards.padash-zaribvosoli-hamkadeh-1-30azar.render")
renderers = (
    report_hamkadeh,
    report_5040,
    importlib.import_module("Rewards.payam-karshenasan-zaribvosoli-hamkadeh-1-30azar.render"),
    importlib.import_module("Rewards.payam-karshenasan-zaribvosoli-5040-1-30azar.render"),
    importlib.import_module("Rewards.ersal-mojadad-excel-zaribvosoli-hamkadeh-1-30azar-3nafar.render"),
    importlib.import_module("Rewards.ersal-mojadad-excel-zaribvosoli-5040-1-30azar-3nafar.render"),
)


class LocalizedReportNameTests(unittest.TestCase):
    def test_company_team_codes_remain_latin(self):
        examples = (
            (report_hamkadeh, "زهرا صادقی علیکلایه RW"),
            (report_5040, "علی رضایی RW2"),
        )

        for renderer, source in examples:
            with self.subTest(source=source):
                self.assertEqual(renderer._display_name(source), source)

    def test_channel_reports_require_at_least_three_qualified_sellers(self):
        for renderer in (report_hamkadeh, report_5040):
            with self.subTest(renderer=renderer.__name__):
                report = {
                    "n_qualified": 2,
                    "slot_jdt": jdatetime.datetime(1405, 9, 1, 16, 0),
                }
                with patch.object(renderer, "build_report_files") as build_files:
                    self.assertEqual(renderer.render(report, "test-reward", "16:00"), [])
                    build_files.assert_not_called()

                report["n_qualified"] = 3
                report["is_final"] = True
                with patch.object(renderer, "_previous_ranks", return_value=None), \
                        patch.object(renderer, "build_report_files", return_value=("report.pdf", "report.xlsx")):
                    messages = renderer.render(report, "test-reward", "16:00")
                self.assertEqual(len(messages), 8)

    def test_no_outbound_reward_message_is_created_below_three_qualified_sellers(self):
        for renderer in renderers:
            with self.subTest(renderer=renderer.__name__):
                self.assertEqual(renderer.render({"n_qualified": 2}, "test-reward", "16:00"), [])


if __name__ == "__main__":
    unittest.main()
