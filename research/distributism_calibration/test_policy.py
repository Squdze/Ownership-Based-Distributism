import unittest
import numpy as np
from policy_model import Economy,Params

class MarketTests(unittest.TestCase):
    def run_small(self,**kwargs):return Economy(Params(n=500,years=12,**kwargs)).run()
    def test_reproducibility(self):self.assertEqual(self.run_small(reform=True),self.run_small(reform=True))
    def test_balance(self):
        for r in self.run_small(reform=True,estate_tail=True,bank_shock=True,recession=True):
            self.assertLess(abs(r['bank_balance_error']),.01);self.assertLess(abs(r['share_balance_error']),.001)
    def test_no_annual_wealth_levy(self):
        self.assertNotIn('levy',Params.__dataclass_fields__)
        for r in self.run_small(reform=True,estate_threshold=1e15):
            self.assertEqual(r['real_estate_tax'],0);self.assertEqual(r['real_grants'],0);self.assertEqual(r['real_program_tax'],0)
    def test_estate_budget(self):
        for r in self.run_small(reform=True,estate_tail=True):
            self.assertLessEqual(r['real_program_authorized'],.5*r['real_estate_tax']+1e-7)
            self.assertLessEqual(r['real_program_tax'],r['real_program_authorized']+1e-7)
            self.assertAlmostEqual(r['real_program_tax'],sum(r[k] for k in ('real_grants','real_reserve_support','real_fund_contribution','real_admin')),places=6)
    def test_refinance_ledger(self):
        e=Economy(Params(n=500)); withdrawal=min(e.foreign,e.reserve*.8);e.reserve-=withdrawal;e.foreign-=withdrawal;e.foreign_cash+=withdrawal
        before=e.equity;draw,repay,returned,interest=e.refinance_bank(.02,True);e.check()
        self.assertGreater(draw,0);self.assertAlmostEqual(e.equity,before-interest,places=6)
    def test_recapitalization(self):
        e=Economy(Params(n=500));loss=e.equity-.05*e.loans();e.fl*=1-loss/e.firmloan;e.equity-=loss
        before=e.equity;foreign=e.foreign;v=e.recap_bank();e.check();self.assertGreater(v,0)
        self.assertAlmostEqual(e.equity,before+v,places=6);self.assertAlmostEqual(e.foreign,foreign-v,places=6)
    def test_insolvency_blocks_refinance(self):
        e=Economy(Params(n=500));loss=e.equity+.01*e.loans();e.fl*=1-loss/e.firmloan;e.equity-=loss
        self.assertEqual(e.refinance_bank(.02,True)[0],0);e.check()
    def test_arrears_counted(self):
        for r in self.run_small(bank_shock=True,refinance=False,private_recap=False):
            self.assertAlmostEqual(r['real_total_public_obligations'],r['real_public_debt']+r['real_social_arrears']+r['real_bond_interest_arrears'],places=6)
    def test_no_issuance(self):
        self.assertTrue(all(r['real_primary_issued']==0 for r in self.run_small(reform=True,allow_issue=False)))
    def test_market_issues(self):
        for r in self.run_small(reform=True,estate_tail=True,foreign_supply=0):
            self.assertLessEqual(r['real_grant_primary'],r['real_grant_invested']+1e-7)
            self.assertLessEqual(r['real_grant_invested'],r['real_grants']+1e-7)
            self.assertLessEqual(r['real_grant_primary'],r['real_primary_issued']+1e-7)
    def test_primary_when_no_sellers(self):
        e=Economy(Params(n=500,foreign_supply=0.));e.issue_left=100000.;e.primary_issued=e.buy_requested=e.domestic_matched=0.
        import numpy as np
        demand=np.zeros(500);demand[0]=min(1000,e.h['cash'][0]);before=e.firm
        paid=e.buy(demand,issue=True);e.check()
        self.assertAlmostEqual(paid,.35*demand.sum(),places=6)
        self.assertAlmostEqual(e.firm-before,paid,places=6)
    def test_domestic_order_match(self):
        e=Economy(Params(n=500,foreign_supply=0.));e.issue_left=0.;e.primary_issued=e.buy_requested=e.domestic_matched=0.
        qty=min(100.,e.h['shares'][1],e.h['cash'][0]);e.h['sell_order'][1]=qty
        desired=np.zeros(500);desired[0]=qty;cash=e.h['cash'][1];units=e.h['shares'][0]
        v=e.buy(desired);e.check();self.assertAlmostEqual(v,qty);self.assertAlmostEqual(e.h['cash'][1],cash+qty);self.assertAlmostEqual(e.h['shares'][0],units+qty)
    def test_underwriting_limit(self):
        e=Economy(Params(n=500));before=e.fl.copy();demand=np.full(e.p.firm_count,1e9)
        limit=.65*e.fk*e.price+.50*e.fs;e.allocate_credit(demand);e.check()
        self.assertTrue(np.all(e.fl-before<=np.maximum(0,limit-before)+1e-6))
    def test_market_concentration(self):
        a=self.run_small(firm_count=8);b=self.run_small(firm_count=40)
        self.assertGreater(a[0]['mean_sector_hhi'],b[0]['mean_sector_hhi'])
        self.assertTrue(all(0<=r['max_sector_hhi']<=10000+1e-7 for r in a+b))
    def test_individual_limit(self):
        e=Economy(Params(n=500,years=30,reform=True,estate_tail=True));e.run();self.assertTrue(np.all(e.h['used']<=e.p.grant+1e-7))
    def test_demography(self):
        e=Economy(Params(n=500,years=15));prev=len(e.h['age'])+e.h['kids'].sum()
        for r in e.run():
            now=r['adults']+r['children'];self.assertEqual(now,prev+r['births']-r['deaths']-r['emigrants']-r['emigrant_children']+r['immigrants']);prev=now
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):Params(firm_count=2)
        with self.assertRaises(ValueError):Params(estate_rate=1.1)

if __name__=='__main__':unittest.main(verbosity=2)
