import unittest

from solution import mean_reading


class TestMeanReading(unittest.TestCase):
    def test_case_1(self):
        self.assertAlmostEqual(mean_reading([10.0, 12.0, 14.0]), 12.0, places=6)

    def test_case_2(self):
        self.assertAlmostEqual(mean_reading([0.5, 0.5]), 0.5, places=6)

    def test_case_3(self):
        self.assertAlmostEqual(mean_reading([100.0, 102.5, 97.5, 100.0]), 100.0, places=6)

    def test_case_4(self):
        self.assertAlmostEqual(mean_reading([-5.0, 5.0]), 0.0, places=6)

    def test_case_5(self):
        self.assertAlmostEqual(mean_reading([2.0, 2.5, 3.0]), 2.5, places=6)
