"""Illustrative incremental financial-flow model, not a calibrated national SFC.
Units: EUR million, constant purchasing power for the scenario, except historical
nominal receipts. Negative deposits are differences from a no-reform baseline,
not negative actual account balances. No forecast of GDP, employment or prices.
Run: python distributism_model.py
"""
from math import sqrt, ceil
from statistics import NormalDist
from csv import DictWriter
from pathlib import Path

TAX = [2996,2928,3119,3196,2936,2967,3663,3578,3602,3793]
# Eurostat demo_pjangroup, 2025, via PiSpace. Equal ages within each band assumed.
N18=704140/5
N18_30=2*704140/5+699438+740188+787629/5

def linear_fit(y):
    n=len(y); xm=(n-1)/2; ym=sum(y)/n
    b=sum((i-xm)*(v-ym) for i,v in enumerate(y))/sum((i-xm)**2 for i in range(n))
    return ym-b*xm,b

a,b=linear_fit(TAX[:6]); actual=TAX[6:]
for name,pred in [('last',[TAX[5]]*4),('linear',[a+b*i for i in range(6,10)])]:
    print(name, 'pred', [round(p,1) for p in pred], 'MAE', round(sum(abs(p-v) for p,v in zip(pred,actual))/4,2))
print('Age estimates', N18, N18_30)
for rate in [.05,.1,.2]:
    budget=TAX[-1]*rate; cap=budget*.97*.5
    print('budget',budget,'capital budget',cap,'5000 grants',int(cap*1e6/5000),'share age18',cap*1e6/5000/N18)

# Power: 6 treatment versus one control, Bonferroni, two-sided, 80% power.
p0=.30;p1=.35;pb=(p0+p1)/2
z=NormalDist().inv_cdf(1-.05/6/2); zp=NormalDist().inv_cdf(.8)
n=ceil((z*sqrt(2*pb*(1-pb))+zp*sqrt(p0*(1-p0)+p1*(1-p1)))**2/(p1-p0)**2)
print('trial complete per arm',n,'recruited per arm',ceil(n/.8),'total',7*ceil(n/.8))

# A high-wealth HH, B target HH, F firms, G government, U public fund, X foreign.
# Bank is counterparty to deposits and new loans, not a household-like account.
def simulate(name, years=30, budget=379.3, extra_tax_share=1., tax_base_loss=0.,
             cash_spent=.3, foreign_seller=.2, new_issue=.25, import_share=.25,
             loan_per_new_equity=.2, rate=.03, reserve_spent=.2, cap_share=.5,
             reserve_share=.3, admin=.03, annual_cohort=N18, eligible=.5, repay_rate=.1, default_rate=.01):
    d={k:0. for k in 'ABFGUX'}; equity={k:0. for k in 'ABUX'}
    loans=0.; bank_nw=0.; productive=0.; total_grants=0.; rows=[]
    def pay(s,t,v): d[s]-=v;d[t]+=v
    def buy(buyer,v,new=0.):
        sec=v*(1-new); pay(buyer,'A',sec*(1-foreign_seller));pay(buyer,'X',sec*foreign_seller)
        equity['A']-=sec*(1-foreign_seller);equity['X']-=sec*foreign_seller
        pay(buyer,'F',v*new);equity[buyer]+=v
        return v*new
    for y in range(1,years+1):
        B=budget*(1-tax_base_loss)
        # Funding from additional taxes or explicitly displaced domestic procurement.
        pay('A','G',B*extra_tax_share);pay('F','G',B*(1-extra_tax_share))
        # Procurement reduction is represented as an incremental reversal of G->F.
        pay('G','F',B*admin)
        net=B*(1-admin);cap=min(net*cap_share,annual_cohort*eligible*5000/1e6)
        res=net*reserve_share;fund=net*(1-cap_share-reserve_share)
        # Unused capital appropriation is returned to funding sources, not overspent.
        unused=net*cap_share-cap
        pay('G','A',unused*extra_tax_share);pay('G','F',unused*(1-extra_tax_share))
        pay('G','B',cap+res);pay('G','U',fund)
        # Immediate expenditure is an assumed behavior, not an observed parameter.
        spend=cap*cash_spent+res*reserve_spent
        pay('B','F',spend*(1-import_share));pay('B','X',spend*import_share)
        new=buy('B',cap*(1-cash_spent),new_issue)+buy('U',fund,new_issue)
        # Loan creation: bank assets and deposit liabilities increase together.
        credit=new*loan_per_new_equity; loans+=credit;d['F']+=credit
        interest=loans*rate;d['F']-=interest;bank_nw+=interest
        repayment=loans*repay_rate; loans-=repayment; d['F']-=repayment
        default=loans*default_rate; loans-=default; bank_nw-=default
        # All new equity + incremental credit assumed invested in domestic fixed assets.
        # Internal firm-sector expenditure is consolidated; depreciation is 5%.
        productive=productive*.95+new+credit
        total_grants+=cap
        assert abs(sum(d.values())-(loans-bank_nw))<1e-7
        assert abs(d['G'])<1e-7
        assert abs(sum(equity.values())-sum(r['new_equity'] for r in rows)-new)<1e-7
        # Equity issuance is an equal liability for the issuing sector.
        rows.append(dict(scenario=name,year=y,budget=B,grants=cap,reserves=res,fund_contribution=fund,
            new_equity=new,household_B_equity=equity['B'],household_B_deposits=d['B'],
            fund_equity=equity['U'],new_productive_capital=productive,bank_loans=loans,bank_net_worth=bank_nw,
            bank_deposit_liabilities=sum(d.values()),foreign_deposits=d['X'],government_cash=d['G'],
            total_grants=total_grants,government_additional_debt=0.,
            rich_deposits=d['A'],firm_deposits=d['F'],fund_deposits=d['U'],rich_equity=equity['A'],foreign_equity=equity['X'],
            firm_equity_liabilities=sum(equity.values()),loan_repayment=repayment,loan_default=default,bank_interest=interest))
    return rows

rows=[]
for name,kwargs in [('reference',{}),('stress',dict(tax_base_loss=.25,cash_spent=.7,new_issue=.05,foreign_seller=.5,rate=.06,default_rate=.05)),('reallocation',dict(extra_tax_share=0.)),('high_primary',dict(new_issue=.6,cash_spent=.1))]:
    rr=simulate(name,**kwargs);rows.extend(rr)
    for t in (10,30):
        r=rr[t-1];print(name,t, {k:round(r[k],2) for k in ('total_grants','household_B_equity','household_B_deposits','fund_equity','new_productive_capital','bank_loans')})
with Path(__file__).with_name('distributism_scenarios.csv').open('w',newline='') as f:
    w=DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
