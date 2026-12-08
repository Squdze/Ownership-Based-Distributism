import unittest,numpy as np
from policy_model import Economy,Params,agent_uniform
from empirical import population,MEANS,fiscal
from ownership import ultimate,controlled_votes,D,C
class CalibrationTests(unittest.TestCase):
    def test_population_moments(self):
        for tail in ('bounded','exponential','pareto'):
            w=population(tail);self.assertTrue(np.allclose([w[:10000].mean(),w[10000:18000].mean(),w[18000:].mean()],MEANS));self.assertTrue(np.all(np.diff(w)>=0))
    def test_agent_draw_invariance(self):
        a=agent_uniform([12,42,99],7,1,1);b=agent_uniform([99,12],7,1,1);self.assertEqual(a[0],b[1]);self.assertEqual(a[2],b[0]);self.assertNotEqual(a[0],agent_uniform([12],7,1,2)[0])
    def test_policy_switches(self):
        a=Economy(Params(n=500,years=10,worker_program=True,estate_tail=True)).run();self.assertTrue(all(r['real_program_tax']==0 for r in a));self.assertGreater(sum(r['real_worker_contribution'] for r in a),0)
        b=Economy(Params(n=500,years=10,public_program=True,estate_tail=True)).run();self.assertTrue(all(r['real_worker_contribution']==0 for r in b))
    def test_demography_common(self):
        a=Economy(Params(n=500,years=10)).run();b=Economy(Params(n=500,years=10,worker_program=True)).run()
        for x,y in zip(a,b):
            for k in ('adults','children','births','deaths','emigrants','immigrants'):self.assertEqual(x[k],y[k])
    def test_fiscal(self):
        h,r=fiscal();self.assertEqual(h[-1]['stock_flow_adjustment'],15382);self.assertTrue(all(x['additional_debt_m']==0 for x in r if x['case']=='offset_spending'))
    def test_ownership(self):
        u=ultimate(D,C);v,ctrl=controlled_votes(D,C,0);self.assertAlmostEqual(u[0,1],.36);self.assertAlmostEqual(v[1],.6);self.assertIn(1,ctrl)
    def test_ownership_cycle(self):
        d=np.array([[.6,.2],[.2,.6]]);c=np.array([[0,.2],[.2,0]])
        self.assertTrue(np.allclose(ultimate(d,c).sum(axis=0),1))
if __name__=='__main__':unittest.main()
