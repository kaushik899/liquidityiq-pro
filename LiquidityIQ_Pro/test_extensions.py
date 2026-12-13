import unittest
from copy import deepcopy
import engine
from engine import SCENARIOS
from extensions import liquidity_price_curve, cash_segments, tokenization_study, scenario_set


class Extensions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.curve = liquidity_price_curve(); cls.seg = cash_segments(); cls.tok = tokenization_study()

    def test_liquidity_costs_income(self):
        for c in self.curve:
            incomes = [p['income'] for p in c['points']]
            self.assertTrue(all(a >= b - 1e-9 for a, b in zip(incomes, incomes[1:])))
            self.assertGreater(c['capacity_extra_day1'], 0)

    def test_capacity_edge_is_real(self):
        c = self.curve[0]
        self.assertEqual(c['currency'], 'GBP')
        self.assertAlmostEqual(c['points'][0]['income'], 3.745981981981982, places=9)

    def test_segments_sum_to_cash(self):
        for s, cash in zip(self.seg, (100, 60, 45)):
            self.assertAlmostEqual(sum(x['amount'] for x in s['segments']), cash, places=6)

    def test_tokenised_never_worse_and_still_funded(self):
        for r in self.tok['rows']:
            self.assertGreaterEqual(r['income_tokenised'], r['income_today'] - 1e-9)
            self.assertGreaterEqual(r['income_tokenised'], r['income_with_rail_risk'] - 1e-9)
            self.assertEqual(r['stress_failures'], [0, 0])
        self.assertGreater(self.tok['gain_gbp'], self.tok['gain_with_rail_risk_gbp'])

    def test_scenarios_restored(self):
        before = deepcopy(SCENARIOS)
        with scenario_set({'base': before['base']}):
            self.assertEqual(list(SCENARIOS), ['base'])
        self.assertEqual(SCENARIOS, before)
        try:
            with scenario_set({}): raise RuntimeError('boom')
        except RuntimeError: pass
        self.assertEqual(SCENARIOS, before)


if __name__ == '__main__':
    unittest.main()
