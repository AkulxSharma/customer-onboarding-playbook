import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import health  # noqa: E402

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "accounts.csv")


def make_client(**overrides):
    base = dict(
        client_id="T-001", segment="small business",
        annual_relationship_revenue_usd=50000.0,
        products_agreed=4, products_active=3,
        digital_logins_30d=10, payment_volume_trend_pct=-10.0,
        service_cases_30d=1, escalated_complaints_90d=0, nps=6,
        onboarding_steps_done=4, days_since_onboarding_start=30,
        days_to_annual_review=200, primary_contact_active=True,
        kyc_refresh_current=True, open_fee_disputes=0,
    )
    base.update(overrides)
    return health.Client(**base)


def total(**overrides):
    return health.score_client(make_client(**overrides)).total


class ScoreBounds(unittest.TestCase):
    def test_best_possible_client_is_100(self):
        c = make_client(products_active=4, digital_logins_30d=40,
                        payment_volume_trend_pct=50, service_cases_30d=0,
                        nps=10, onboarding_steps_done=8,
                        days_since_onboarding_start=120)
        self.assertEqual(health.score_client(c).total, 100.0)

    def test_worst_possible_client_is_0(self):
        c = make_client(products_active=0, digital_logins_30d=0,
                        payment_volume_trend_pct=-90, service_cases_30d=20,
                        escalated_complaints_90d=5, nps=0,
                        onboarding_steps_done=0, days_since_onboarding_start=120,
                        primary_contact_active=False, kyc_refresh_current=False,
                        open_fee_disputes=3)
        self.assertEqual(health.score_client(c).total, 0.0)

    def test_extreme_inputs_stay_in_bounds(self):
        c = make_client(products_active=99, digital_logins_30d=9999,
                        payment_volume_trend_pct=900, nps=99,
                        onboarding_steps_done=99)
        self.assertLessEqual(health.score_client(c).total, 100.0)
        c = make_client(service_cases_30d=500, payment_volume_trend_pct=-900,
                        nps=-5)
        self.assertGreaterEqual(health.score_client(c).total, 0.0)

    def test_weights_sum_to_100(self):
        self.assertEqual(sum(health.WEIGHTS.values()), 100)


class Monotonic(unittest.TestCase):
    def test_more_active_products_never_lowers_score(self):
        scores = [total(products_active=n) for n in range(0, 5)]
        self.assertEqual(scores, sorted(scores))
        self.assertLess(scores[0], scores[-1])

    def test_more_logins_never_lowers_score(self):
        scores = [total(digital_logins_30d=n) for n in (0, 5, 10, 20, 30)]
        self.assertEqual(scores, sorted(scores))
        self.assertLess(scores[0], scores[-1])

    def test_better_payment_trend_never_lowers_score(self):
        scores = [total(payment_volume_trend_pct=t) for t in (-60, -30, 0, 10, 30)]
        self.assertEqual(scores, sorted(scores))
        self.assertLess(scores[0], scores[-1])

    def test_more_onboarding_steps_never_lowers_score(self):
        scores = [total(onboarding_steps_done=n, days_since_onboarding_start=120)
                  for n in range(0, 9)]
        self.assertEqual(scores, sorted(scores))
        self.assertLess(scores[0], scores[-1])

    def test_more_service_cases_never_raises_score(self):
        scores = [total(service_cases_30d=n) for n in range(0, 8)]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertGreater(scores[0], scores[-1])

    def test_more_complaints_never_raises_score(self):
        scores = [total(escalated_complaints_90d=n) for n in range(0, 5)]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertGreater(scores[0], scores[-1])

    def test_higher_nps_never_lowers_score(self):
        scores = [total(nps=n) for n in range(0, 11)]
        self.assertEqual(scores, sorted(scores))
        self.assertLess(scores[0], scores[-1])

    def test_each_relationship_problem_lowers_score(self):
        base = total()
        self.assertLess(total(primary_contact_active=False), base)
        self.assertLess(total(kyc_refresh_current=False), base)
        self.assertLess(total(open_fee_disputes=1), base)


class Bands(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(health.band_for(100), "green")
        self.assertEqual(health.band_for(70), "green")
        self.assertEqual(health.band_for(69.9), "yellow")
        self.assertEqual(health.band_for(40), "yellow")
        self.assertEqual(health.band_for(39.9), "red")
        self.assertEqual(health.band_for(0), "red")

    def test_band_matches_total(self):
        for n in range(0, 5):
            s = health.score_client(make_client(products_active=n))
            self.assertEqual(s.band, health.band_for(s.total))

    def test_yellow_near_review_is_flagged(self):
        # find a yellow client, then check the flag follows the review date
        c = make_client(products_active=1, digital_logins_30d=4,
                        payment_volume_trend_pct=-30, nps=4,
                        days_to_annual_review=60)
        s = health.score_client(c)
        self.assertEqual(s.band, "yellow")
        self.assertTrue(any("churn-risk workflow" in f for f in s.flags))
        c.days_to_annual_review = 200
        s = health.score_client(c)
        self.assertFalse(any("churn-risk workflow" in f for f in s.flags))


class MissingValues(unittest.TestCase):
    def test_missing_nps_is_neutral_and_flagged(self):
        missing = health.score_client(make_client(nps=None))
        neutral = health.score_client(make_client(nps=health.NEUTRAL_NPS))
        self.assertEqual(missing.total, neutral.total)
        self.assertTrue(any("NPS missing" in f for f in missing.flags))
        self.assertFalse(any("NPS missing" in f for f in neutral.flags))

    def test_blank_nps_in_csv_loads_as_none(self):
        text = ",".join(health.REQUIRED_COLUMNS) + "\n" + \
            "X-1,retail,1000,3,2,5,0,0,0,,3,20,100,yes,yes,0\n"
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write(text)
        try:
            clients = health.load_clients(f.name)
        finally:
            os.unlink(f.name)
        self.assertEqual(len(clients), 1)
        self.assertIsNone(clients[0].nps)

    def test_missing_column_is_an_error(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write("client_id,segment\nX-1,retail\n")
        try:
            with self.assertRaises(ValueError):
                health.load_clients(f.name)
        finally:
            os.unlink(f.name)

    def test_comment_lines_are_skipped(self):
        text = "# synthetic data\n" + ",".join(health.REQUIRED_COLUMNS) + "\n" + \
            "X-1,retail,1000,3,2,5,0,0,0,7,3,20,100,yes,yes,0\n"
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write(text)
        try:
            clients = health.load_clients(f.name)
        finally:
            os.unlink(f.name)
        self.assertEqual(len(clients), 1)

    def test_zero_products_agreed_does_not_crash(self):
        s = health.score_client(make_client(products_agreed=0, products_active=0))
        self.assertTrue(any("no products" in f for f in s.flags))


class Onboarding(unittest.TestCase):
    def test_expected_steps_follow_due_days(self):
        self.assertEqual(health.expected_onboarding_steps(0), 0)
        self.assertEqual(health.expected_onboarding_steps(5), 1)
        self.assertEqual(health.expected_onboarding_steps(30), 6)
        self.assertEqual(health.expected_onboarding_steps(200), 8)

    def test_brand_new_client_is_not_penalised(self):
        fractions, _ = health.component_fractions(
            make_client(onboarding_steps_done=0, days_since_onboarding_start=2))
        self.assertEqual(fractions["onboarding"], 1.0)


class Ranking(unittest.TestCase):
    def test_rank_is_most_at_risk_first(self):
        good = make_client(client_id="G", products_active=4, digital_logins_30d=25,
                           payment_volume_trend_pct=10, nps=9)
        bad = make_client(client_id="B", products_active=0, digital_logins_30d=0,
                          payment_volume_trend_pct=-60, nps=1,
                          primary_contact_active=False)
        ranked = health.rank([good, bad])
        self.assertEqual([s.client_id for s in ranked], ["B", "G"])


@unittest.skipUnless(os.path.exists(DATA_PATH), "sample data not written yet")
class TwentyClientCheck(unittest.TestCase):
    """Sanity check of the scoring logic against the author's invented labels.

    Criteria are pre-registered in docs/test-plan.md. This is not evidence that
    the score predicts real attrition.
    """

    @classmethod
    def setUpClass(cls):
        cls.clients = health.load_clients(DATA_PATH)
        cls.result = health.evaluate(cls.clients)

    def test_loader_reads_exactly_20_rows(self):
        self.assertEqual(len(self.clients), 20)

    def test_ids_are_unique(self):
        ids = [c.client_id for c in self.clients]
        self.assertEqual(len(ids), len(set(ids)))

    def test_label_mix(self):
        self.assertIn(self.result["attrited"], (6, 7))
        self.assertEqual(self.result["attrited"] + self.result["retained"], 20)

    def test_every_label_has_a_stated_reason(self):
        for c in self.clients:
            self.assertTrue(c.outcome_reason, c.client_id)

    # Pre-registered criterion 1 FAILED on the first run (5 of 7 = 71%, needed
    # 80%). Marked expectedFailure so the suite documents the real result
    # instead of hiding it or tuning data to pass. See docs/results.md.
    @unittest.expectedFailure
    def test_criterion_1_attrited_mostly_not_green(self):
        r = self.result
        self.assertGreaterEqual(r["attrited_flagged"] / r["attrited"], 0.80)

    def test_criterion_2_retained_mostly_green(self):
        r = self.result
        self.assertGreaterEqual(r["retained_green"] / r["retained"], 0.70)

    def test_criterion_3_mean_gap_at_least_15(self):
        r = self.result
        self.assertGreaterEqual(r["mean_score_retained"] - r["mean_score_attrited"], 15)


if __name__ == "__main__":
    unittest.main()
