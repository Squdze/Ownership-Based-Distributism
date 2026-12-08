"""Illustrative modules, NOT a national SFC or evidence of reform effectiveness.
Run Python 3 + numpy: python extended_model.py. Outputs next to script.
Historical sources: Eurostat CLVMNACNSAB1GQBE, OECD LRUN74TTBEA156N,
World Bank FPCPITOTLZGBEL via FRED, accessed 2026-12-06. All other
parameters are synthetic stress assumptions, not estimated Belgian coefficients.
"""
from pathlib import Path
import csv
import numpy as np
OUT=Path(__file__).parent

def write(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

# 2010--2025: annual GDP levels from sums of quarterly chained-volume data.
q=np.array([
[87250.9,91713.1,87398,96880.3],[89419.5,93607.1,89037.5,98192.9],
[89906.3,93838.9,89233,98077.8],[89454.7,94260.1,89623.7,98851.1],
[91243.2,95830.3,91188.1,100499.2],[92828.4,97676.7,92294.2,101545],
[93948.7,98843.4,93365.2,102774.3],[95631,100274.7,94333.1,104427.4],
[97050.3,102097.5,96241.7,106688.4],[99218.6,104572.7,98994.3,109114.6],
[98766,92063.1,96317.7,105011.2],[99102.4,105255.7,100490.4,111836.8],
[103972,110427,104101.2,114972.3],[106712.7,112236.4,105297.5,116071.9],
[108096,113259.8,106174.3,116740.2],[108758,114458.1,107285.4,117937.7]])
u=np.array([8.378164,7.225951,7.643836,8.555305,8.650652,8.655498,7.941123,7.167240,6.042242,5.449536,5.751152,6.275,5.55,5.525,5.7,6.2])
pi=np.array([2.189500,3.532539,2.838651,1.112783,.349556,.561836,1.974434,2.124675,2.052575,1.438289,.736933,2.442588,9.597654,4.048679,3.144266,2.466058])
y=q.sum(axis=1);g=100*(y[1:]/y[:-1]-1);du=np.diff(u);years=np.arange(2011,2026);train=years<=2019
# Conditional Okun regression: test uses observed GDP growth, not forecast.
X=np.column_stack([np.ones(len(g)),g]); ok=np.linalg.lstsq(X[train],du[train],rcond=None)[0]
Xp=np.column_stack([np.ones(len(g)),pi[:-1]]); ar=np.linalg.lstsq(Xp[train],pi[1:][train],rcond=None)[0]
rows=[]
for j,t in enumerate(years):
    rows.append(dict(year=t,sample='train' if train[j] else 'test',gdp_growth=g[j],unemployment=u[j+1],conditional_unemployment=u[j]+X[j]@ok,unchanged_unemployment=u[j],cpi_inflation=pi[j+1],ar1_inflation=Xp[j]@ar,previous_inflation=pi[j],two_percent=2))
write('historical_test.csv',rows)
print('Okun intercept, growth coefficient',ok,'AR1 inflation',ar)
for target,models in [('unemployment',['conditional_unemployment','unchanged_unemployment']),('cpi_inflation',['ar1_inflation','previous_inflation','two_percent'])]:
    for m in models:
        err=np.array([r[m]-r[target] for r in rows if r['sample']=='test']);print(m,'MAE',np.mean(abs(err)),'RMSE',np.sqrt(np.mean(err**2)))

# Paired synthetic cohort: same people and shocks for all arms, 30 annual steps.
# Full liquidity; a grant in equity can be sold immediately. No differential
# policy effects on wages or employment assumed. No children, mortality, migration,
# debt accumulation or national scaling. Hardship is unmet expenses, not a loan.
def cohort(arm,stress=False,n=20000,seed=20261206):
    rng=np.random.default_rng(seed)
    weak=rng.random(n)<.25 # rough external motivation only; not calibrated HFCS microdata
    cash=np.where(weak,rng.uniform(0,1000,n),rng.lognormal(np.log(6500),.7,n))
    stock=np.where(weak,0,rng.lognormal(np.log(4000),1,n))
    wage=rng.lognormal(np.log(25000),.25,n); expense=wage*rng.uniform(.78,.97,n)
    initial_rank=np.argsort(np.argsort(cash+stock)); bottom=initial_rank<n//2
    job=rng.random(n)>.06
    grant=5000 if arm!='control' else 0
    if arm=='capital':stock+=grant
    elif arm=='reserve':cash+=grant
    hardship=np.zeros(n); sales=np.zeros(n); gains=np.zeros(n); divs=np.zeros(n); rows=[]
    for t in range(1,31):
        crisis=stress and t in (2,3,12)
        # annual price changes are REAL, excluding dividend; common market shock.
        price_return=-.35 if crisis else np.clip(rng.normal(.025,.16),-.8,1.)
        old=stock.copy();stock*=1+price_return;gains+=stock-old
        div=.02*stock;cash+=div;divs+=div
        # employment transition probabilities synthetic, not historical estimates.
        shock=rng.random(n);job=np.where(job,shock>(.12 if crisis else .035),shock<(.22 if crisis else .55))
        wage*=1.005;expense*=1.005
        income=np.where(job,wage,.55*wage)
        # cash budget, purchase assets with 25% of positive labor-income surplus.
        surplus=income-expense;cash+=surplus
        buy=.25*np.maximum(surplus,0);cash-=buy;stock+=buy
        # Voluntary sales 3% of holdings for a random 15% of owners;
        # sale proceeds spent on discretionary consumption. Forced sales cover deficits.
        voluntary=np.where(rng.random(n)<.15,.03*stock,0);stock-=voluntary;sales+=voluntary
        forced=np.minimum(stock,np.maximum(-cash,0));stock-=forced;cash+=forced;sales+=forced
        hardship+=np.maximum(-cash,0);cash=np.maximum(cash,0)
        # autonomy: haircut 30%, benefit equal 55% of net wage; assumed indefinite
        # for illustration; actual eligibility and duration may differ.
        denom=np.maximum(expense-.55*wage,1)/12
        months=(cash+.7*stock)/denom
        wealth=cash+stock; current_bottom=np.argsort(np.argsort(wealth))<n//2
        assert np.all(cash>=0) and np.all(stock>=-1e-8)
        rows.append(dict(arm=arm,stress=stress,year=t,mean_wealth=wealth.mean(),median_wealth=np.median(wealth),median_months=np.median(months),six_month_share=np.mean(months>=6),six_month_initial_bottom=np.mean(months[bottom]>=6),bottom_to_upper=np.mean(~current_bottom[bottom]),mean_stock=stock.mean(),mean_sales=sales.mean(),mean_dividends=divs.mean(),mean_price_gain=gains.mean(),mean_unmet_essential_spending=hardship.mean(),unemployment=np.mean(~job)))
    return rows
micro=[r for stress in (False,True) for arm in ('control','capital','reserve') for r in cohort(arm,stress)]
write('cohort_results.csv',micro)
for r in micro:
    if r['year'] in (5,30):print('cohort',r['arm'],r['stress'],r['year'],*[round(r[k],3) for k in ('median_wealth','six_month_initial_bottom','mean_stock','mean_sales','mean_unmet_essential_spending')])
assert cohort('capital')==cohort('capital') # deterministic seed

# Standalone bank stress balance: units arbitrary EUR million; no link to macro.
# Initial assets = loans + liquid assets; liabilities = deposits + equity.
# Loan loss reduces equity; withdrawals reduce cash and deposits. New loans
# create deposits, with a stated share immediately leaving the bank.
def bank(name,loss,withdraw,desired,runoff=.2,net_outflow=.15):
    loans,liquid,dep,equity=800.,200.,880.,120.
    loans-=loss;equity-=loss
    paid=min(withdraw,liquid,dep);liquid-=paid;dep-=paid
    unpaid=withdraw-paid
    # 100% risk weight, illustrative target CET1=10%, LCR proxy = HQLA / (.15 deposits).
    # after credit x, HQLA decreases runoff*x, deposits rise (1-runoff)*x.
    cap=max(0,equity/.10-loans)
    lcr=max(0,(liquid-net_outflow*dep)/(runoff+net_outflow*(1-runoff)))
    x=min(desired,cap,lcr) if unpaid==0 else 0
    loans+=x;liquid-=runoff*x;dep+=(1-runoff)*x
    assert abs(loans+liquid-dep-equity)<1e-8
    return dict(scenario=name,loss=loss,withdrawal=withdraw,unpaid_withdrawal=unpaid,desired_credit=desired,approved_credit=x,loans=loans,liquid=liquid,deposits=dep,equity=equity,cet1_proxy=equity/loans,lcr_proxy=liquid/(net_outflow*dep))
banks=[bank('normal',0,0,200),bank('capital_shock',65,0,200),bank('liquidity_shock',0,100,200),bank('combined',65,100,200)]
write('bank_stress.csv',banks);print('bank',banks)

# Macro sensitivity module (not SFC): deviations from baseline, EUR million
# constant-price approximation; debt increment is REAL, rate is real.
# B=379.3, fixed spending commitment, cash financing may fall with tax-base response.
# Exogenous rate shock, lagged lending rate, illustrative Phillips/Okun relationships.
def macro(name,loss=0.,spending_displaced=0.,tax_mpc=.1,benefit_mpc=.3,rate_shock=0.,supply=0.,adaptive=True):
    debt=gap=infl=loan_rate=0.;rows=[];B=379.3;GDP=600000.
    for t in range(1,31):
        planned_tax=B*(1-spending_displaced); cut=B*spending_displaced
        tax=planned_tax*(1-loss); available=tax+cut
        spend=min(B,available) if adaptive else B
        loan_rate=.65*loan_rate+.35*.8*rate_shock
        # additional demand: transfer recipient spending, admin, displaced spending and taxes.
        demand=spend*(.776*benefit_mpc+.03)-tax*tax_mpc-cut
        # rate shock is a differential over baseline, percentage points.
        gap=.45*gap+1.1*demand-300*loan_rate+supply
        # toy price pressure and unemployment change relative to baseline.
        infl=.5*infl+.2*100*gap/GDP
        unemp=-.35*100*gap/GDP
        indirect=.35*gap-100*unemp # illustrative net fiscal feedback
        deficit=spend-available-indirect
        debt=debt*1.02+deficit
        rows.append(dict(scenario=name,year=t,spending=spend,tax=tax,displaced_spending=cut,output_difference=gap,inflation_difference_pp=infl,unemployment_difference_pp=unemp,loan_rate_difference_pp=loan_rate,indirect_budget_feedback=indirect,additional_real_debt=debt))
    return rows
mac=[r for name,p in [('new_tax',{}),('reallocation',dict(spending_displaced=1)),('tax_loss_adaptive',dict(loss=.25)),('tax_loss_fixed',dict(loss=.25,adaptive=False)),('rate_shock',dict(rate_shock=2,loss=.25))] for r in macro(name,**p)]
write('macro_sensitivity.csv',mac)
for r in mac:
    if r['year']==30:print('macro',r)
print('Done; all assertions passed. No independent review.')
