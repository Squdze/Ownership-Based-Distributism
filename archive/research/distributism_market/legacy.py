"""Synthetic coupled economy, NOT calibrated Belgium or a complete SFC model.
Python 3 + numpy. Annual nominal euro flows; real indicators deflated by price.
One aggregate domestic firm, bank, government, public fund and foreign sector.
One adult reference person per household, with dependent children. No mortgage,
interbank market, full central bank balance sheet, matching firms or legal benefits.
All behavioral parameters are assumptions; policy effects may have either sign.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import argparse, csv, json
import numpy as np

@dataclass(frozen=True)
class Params:
    n: int=4000
    years: int=30
    seed: int=61206
    reform: bool=False
    bank_shock: bool=False
    recession: bool=False
    job_effect: float=0.0  # +/- change in annual hiring probability for an additional 6 months of buffer
    quit_effect: float=.015
    levy: float=.006
    tax_erosion: float=0.
    capital_fraction: float=.5
    reserve_fraction: float=.3
    grant: float=5000.
    benefit_first: float=.55
    benefit_later: float=.25
    cap_target: float=.12
    liquid_target: float=.12  # cash/deposits proxy, NOT LCR
    rate_shock: float=0.
    def __post_init__(self):
        if self.n<100 or self.years<1:raise ValueError('n >= 100, years >= 1')
        for name in ('tax_erosion','capital_fraction','reserve_fraction','benefit_first','benefit_later'):
            if not 0<=getattr(self,name)<=1:raise ValueError(name)
        if self.capital_fraction+self.reserve_fraction>1:raise ValueError('budget fractions')
        if min(self.cap_target,self.liquid_target)<=0 or min(self.levy,self.grant,self.rate_shock)<0:raise ValueError('invalid rate/amount')

class Economy:
    def __init__(self,p):
        self.p=p; r=np.random.default_rng(p.seed); n=p.n
        # Only initial broad age composition anchored to Statbel 1 Jan 2026.
        old_n=round(n*2452949/9562961)
        ages=np.concatenate((r.integers(18,65,n-old_n),r.integers(65,91,old_n)));r.shuffle(ages)
        self.h=dict(age=ages, cash=r.lognormal(8.7,1.,n), shares=r.lognormal(7.7,1.3,n),
                    debt=np.where(r.random(n)<.38,r.lognormal(8.0,.8,n),0.), arrears=np.zeros(n),
                    wage=r.lognormal(np.log(30000),.3,n), skill=np.ones(n), job=r.random(n)>.08,
                    duration=np.zeros(n,int), missed=np.zeros(n,int), used=np.zeros(n), displaced=np.zeros(n,bool),
                    rent_factor=r.uniform(.75,1.25,n), kids=np.zeros((n,18),int))
        h=self.h; h['job'] &= h['age']<65
        # Match aggregate child/adult ratio; family allocation and ages remain synthetic.
        for a in range(18):
            pool=np.flatnonzero((h['age']>=20+a)&(h['age']<46+a))
            if len(pool):
                parents=r.choice(pool,size=round(n*2304673/9562961/18),replace=True)
                np.add.at(h['kids'][:,a],parents,1)
        self.price=1.;self.share_price=1.;self.infl=.02;self.rate=.04
        self.firm=10000*n;self.gov=1000*n;self.fund=0.;self.foreign=35000*n
        self.firmloan=9000*n;self.bonds=22000*n;self.equity=4000*n
        self.reserve=15000*n;self.foreign_cash=0.
        self.fundshares=0.;self.foreignshares=20000*n;self.units=h['shares'].sum()+self.foreignshares
        self.plant=60000*n;self.tech=1.
        self.reserve=self.deposits()+self.equity-self.loans()-self.bonds
        self.funding=max(0,15000*n-self.reserve);self.reserve+=self.funding
        self.sales=23000*n;self.last_profit=.05*self.sales; self.last_capacity=self.sales
        self.prev_job_rate=h['job'][h['age']<65].mean();self.prev_sales_real=self.sales
        self.rows=[];self.check()
    def deposits(self):return self.h['cash'].sum()+self.firm+self.gov+self.fund+self.foreign
    def loans(self):return self.h['debt'].sum()+self.firmloan
    def check(self):
        err=self.loans()+self.bonds+self.reserve-self.deposits()-self.equity-self.funding
        tol=1e-5+1e-10*max(1,self.deposits())
        assert abs(err)<tol,(err,'bank')
        assert abs(self.h['shares'].sum()+self.foreignshares+self.fundshares-self.units)<1e-5
        assert min(self.firm,self.gov,self.fund,self.foreign,self.reserve,self.firmloan,self.bonds,self.funding)>=-1e-6
        for k in ('cash','debt','shares','arrears','used','kids'):assert np.min(self.h[k],initial=0)>=-1e-7,k
        assert np.all(np.isfinite(self.h['cash']))
        return err
    def gov_pay(self,x):
        x=float(x);short=max(0,x-self.gov);self.bonds+=short;self.gov+=short;self.gov-=x
    def cap_credit(self):
        # full risk weight for all private loans; govt bonds omitted from risk proxy.
        # new loans create deposits, reserve stock unchanged; liquidity ratio falls.
        return max(0,min(self.equity/self.p.cap_target-self.loans(),self.reserve/self.p.liquid_target-self.deposits()))
    def sell(self,desired):
        h=self.h; units=np.minimum(h['shares'],np.maximum(0,desired)/self.share_price)
        val=units.sum()*self.share_price
        if val>self.foreign:units*=self.foreign/val;val=self.foreign
        h['shares']-=units;h['cash']+=units*self.share_price;self.foreign-=val;self.foreignshares+=units.sum()
        return val
    def buy(self,desired):
        h=self.h;val=np.minimum(h['cash'],np.maximum(0,desired));units=val.sum()/self.share_price
        if units>self.foreignshares:val*=self.foreignshares/units;units=self.foreignshares
        h['cash']-=val;h['shares']+=val/self.share_price;self.foreign+=val.sum();self.foreignshares-=units
        return val.sum()
    def append(self,ages,children=None):
        m=len(ages)
        if not m:return
        h=self.h; ages=np.asarray(ages,int)
        v=dict(age=ages,cash=np.zeros(m),shares=np.zeros(m),debt=np.zeros(m),arrears=np.zeros(m),
               wage=np.full(m,27000*self.price),skill=np.ones(m),job=np.zeros(m,bool),duration=np.full(m,2,int),
               missed=np.zeros(m,int),used=np.zeros(m),displaced=np.zeros(m,bool),rent_factor=np.ones(m),kids=np.zeros((m,18),int))
        for k in h:h[k]=np.concatenate((h[k],v[k]),axis=0)
    def demography(self,r):
        h=self.h;n=len(h['age']);population_before=n+h['kids'].sum();h['age']+=1
        death=r.random(n)<np.clip(.001+.004*np.exp((h['age']-65)/12),0,.45)
        emig=(r.random(n)<.005)&(~death)
        leaving=death|emig; survivors=np.flatnonzero(~leaving)
        if len(survivors)==0:raise ValueError('population extinct')
        # children age; adult children start their own synthetic single-reference household.
        adult_children=int(h['kids'][:,17].sum());h['kids'][:,1:]=h['kids'][:,:-1].copy();h['kids'][:,0]=0
        birth=(r.random(n)<.065)&(h['age']>=20)&(h['age']<=42)&(~leaving);h['kids'][:,0]=birth
        # settle estates / emigrants: shares can be liquidated; debt repayment destroys deposits.
        self.sell(np.where(leaving,np.maximum(0,h['debt']+h['arrears']-h['cash']),0.))
        pay=np.where(leaving,np.minimum(h['cash'],h['debt']),0.);h['cash']-=pay;h['debt']-=pay
        loss=h['debt'][leaving].sum();self.equity-=loss;h['debt'][leaving]=0.
        rentpay=np.where(leaving,np.minimum(h['cash'],h['arrears']),0.);h['cash']-=rentpay;h['arrears']-=rentpay;self.firm+=rentpay.sum()
        # all remaining private financial assets transferred to heirs or abroad.
        estate_tax=0.
        for i in np.flatnonzero(death):
            j=int(r.choice(survivors));estate=h['cash'][i]+h['shares'][i]*self.share_price
            tax=min(h['cash'][i],.10*max(0,estate-50000*self.price));estate_tax+=tax;self.gov+=tax
            h['cash'][j]+=h['cash'][i]-tax;h['shares'][j]+=h['shares'][i]
            h['kids'][j]+=h['kids'][i] # stylized guardianship, no child disappears at death
        emigrant_children=int(h['kids'][emig].sum())
        self.foreign+=h['cash'][emig].sum();self.foreignshares+=h['shares'][emig].sum()
        for k in list(h):h[k]=h[k][~leaving]
        immigration=int(r.poisson(.007*n));self.append(np.full(adult_children,18));self.append(r.integers(20,46,immigration))
        assert len(h['age'])+h['kids'].sum()==population_before+birth.sum()-death.sum()-emig.sum()-emigrant_children+immigration
        return dict(births=int(birth.sum()),deaths=int(death.sum()),emigrants=int(emig.sum()),emigrant_children=emigrant_children,immigrants=immigration,new_adults=adult_children,estate_tax=estate_tax,estate_loan_loss=loss)
    def step(self,t):
        p=self.p;h=self.h;r=np.random.default_rng(p.seed+1000*t)
        dem=self.demography(r);n=len(h['age']); kids=h['kids'].sum(axis=1);working=h['age']<65
        crisis=p.recession and t in (3,4,12);shock=p.bank_shock and t==3
        # macro/market changes use lagged sector outcomes, exogenous stress is common across arms.
        demand_gap=np.clip(self.sales/max(self.last_capacity,1)-1,-.4,.4)
        self.infl=float(np.clip(.65*self.infl+.35*.02+.06*demand_gap+(.035 if crisis else 0),-.02,.13))
        self.price*=1+self.infl;self.tech*=1.005
        policy_rate=.02+(p.rate_shock if t>=3 else 0)+(.01 if crisis else 0)
        self.rate=.65*self.rate+.35*(policy_rate+.02)
        ret=np.clip(.025+.12*demand_gap+r.normal(0,.12)-(.35 if crisis else 0),-.6,.6)
        self.share_price*=max(.15,(1+ret)*(1+self.infl))
        if shock:
            # external depositor withdraws outside the modeled bank; reserve and deposits decline equally.
            withdrawal=min(self.reserve,self.foreign,.8*self.reserve);self.reserve-=withdrawal;self.foreign-=withdrawal;self.foreign_cash+=withdrawal
            loss=.08*self.firmloan;self.firmloan-=loss;self.equity-=loss
        else:withdrawal=loss=0.
        rent=7000*self.price*h['rent_factor']*(1+.15*kids)*np.where(h['displaced'],.70,1.)
        essential=(9000+3500*kids)*self.price;cost=rent+essential
        # benefit is only first annual period; later reduced assistance, no guarantee indefinitely.
        buffer=(h['cash']+.7*h['shares']*self.share_price)/np.maximum(cost+h['debt']*.10,1)*12
        # autonomy effect permitted to be positive, zero or negative. No direct policy-group label in transitions.
        hiring=np.clip(.47+.25*demand_gap-.16*crisis-.10*(self.cap_credit()<1)+p.job_effect*np.clip(buffer/6,0,2),.02,.92)
        quitprob=np.clip(p.quit_effect*np.clip((buffer-3)/9,0,1),0,.25)
        u=r.random(n);old=h['job'].copy();quit=old&working&(u<quitprob)
        layprob=np.clip(.035-.10*demand_gap+.10*crisis,.01,.3)
        laid=old&working&(~quit)&(u<quitprob+layprob)
        h['job']=working&np.where(old,~(quit|laid),u<hiring)
        hire=(~old)&h['job'];h['duration']=np.where(h['job']|~working,0,h['duration']+1)
        h['wage']*=1+self.infl+.003;gross=h['wage']*h['skill']*h['job']
        # firm working capital credit linked to household/labor demand and bank constraints.
        need=max(0,gross.sum()-self.firm);firmcredit=min(need,self.cap_credit());self.firmloan+=firmcredit;self.firm+=firmcredit
        wage_shortfall=max(0,gross.sum()-self.firm)
        if gross.sum()>self.firm:gross*=self.firm/gross.sum()
        self.firm-=gross.sum();h['cash']+=gross
        tax=.22*gross;h['cash']-=tax;self.gov+=tax.sum()
        benefit=np.where(working&~h['job'],np.minimum(h['wage']*np.where(h['duration']<=1,p.benefit_first,p.benefit_later),18000*self.price),0.)
        pension=np.where(~working,14500*self.price,0.);family=900*self.price*kids
        self.gov_pay((benefit+pension+family).sum());h['cash']+=benefit+pension+family
        # reform levy only actual collected resources; not a claim about national tax law.
        program=0.;grant_paid=reserve_paid=0.;fund_paid=0.;admin=0.;grant_invested=0.
        if p.reform:
            wealth=h['cash']+h['shares']*self.share_price-h['debt']-h['arrears']
            levy=np.minimum(h['cash'],p.levy*(1-p.tax_erosion)*np.maximum(wealth-25000*self.price,0));h['cash']-=levy;self.gov+=levy.sum();program=levy.sum()
            admin=.03*program;self.gov_pay(admin);self.firm+=admin;net=program-admin
            claim=np.where((h['age']>=18)&(h['age']<=30),np.maximum(0,np.minimum(p.grant-h['used'],p.grant*np.clip((50000-wealth/self.price)/40000,0,1))),0.)*self.price
            grant=claim*min(1,net*p.capital_fraction/max(claim.sum(),1e-12));grant_paid=grant.sum();self.gov_pay(grant_paid);h['cash']+=grant;h['used']+=grant/self.price;grant_invested=self.buy(grant)
            eligible=(wealth<10000*self.price)&working;request=eligible*1200*self.price
            transfer=request*min(1,net*p.reserve_fraction/max(request.sum(),1e-12));reserve_paid=transfer.sum();self.gov_pay(reserve_paid);h['cash']+=transfer
            fund_paid=max(0,net-grant_paid-reserve_paid);self.gov_pay(fund_paid);self.fund+=fund_paid
            purchase=min(self.fund,self.foreignshares*self.share_price);self.fund-=purchase;self.foreign+=purchase;self.foreignshares-=purchase/self.share_price;self.fundshares+=purchase/self.share_price
        # interest paid only when cash available, no phantom interest revenue on distressed loans.
        intr=np.minimum(h['cash'],h['debt']*self.rate);h['cash']-=intr;self.equity+=intr.sum()
        rep=np.minimum(h['cash']*.15,h['debt']*.12);h['cash']-=rep;h['debt']-=rep
        # households liquidate risky assets before new borrowing for necessities.
        self.sell(np.maximum(0,cost-h['cash']))
        desired=np.minimum(np.maximum(0,cost-h['cash']),np.maximum(0,.40*h['wage']-h['debt']))
        credit=desired*min(1,self.cap_credit()/max(desired.sum(),1e-12));h['debt']+=credit;h['cash']+=credit
        rentpaid=np.minimum(rent,h['cash']);h['cash']-=rentpaid;self.firm+=rentpaid.sum();h['arrears']+=rent-rentpaid
        other=np.minimum(essential,h['cash']);h['cash']-=other;dom=.8*other.sum();self.firm+=dom;self.foreign+=other.sum()-dom
        unmet=cost-rentpaid-other;h['missed']=np.where(unmet>1,h['missed']+1,0)
        arrearrep=np.minimum(h['arrears'],h['cash']*.25);h['cash']-=arrearrep;h['arrears']-=arrearrep;self.firm+=arrearrep.sum()
        eviction=(h['missed']>=2)&(h['arrears']>rent*.5)&~h['displaced'];h['displaced']|=eviction
        # eviction proxy and bankruptcy proxy: costs are explicitly stylized, not Belgian procedures.
        default=(h['missed']>=3)&(h['debt']>0);default_loss=h['debt'][default].sum();self.equity-=default_loss;h['debt'][default]=0.
        # after insolvency arrears written off as matching firm's rental receivable.
        arrear_loss=h['arrears'][default|eviction].sum();h['arrears'][default|eviction]=0.
        training=(r.random(n)<.06)&working&(buffer>6)&(h['cash']>3000*self.price)
        trainingcost=training*500*self.price;h['cash']-=trainingcost;self.firm+=trainingcost.sum();h['skill']*=1+.015*training
        extra=np.minimum(h['cash']*.06,np.maximum(0,h['cash']-cost*.25));h['cash']-=extra;self.firm+=.8*extra.sum();self.foreign+=.2*extra.sum()
        voluntary=np.where(r.random(n)<.1,h['shares']*self.share_price*.03,0);sold=self.sell(voluntary)
        self.buy(np.maximum(0,h['cash']-cost*.5)*.05)
        # govt purchases domestic output, exports paid by foreign depositors.
        public=2500*self.price*n;self.gov_pay(public);self.firm+=public
        export=min(self.foreign,5000*self.price*n*(.75 if crisis else 1));self.foreign-=export;self.firm+=export
        sales=rentpaid.sum()+dom+.8*extra.sum()+trainingcost.sum()+public+export+admin
        # private firm capex responds to sales, rate and credit supply; imported capital goods.
        capacity=self.plant*.48*self.tech*self.price
        investment_desired=max(0,.055*self.plant*self.price*(1+np.clip(sales/max(capacity,1)-1,-.5,.5))*(1-min(.8,self.rate*4)))
        newloan=min(max(0,investment_desired-self.firm*.12),self.cap_credit());self.firmloan+=newloan;self.firm+=newloan
        invest=min(investment_desired,self.firm*.20);self.firm-=invest;self.foreign+=invest;self.plant=.96*self.plant+invest/self.price
        finterest=min(self.firm,self.firmloan*self.rate);self.firm-=finterest;self.equity+=finterest
        frepay=min(self.firm*.08,self.firmloan*.08);self.firm-=frepay;self.firmloan-=frepay
        profit=sales-gross.sum()-finterest-.04*self.plant*self.price-arrear_loss
        ftax=min(self.firm,.20*max(0,profit));self.firm-=ftax;self.gov+=ftax
        # optional employee ownership; paid from positive excess profit and cash, buys existing shares.
        worker_contribution=0.
        if p.reform:
            worker_contribution=min(.1*max(0,profit-ftax-.05*self.plant*self.price),.15*max(0,self.firm-gross.sum()*.10))
            if h['job'].sum():
                wc=h['job']*worker_contribution/h['job'].sum();self.firm-=worker_contribution;h['cash']+=wc;self.buy(wc)
            else:worker_contribution=0.
        dividend=min(self.firm*.05,.20*max(0,profit-ftax-worker_contribution));self.firm-=dividend
        h['cash']+=dividend*h['shares']/self.units;self.fund+=dividend*self.fundshares/self.units;self.foreign+=dividend*self.foreignshares/self.units
        # pay a share of actually received public-fund dividends to residents.
        fund_distribution=min(self.fund,.30*dividend*self.fundshares/self.units);self.fund-=fund_distribution;h['cash']+=fund_distribution/n
        # pay govt bond interest, finance actual shortage, not an imposed zero debt.
        gint=self.bonds*policy_rate;self.gov_pay(gint);self.equity+=gint
        # repay govt bonds using spare government deposits.
        repay=min(self.bonds,max(0,self.gov-500*self.price*n));self.gov-=repay;self.bonds-=repay
        # banking interest margin retained except a capped payout to households.
        bd=min(max(0,self.equity-.18*self.loans()),.02*max(0,self.equity));self.equity-=bd;h['cash']+=bd/n
        self.last_capacity=capacity;self.sales=sales;self.last_profit=profit
        err=self.check();wealth=(h['cash']+h['shares']*self.share_price-h['debt']-h['arrears'])/self.price
        # no benefit double counting, conservative zero post-job income for six-month measure.
        months=12*np.maximum(0,h['cash']+.7*h['shares']*self.share_price)/(cost+h['debt']*.1)
        top_n=max(1,int(.1*n));top=np.sort(wealth)[-top_n:].sum()/wealth.sum() if wealth.sum()>0 else float('nan')
        row=dict(year=t,adults=n,children=int(kids.sum()),retired=int((~working).sum()),**dem,
                 real_domestic_sales=sales/self.price,real_sales_per_adult=sales/self.price/n,inflation=self.infl,
                 unemployment_proxy=(working&~h['job']).sum()/max(1,working.sum()),real_wage_employed=gross.sum()/max(1,h['job'].sum())/self.price,
                 hired=int(hire.sum()),voluntary_quits=int(quit.sum()),training=int(training.sum()),median_net_financial_wealth=float(np.median(wealth)),
                 six_month_autonomy=float(np.mean(months>=6)),top10_net_wealth_share=top,household_debt=h['debt'].sum()/self.price,
                 rent_arrears=h['arrears'].sum()/self.price,evictions_proxy=int(eviction.sum()),defaults=int(default.sum()),unmet=unmet.sum()/self.price,
                 bank_credit=(credit.sum()+firmcredit+newloan)/self.price,bank_equity=self.equity/self.price,
                 bank_capital_proxy=self.equity/max(1,self.loans()),bank_liquidity_proxy=self.reserve/max(1,self.deposits()),
                 bank_withdrawal=withdrawal/self.price,bank_writeoffs=(default_loss+loss+dem['estate_loan_loss'])/self.price,
                 real_plant=self.plant,real_investment=invest/self.price,real_public_debt=self.bonds/self.price,
                 real_program_tax=program/self.price,real_grants=grant_paid/self.price,real_grant_invested=grant_invested/self.price,real_reserve_support=reserve_paid/self.price,
                 real_fund_contribution=fund_paid/self.price,real_admin=admin/self.price,real_worker_contribution=worker_contribution/self.price,
                 real_public_fund=(self.fund+self.fundshares*self.share_price)/self.price,real_share_price=self.share_price/self.price,real_fund_distribution=fund_distribution/self.price,real_unpaid_wages_proxy=wage_shortfall/self.price,
                 bank_balance_error=err,share_balance_error=self.h['shares'].sum()+self.foreignshares+self.fundshares-self.units)
        assert abs(program-grant_paid-reserve_paid-fund_paid-admin)<1e-5
        self.rows.append(row);return row
    def run(self):
        for t in range(1,self.p.years+1):self.step(t)
        return self.rows

def run_cases(out):
    cases={'control':Params(),'reform_neutral':Params(reform=True),
           'control_positive':Params(job_effect=.025),'reform_positive':Params(reform=True,job_effect=.025),
           'control_negative':Params(job_effect=-.025),'reform_negative':Params(reform=True,job_effect=-.025),
           'crisis_control':Params(recession=True,bank_shock=True,rate_shock=.02),
           'crisis_reform':Params(reform=True,recession=True,bank_shock=True,rate_shock=.02,tax_erosion=.25),
           'bank_only':Params(bank_shock=True),'tax_erosion':Params(reform=True,tax_erosion=.50)}
    rows=[dict(case=k,**r) for k,p in cases.items() for r in Economy(p).run()]
    out.mkdir(parents=True,exist_ok=True)
    with (out/'results.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/'parameters.json').write_text(json.dumps({k:asdict(p) for k,p in cases.items()},indent=2))
    for r in rows:
        if r['year'] in (3,30):print(r['case'],r['year'],*[round(r[k],4) for k in ('unemployment_proxy','six_month_autonomy','median_net_financial_wealth','bank_credit','real_public_debt','bank_balance_error')])
    return rows
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=Path(__file__).parent);args=a.parse_args();run_cases(args.out)
