"""Paired seed sensitivity; not confidence intervals for real-world effects."""
from integrated import Economy,Params
from pathlib import Path
import csv
rows=[]
for seed in range(61000,61012):
    for crisis in (False,True):
        common=dict(n=2000,years=30,seed=seed,recession=crisis,bank_shock=crisis,rate_shock=.02 if crisis else 0)
        a=Economy(Params(**common)).run(); b=Economy(Params(**common,reform=True,tax_erosion=.25 if crisis else 0)).run()
        rows.append(dict(seed=seed,crisis=crisis,wealth_difference=b[-1]['median_net_financial_wealth']-a[-1]['median_net_financial_wealth'],autonomy_pp=100*(b[-1]['six_month_autonomy']-a[-1]['six_month_autonomy']),unemployment_pp=100*(b[-1]['unemployment_proxy']-a[-1]['unemployment_proxy']),debt_difference=b[-1]['real_public_debt']-a[-1]['real_public_debt'],unmet_difference=sum(x['unmet'] for x in b)-sum(x['unmet'] for x in a)))
with (Path(__file__).parent/'seed_sensitivity.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
