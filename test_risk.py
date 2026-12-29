import pathlib
import re
import unittest

PAGE = (pathlib.Path(__file__).parent / "docs/risk-assessment.html").read_text(encoding="utf-8")


def part(name):
    return PAGE.split(f'<table id="{name}">')[1].split("</table>")[0]


class RiskAssessment(unittest.TestCase):
    def test_every_rating_is_calculated_and_labelled_correctly(self):
        found = re.findall(r'<td class="(\w+)">(\d) × (\d) = (\d+) (\w+)</td>', part("risks"))
        self.assertEqual(len(found), 12)
        for colour, likelihood, impact, rating, label in found:
            self.assertEqual(int(likelihood) * int(impact), int(rating))
            self.assertEqual(label, "Low" if int(rating) <= 3 else "Medium" if int(rating) <= 6 else "High")
            self.assertEqual(colour, label.lower())
        self.assertIn("Five of six", PAGE)
        self.assertEqual([r[4] for r in found[::2]].count("High"), 5)
        self.assertEqual([r[4] for r in found[1::2]].count("Medium"), 2)

    def test_measures_exist_and_days_add_up(self):
        used, listed = set(re.findall(r"M\d", part("risks"))), set(re.findall(r"<b>(M\d)</b>", part("measures")))
        self.assertEqual(listed - used, {"M8"})  # the exercise covers all risks
        self.assertLessEqual(used, listed)
        self.assertEqual(sum(map(int, re.findall(r"<td>(\d+)</td>", part("measures")))), 32)


if __name__ == "__main__":
    unittest.main()
