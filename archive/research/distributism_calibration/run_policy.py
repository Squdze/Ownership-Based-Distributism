import numpy as np
from policy_model import Economy,Params
from empirical import write
CASES={'control':{},'workers_only':dict(worker_program=True),'grant_only':dict(public_program=True,capital_fraction=1.,reserve_fraction=0.),'reserve_only':dict(public_program=True,capital_fraction=0.,reserve_fraction=1.),'fund_only':dict(public_program=True,capital_fraction=0.,reserve_fraction=0.),'public_mix':dict(public_program=True),'combined':dict(public_program=True,worker_program=True),'higher_estate_tax_only':dict(estate_rate=.30),'higher_tax_public_mix':dict(estate_rate=.30,public_program=True)}
SEEDS=[61206,101,202,303,404,505,606,707]
KEYS=['median_net_financial_wealth','six_month_autonomy','unemployment_proxy','real_plant','real_total_public_obligations','top10_net_wealth_share']
FLOW=['real_estate_tax','real_grants','real_reserve_support','real_fund_contribution','real_worker_contribution','real_procurement_canceled','unmet']
def run():
    out=[]
    for crisis in [False,True]:
        for seed in SEEDS:
            for case,args in CASES.items():
                p=Params(n=1500,years=30,seed=seed,estate_tail=True,recession=crisis,bank_shock=crisis,rate_shock=.02*crisis,tax_erosion=.25*crisis,**args)
                e=Economy(p);rs=e.run();last=rs[-1];out.append(dict(crisis=crisis,seed=seed,case=case,**{k:last[k] for k in KEYS},**{k:sum(r[k] for r in rs) for k in FLOW},population=last['adults'],max_balance_error=max(abs(r['bank_balance_error']) for r in rs)))
    write('policy_runs.csv',out)
    summary=[]
    for crisis in [False,True]:
        control={r['seed']:r for r in out if r['case']=='control' and r['crisis']==crisis}
        for case in CASES:
            sample=[r for r in out if r['case']==case and r['crisis']==crisis]
            row=dict(crisis=crisis,case=case,n=len(sample))
            for k in KEYS+FLOW:
                delta=np.array([r[k]-control[r['seed']][k] for r in sample]); row[k+'_median_delta']=np.median(delta);row[k+'_min_delta']=delta.min();row[k+'_max_delta']=delta.max();row[k+'_positive']=int((delta>1e-8).sum());row[k+'_median_level']=np.median([r[k] for r in sample])
            summary.append(row)
    write('policy_summary.csv',summary);return summary
if __name__=='__main__':
    for r in run():print(r['crisis'],r['case'],round(r['median_net_financial_wealth_median_delta']),round(100*r['six_month_autonomy_median_delta'],3),round(r['real_grants_median_level']),round(r['real_reserve_support_median_level']),round(r['real_worker_contribution_median_level']))
