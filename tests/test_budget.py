import unittest

from homefinder.budget import bracket_tax, make_budget, monthly_take_home, salary_needed, settings, yearly_taxes
from homefinder.models import Person


class TaxTests(unittest.TestCase):
    def test_each_slice_is_taxed_at_its_own_rate(self):
        self.assertEqual(bracket_tax(150, [[100, 0.10], [200, 0.20]]), 20)

    def test_no_income_means_no_tax(self):
        self.assertEqual(bracket_tax(0, [[100, 0.10]]), 0)
        self.assertEqual(monthly_take_home(0), 0)

    def test_federal_tax_matches_the_irs_schedule(self):
        # IRS: over $50,400, tax is $5,800 plus 22% of the rest.
        self.assertAlmostEqual(bracket_tax(60_400, settings()["tax"]["federal"]), 5_800 + 2_200)

    def test_california_tax_matches_the_state_schedule(self):
        # FTB Schedule X: over $75,197, tax is $3,310.88 plus 9.3% of the rest.
        self.assertAlmostEqual(bracket_tax(79_100, settings()["tax"]["state"]), 3_310.88 + 3_903 * 0.093, places=1)

    def test_a_whole_year_worked_out_by_hand(self):
        # $75,000 with $150 a month for health: 7,274 federal, 2,521.12 state, 5,599.80 payroll, 975 disability
        self.assertAlmostEqual(yearly_taxes(75_000, 150), 16_369.92, places=1)
        self.assertAlmostEqual(monthly_take_home(75_000, 150), 4_735.84, places=1)

    def test_social_security_stops_at_its_limit(self):
        t = settings()["tax"]
        extra = yearly_taxes(195_000) - yearly_taxes(185_000)
        without_cap = extra + 10_000 * t["social_security"]
        self.assertLess(extra, without_cap)
        self.assertAlmostEqual(extra, 10_000 * (0.24 + 0.093 + t["medicare"] + t["state_disability"]), delta=30)


class BudgetTests(unittest.TestCase):
    def test_target_is_40_percent_of_take_home(self):
        b = make_budget(Person(salary=75_000))
        self.assertEqual(b.target_rent, int(4_735.84 * 0.40))

    def test_highest_rent_is_a_third_of_gross_pay(self):
        self.assertEqual(make_budget(Person(salary=75_000)).max_rent, 2_083)

    def test_big_bills_lower_the_highest_rent(self):
        b = make_budget(Person(salary=75_000, other=900))
        self.assertLess(b.max_rent, 2_083)
        self.assertLessEqual(b.target_rent, b.max_rent)

    def test_rent_is_never_negative(self):
        b = make_budget(Person(salary=12_000, food=2_000))
        self.assertEqual((b.target_rent, b.max_rent), (0, 0))

    def test_the_parts_add_up_to_take_home(self):
        b = make_budget(Person(salary=90_000))
        self.assertEqual(b.target_rent + b.bills + 170 + b.savings + b.spending, b.take_home)

    def test_salary_needed_passes_both_rules_and_500_less_does_not(self):
        person = Person(salary=0)
        needed = salary_needed(1_800, 1_970, person)

        def passes(salary):
            keep = monthly_take_home(salary, person.health) * 0.7
            return salary / 12 >= 1_800 * 3 and keep >= 1_970 + person.bills

        self.assertTrue(passes(needed))
        self.assertFalse(passes(needed - 500))
