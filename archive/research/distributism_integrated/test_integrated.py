import unittest
import numpy as np
from integrated import Economy, Params

class ModelTests(unittest.TestCase):
    def run_small(self,**kwargs):
        return Economy(Params(n=500,years=10,**kwargs)).run()
    def test_seed(self):
        self.assertEqual(self.run_small(reform=True),self.run_small(reform=True))
    def test_controls(self):
        r=self.run_small()
        self.assertTrue(all(x['real_grants']==x['real_program_tax']==x['real_worker_contribution']==0 for x in r))
    def test_budget(self):
        for x in self.run_small(reform=True):
            self.assertAlmostEqual(x['real_program_tax'],sum(x[k] for k in ('real_grants','real_reserve_support','real_fund_contribution','real_admin')),places=6)
    def test_tax_erosion(self):
        r=self.run_small(reform=True,tax_erosion=1)
        self.assertTrue(all(x['real_grants']==x['real_program_tax']==x['real_fund_contribution']==0 for x in r))
    def test_shock_coupling(self):
        a=self.run_small();b=self.run_small(bank_shock=True)
        self.assertLess(b[2]['bank_credit'],a[2]['bank_credit'])
        self.assertNotEqual(b[3]['unemployment_proxy'],a[3]['unemployment_proxy'])
        self.assertNotEqual(b[3]['real_public_debt'],a[3]['real_public_debt'])
    def test_labor_response(self):
        a=self.run_small(reform=True,job_effect=.08);b=self.run_small(reform=True,job_effect=-.08)
        self.assertNotEqual([x['hired'] for x in a],[x['hired'] for x in b])
    def test_grant_limit(self):
        e=Economy(Params(n=500,years=30,reform=True,levy=.10));e.run()
        self.assertTrue(np.all(e.h['used']<=e.p.grant+1e-7))
    def test_demography(self):
        e=Economy(Params(n=500,years=20));prev=len(e.h['age'])+e.h['kids'].sum()
        for x in e.run():
            now=x['adults']+x['children']
            self.assertEqual(now,prev+x['births']-x['deaths']-x['emigrants']-x['emigrant_children']+x['immigrants']);prev=now
    def test_stress(self):
        r=self.run_small(reform=True,recession=True,bank_shock=True,rate_shock=.10)
        self.assertTrue(all(abs(x['bank_balance_error'])<.01 and abs(x['share_balance_error'])<.001 for x in r))
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):Params(capital_fraction=.8,reserve_fraction=.5)
        with self.assertRaises(ValueError):Params(tax_erosion=1.5)
        with self.assertRaises(ValueError):Params(n=0)

if __name__=='__main__':unittest.main(verbosity=2)
