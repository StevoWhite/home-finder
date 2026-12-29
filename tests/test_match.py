import unittest

from homefinder.match import find_homes
from homefinder.models import Fit, Person
from tests.helpers import home

ME = Person(salary=75_000)


def judge(listing, person=ME, others=()):
    _, matches = find_homes([listing, *others], person)
    return next(m for m in matches if m.listing.id == listing.id)


class MatchTests(unittest.TestCase):
    def test_a_home_under_target_is_a_great_fit(self):
        self.assertIs(judge(home(rent=1_800)).fit, Fit.GREAT)

    def test_between_target_and_limit_is_a_good_fit(self):
        self.assertIs(judge(home(rent=2_000)).fit, Fit.GOOD)

    def test_over_the_income_rule_is_over_budget(self):
        self.assertIs(judge(home(rent=2_100)).fit, Fit.OVER)

    def test_too_little_left_is_over_budget_even_when_the_rent_is_low(self):
        self.assertIs(judge(home(rent=1_800), Person(salary=75_000, other=1_200)).fit, Fit.OVER)

    def test_monthly_cost_counts_utilities_and_parking(self):
        paid = home(parking="Garage", parking_cost=90)
        self.assertEqual(judge(paid).monthly, 1_800 + 170 + 90)
        self.assertEqual(judge(paid, Person(salary=75_000, has_car=False)).monthly, 1_970)
        self.assertEqual(judge(home(utilities_included=True)).monthly, 1_800)

    def test_a_cheaper_home_never_scores_lower(self):
        scores = [judge(home(rent=r)).score for r in range(1_000, 2_084, 50)]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_a_missing_must_have_makes_it_a_stretch(self):
        m = judge(home(), Person(salary=75_000, wants=frozenset({"laundry"})))
        self.assertIs(m.fit, Fit.STRETCH)
        self.assertIn(("bad", "Missing laundry in the unit"), m.reasons)

    def test_unconfirmed_homes_are_never_a_great_fit(self):
        self.assertIs(judge(home(check="Partly confirmed")).fit, Fit.GOOD)

    def test_move_in_cash_and_months_to_save(self):
        m = judge(home(special=300))
        self.assertEqual(m.move_in, 1_800 + 1_000 + 40 - 300)
        self.assertEqual(m.months_to_save, 3)                     # $947 a month
        self.assertEqual(judge(home(), Person(salary=75_000, saved=5_000)).months_to_save, 0)
        self.assertIsNone(judge(home(), Person(salary=75_000, savings_share=0)).months_to_save)

    def test_bedrooms_filter_the_list(self):
        _, matches = find_homes([home(id="a", beds=1), home(id="b", beds=2)], ME)
        self.assertEqual([m.listing.id for m in matches], ["a"])

    def test_best_homes_come_first(self):
        homes = [home(id="over", rent=2_600), home(id="good", rent=2_050), home(id="great", rent=1_600)]
        _, matches = find_homes(homes, ME)
        self.assertEqual([m.listing.id for m in matches], ["great", "good", "over"])


class TrustTests(unittest.TestCase):
    others = [home(id=str(n), photo=f"{n}.jpg", rent=1_900 + n * 50) for n in range(4)]

    def test_two_warning_signs_make_a_possible_scam(self):
        m = judge(home(id="x", rent=900, pay_first=True), others=self.others)
        self.assertIs(m.fit, Fit.SCAM)
        self.assertEqual(m.score, 0)

    def test_one_warning_sign_is_not_enough(self):
        self.assertIsNot(judge(home(id="x", rent=900), others=self.others).fit, Fit.SCAM)

    def test_a_copied_photo_is_a_warning_sign(self):
        m = judge(home(id="x", photo="1.jpg", owner_away=True, check="Not confirmed"), others=self.others)
        self.assertIs(m.fit, Fit.SCAM)
        self.assertIn(("bad", "The photo belongs to another listing"), m.reasons)

    def test_the_copied_home_is_not_blamed(self):
        copy = home(id="x", photo="1.jpg", pay_first=True, check="Not confirmed")
        self.assertIsNot(judge(self.others[1], others=[copy]).fit, Fit.SCAM)

    def test_scams_stay_visible_and_come_last(self):
        fake = home(id="x", beds=3, rent=700, pay_first=True, has_address=False)
        _, matches = find_homes([fake, *self.others], ME)
        self.assertEqual(matches[-1].listing.id, "x")
