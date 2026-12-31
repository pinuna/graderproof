import unittest

from solution import convert


class TestConvert(unittest.TestCase):
    def test_case_1(self):
        self.assertAlmostEqual(convert(25.4, 'in'), 1.0, places=6)
    def test_case_2(self):
        self.assertAlmostEqual(convert(100.0, 'cm'), 10.0, places=6)
    def test_case_3(self):
        self.assertAlmostEqual(convert(304.8, 'ft'), 1.0, places=6)
    def test_case_4(self):
        self.assertAlmostEqual(convert(12.0, 'mm'), 12.0, places=6)
    def test_case_5(self):
        self.assertAlmostEqual(convert(50.8, 'in'), 2.0, places=6)
