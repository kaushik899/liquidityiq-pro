import unittest,tempfile,sqlite3,copy,random
from pathlib import Path
from engine import *
from workflow import *
class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.r=run(default_case())
    def test_default_totals(self):self.assertAlmostEqual(self.r['summary']['cash_gbp'],186.7)
    def test_all_constraints(self):self.assertEqual(self.r['summary']['checks'],150);self.assertTrue(all(q['pass_'] for c in self.r['currencies'] for q in c['checks']))
    def test_stress(self):self.assertEqual(self.r['summary']['stress_failures'],0);self.assertEqual(self.r['summary']['baseline_stress_failures'],9)
    def test_tradeoff(self):self.assertGreater(self.r['summary']['resilience_cost_gbp'],0)
    def test_independent_income(self):
        for c in self.r['currencies']:
            self.assertAlmostEqual(sum(p['amount']*(p['gross_yield']-p['fee_bp']/100)/100 for p in c['allocation']),c['income'],9)
    def test_budget(self):
        for c in self.r['currencies']:self.assertAlmostEqual(sum(p['amount'] for p in c['allocation']),c['cash'],8)
    def test_stress_manual(self):
        c=self.r['currencies'][0];cash=next(p['amount'] for p in c['allocation'] if p['id']=='cash');q=next(q for q in c['coverage'] if q['scenario']=='redemption' and q['day']==1);self.assertAlmostEqual(q['available'],cash);self.assertAlmostEqual(q['required'],20)
    def test_rate_shock(self):
        for c in self.r['currencies']:self.assertAlmostEqual(c['rate_shocks'][-1]['pnl'],-c['cash']*c['duration']*.01)
    def test_fx_only_translation(self):
        s=default_case();s['currency_cases'][1]['fx_to_gbp']=1.2;r=run(s);self.assertEqual(r['currencies'][1]['allocation'],self.r['currencies'][1]['allocation']);self.assertAlmostEqual(r['summary']['cash_gbp']-self.r['summary']['cash_gbp'],60*(1.2-.86))
    def test_cash_scale(self):
        s=default_case();c=s['currency_cases'][0];c['cash']*=2;c['reserve']*=2;c['due']=[2*v for v in c['due']];r=run(s);self.assertAlmostEqual(r['currencies'][0]['income'],2*self.r['currencies'][0]['income'])
    def test_missing_currency(self):
        s=default_case();s['currency_cases']=s['currency_cases'][:1];self.assertEqual(len(run(s)['currencies']),1)
    def test_reject_overcommitment(self):
        s=default_case();s['currency_cases'][0]['due'][0]=100
        with self.assertRaises(ValueError):run(s)
    def test_impossible_policy(self):
        s=default_case();s['policy']['issuer_cap']=1
        with self.assertRaisesRegex(ValueError,'no feasible'):run(s)
    def test_nan(self):
        s=default_case();s['currency_cases'][0]['cash']=float('nan')
        with self.assertRaises(ValueError):run(s)
    def test_negative_fee(self):
        s=default_case();s['currency_cases'][0]['products'][0]['fee_bp']=-1
        with self.assertRaises(ValueError):run(s)
    def test_wrong_date(self):
        s=default_case();s['as_of']='2026-99-99'
        with self.assertRaises(ValueError):run(s)
    def test_duplicates(self):
        s=default_case();s['currency_cases'][1]['currency']='GBP'
        with self.assertRaises(ValueError):run(s)
    def test_reject_non_synthetic(self):
        s=default_case();s['data_status']='LIVE'
        with self.assertRaises(ValueError):run(s)
    def test_catalog_tampering(self):
        s=default_case();s['currency_cases'][0]['products'][0]['days']=-100;r=run(s);self.assertEqual(r['currencies'][0]['allocation'][0]['days'],0)
    def test_base_mode_fails_stresses(self):
        s=default_case();s['robust']=False;r=run(s);self.assertEqual(r['summary']['stress_failures'],9)
    def test_random_scaled_scenarios(self):
        rng=random.Random(42)
        for _ in range(20):
            s=default_case()
            for c in s['currency_cases']:
                scale=rng.uniform(.25,5);c['cash']*=scale;c['reserve']*=scale;c['due']=[v*scale for v in c['due']]
                for p in c['products']:p['gross_yield']+=rng.uniform(-.25,.25)
            r=run(s);self.assertEqual(r['summary']['stress_failures'],0);self.assertTrue(all(q['pass_'] for c in r['currencies'] for q in c['checks']))
    def test_verify_bad_weights(self):
        s=validate(default_case());c=s['currency_cases'][0];checks,_=check(c,s['policy'],[100]+[0]*7,True);self.assertTrue(any(not q['pass_'] for q in checks))
class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r=run(default_case())
    def test_board_claims(self):
        f=evidence(self.r);b=board(self.r);self.assertTrue(all(c['text']==f[c['id']]['text'] for s in b['sections'] for c in s['claims']))
    def test_rfp_supported(self):self.assertTrue(answer(self.r,'How resilient is the portfolio under liquidity stress?')['claims'])
    def test_rfp_unsupported(self):self.assertEqual(answer(self.r,'What are your regulatory certifications?')['claims'],[])
    def test_rfp_unknown(self):self.assertEqual(answer(self.r,'Who is the CEO of the company?')['claims'],[])
    def test_rfp_guarantee(self):self.assertEqual(answer(self.r,'Can you guarantee yield?')['claims'],[])
    def test_ai_whitelist(self):self.assertEqual(validate_selection({'ids':['F01']},['F01']),['F01'])
    def test_ai_invalid(self):
        for output in [{'ids':['F99']},{'ids':['F01','F01']},{'ids':['F01'],'text':'fake return'}, {'ids':'F01'},{'ids':[{}]}]:
            with self.assertRaises(ValueError):validate_selection(output,['F01'])
    def test_audit_review(self):
        with tempfile.TemporaryDirectory() as d:
            a=Audit(Path(d)/'db');rid=a.create(self.r);self.assertEqual(a.get(rid),self.r);a.review(rid,'APPROVED','Synthetic inputs checked');self.assertTrue(a.history()['valid'])
            with self.assertRaisesRegex(ValueError,'already reviewed'):a.review(rid,'REJECTED','Changed mind')
    def test_block_stress_approval(self):
        with tempfile.TemporaryDirectory() as d:
            a=Audit(Path(d)/'db');s=default_case();s['robust']=False;rid=a.create(run(s))
            with self.assertRaisesRegex(ValueError,'stress shortfalls'):a.review(rid,'APPROVED','Insufficient review')
            a.review(rid,'REJECTED','Funding gap');self.assertTrue(a.history()['valid'])
    def test_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'db';a=Audit(p);rid=a.create(self.r)
            with sqlite3.connect(p) as db:db.execute("UPDATE events SET ts='tampered' WHERE seq=1")
            self.assertFalse(a.history()['valid'])
            with self.assertRaisesRegex(ValueError,'integrity'):a.review(rid,'APPROVED','Review comment')
if __name__=='__main__':unittest.main()
