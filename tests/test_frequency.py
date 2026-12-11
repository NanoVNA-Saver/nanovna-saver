import unittest

from NanoVNASaver.Charts.Frequency import logarithmic_frequency_ticks


class TestLogarithmicFrequencyTicks(unittest.TestCase):
    def test_ticks_follow_decades_and_minor_divisions(self):
        self.assertEqual(
            logarithmic_frequency_ticks(1_000_000, 10_000_000),
            [
                (2_000_000, False),
                (3_000_000, False),
                (4_000_000, False),
                (5_000_000, False),
                (6_000_000, False),
                (7_000_000, False),
                (8_000_000, False),
                (9_000_000, False),
            ],
        )

    def test_partial_decades_include_only_in_range_ticks(self):
        self.assertEqual(
            logarithmic_frequency_ticks(500_000, 2_000_000),
            [
                (600_000, False),
                (700_000, False),
                (800_000, False),
                (900_000, False),
                (1_000_000, True),
            ],
        )

    def test_invalid_frequency_range_has_no_ticks(self):
        self.assertEqual(logarithmic_frequency_ticks(0, 10), [])
        self.assertEqual(logarithmic_frequency_ticks(10, 10), [])
