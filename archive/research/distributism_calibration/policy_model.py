"""Synthetic coupled economy with credit recovery and multiple firms, NOT calibrated Belgium or a complete SFC model.
Python 3 + numpy. Annual nominal euro flows; real indicators deflated by price.
Independent domestic firms in four stylized sectors; one bank, public fund and foreign sector. Equity holdings are diversified pool units, not company-specific votes.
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
    public_program: bool | None=None
    worker_program: bool | None=None
    bank_shock: bool=False
    recession: bool=False
    job_effect: float=0.0  # +/- change in annual hiring probability for an additional 6 months of buffer
    quit_effect: float=.015
    estate_threshold: float=1000000.
    estate_rate: float=.20
    estate_allocation: float=.50
    refinance: bool=True
    fiscal_rule: bool=True
    firm_count: int=40
    allow_issue: bool=True
    private_recap: bool=True
    base_labor_tax: float=.22
    estate_tail: bool=False
    foreign_supply: float=1.0
    underwriting: bool=True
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
        for name in ('tax_erosion','capital_fraction','reserve_fraction','benefit_first','benefit_later','estate_rate','estate_allocation','base_labor_tax','foreign_supply'):
            if not 0<=getattr(self,name)<=1:raise ValueError(name)
        if self.capital_fraction+self.reserve_fraction>1:raise ValueError('budget fractions')
        if min(self.cap_target,self.liquid_target)<=0 or min(self.estate_threshold,self.grant,self.rate_shock)<0 or self.firm_count<4:raise ValueError('invalid rate/amount')

def agent_uniform(ids,seed,year,event):
    """Stateless per-agent/event uniforms; shared exogenous draws for shared IDs."""
    x=np.asarray(ids,dtype=np.uint64).copy()
    x ^= np.uint64((seed*1000003+year*1000033+event*1000037) % (1<<64))
    with np.errstate(over='ignore'):
        x+=np.uint64(0x9E3779B97F4A7C15)
        x=(x^(x>>np.uint64(30)))*np.uint64(0xBF58476D1CE4E5B9)
        x=(x^(x>>np.uint64(27)))*np.uint64(0x94D049BB133111EB)
        x=x^(x>>np.uint64(31))
    return (x>>np.uint64(11)).astype(float)*(1.0/2**53)

class Economy:
    def draw(self,event):return agent_uniform(self.h['id'],self.p.seed,self.year,event)
    def event_rng(self,event):return np.random.default_rng(np.random.SeedSequence([self.p.seed,self.year,event]))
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
        h=self.h; h['id']=np.arange(n,dtype=np.int64); self.next_id=n; self.year=0; self.procurement_canceled=0.; h['job'] &= h['age']<65
        h['public_due']=np.zeros(n);h['sell_order']=np.zeros(n)
        if p.estate_tail:
            # Artificial sensitivity test, not an estimate of Belgian wealth distribution.
            ii=np.flatnonzero(h['age']>=70)[:max(1,n//200)]
            h['cash'][ii]+=1250000.;h['shares'][ii]+=750000.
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
        self.fundshares=0.;self.foreignshares=20000*n*p.foreign_supply;self.units=h['shares'].sum()+self.foreignshares
        self.plant=60000*n;self.tech=1.
        self.reserve=self.deposits()+self.equity-self.loans()-self.bonds
        self.funding=max(0,15000*n-self.reserve);self.reserve+=self.funding
        self.sales=23000*n;self.last_profit=.05*self.sales; self.last_capacity=self.sales
        self.prev_job_rate=h['job'][h['age']<65].mean();self.prev_sales_real=self.sales
        self.rows=[]
        m=p.firm_count; self.sector=np.arange(m)%4; self.firm_rng=np.random.default_rng(p.seed+900000)
        size=self.firm_rng.lognormal(0,.65,m);size/=size.sum()
        self.fc=size*self.firm;self.fl=size*self.firmloan;self.fk=size*self.plant
        self.fs=size*self.sales; self.fprod=self.firm_rng.uniform(.8,1.2,m);self.fprice=np.ones(m)
        self.fid=np.arange(m); self.next_fid=m; self.falive=np.ones(m,bool);self.employer=np.full(n,-1,int)
        self.cb_claim=self.funding;self.cb_other=self.reserve-self.funding;self.cb_income=0.
        self.gov_arrears=0.;self.foreign_public_due=0.;self.prev_imbalance=0.;self.bank_foreign_fraction=0.; self.market_entries=0;self.market_exits=0;self.check()
    @property
    def firm(self): return float(self.fc.sum()) if hasattr(self,'fc') else self._firm
    @firm.setter
    def firm(self,v): self._firm=v
    @property
    def firmloan(self): return float(self.fl.sum()) if hasattr(self,'fl') else self._firmloan
    @firmloan.setter
    def firmloan(self,v): self._firmloan=v
    @property
    def plant(self): return float(self.fk.sum()) if hasattr(self,'fk') else self._plant
    @plant.setter
    def plant(self,v): self._plant=v
    def market_weights(self,sector=None):
        # buyers choose on relative price and productive capacity; market share can change.
        avail=self.falive if sector is None else (self.falive & (self.sector==sector))
        w=np.where(avail,np.sqrt(np.maximum(self.fk,1.))*self.fprod/np.maximum(self.fprice,.1)**2,0.)
        if w.sum()==0: w=np.where(self.falive,1.,0.)
        return w/max(w.sum(),1e-12)
    def receive(self,x,sector=None):
        v=float(x)*self.market_weights(sector); self.fc+=v; self.current_sales+=v
    def grant_cash_to_firms(self,x):
        self.fc+=float(x)*self.market_weights()
    def allocate_credit(self,needs):
        needs=np.maximum(0,needs)*self.falive
        if self.p.underwriting:
            # Illustrative cash-flow/collateral lending limit, not a calibrated credit score.
            limit=.65*self.fk*self.price+.50*np.maximum(0,self.fs)
            needs=np.minimum(needs,np.maximum(0,limit-self.fl))
        v=needs*min(1,self.cap_credit()/max(needs.sum(),1e-12));self.fl+=v;self.fc+=v
        return v
    def recap_bank(self):
        # Voluntary external subscription, capped by available investor deposits.
        # No government guarantee, no automatic equity creation without payment.
        if not self.p.private_recap:return 0.
        target=.14*self.loans();gap=max(0,target-self.equity)
        if self.equity>=.10*self.loans():return 0.
        amount=min(gap,.15*self.foreign)
        if amount<=0 or (self.equity<0 and amount<=-self.equity):return 0.
        old=max(0,self.equity);new=max(0,self.equity+amount)
        self.bank_foreign_fraction=min(1.,(old*self.bank_foreign_fraction+max(0,new-old))/max(new,1e-12))
        self.foreign-=amount;self.equity+=amount
        return amount
    def refinance_bank(self,policy_rate,shock):
        # One bank: private external deposits can return; no interbank network is simulated.
        if not self.p.refinance:return 0.,0.,0.,0.
        returned=0. if shock else .30*self.foreign_cash
        self.foreign_cash-=returned; self.foreign+=returned;self.reserve+=returned
        # refinancing is a collateralized liability, never equity. Collateral proxy excludes double pledge.
        margin=.70*(self.loans()+self.bonds)-self.funding
        gap=max(0,1.35*self.p.liquid_target*self.deposits()-self.reserve)
        eligible=self.equity>=.045*max(1,self.loans())
        draw=min(gap,max(0,margin)) if eligible else 0.
        self.reserve+=draw;self.funding+=draw;self.cb_claim+=draw
        interest=min(self.reserve,max(0,self.funding*(policy_rate+.005)))
        self.reserve-=interest;self.equity-=interest;self.cb_income+=interest
        excess=max(0,self.reserve-1.6*self.p.liquid_target*self.deposits())
        repayment=min(self.funding,excess);self.reserve-=repayment;self.funding-=repayment;self.cb_claim-=repayment
        return draw,repayment,returned,interest
    def deposits(self):return self.h['cash'].sum()+self.firm+self.gov+self.fund+self.foreign
    def loans(self):return self.h['debt'].sum()+self.firmloan
    def check(self):
        err=self.loans()+self.bonds+self.reserve-self.deposits()-self.equity-self.funding
        tol=1e-5+1e-10*max(1,self.deposits())
        assert abs(err)<tol,(err,'bank')
        assert abs(self.h['shares'].sum()+self.foreignshares+self.fundshares-self.units)<1e-5
        assert min(self.firm,self.gov,self.fund,self.foreign,self.reserve,self.firmloan,self.bonds,self.funding)>=-1e-6
        for k in ('cash','debt','shares','arrears','used','kids','public_due','sell_order'):assert np.min(self.h[k],initial=0)>=-1e-7,k
        assert np.all(np.isfinite(self.h['cash']))
        if hasattr(self,'cb_claim'):
            assert abs(self.cb_claim-self.funding)<tol
            assert abs(self.cb_claim+self.cb_other-self.reserve-self.foreign_cash-self.cb_income)<tol
            assert min(self.fc.min(),self.fl.min(),self.fk.min())>=-1e-5
        return err
    def gov_pay(self,x):
        x=float(x);short=max(0,x-self.gov)
        if self.p.fiscal_rule:short=min(short,self.issuance_left,max(0,self.reserve/self.p.liquid_target-self.deposits()))
        self.bonds+=short;self.gov+=short
        self.issuance_left=max(0,self.issuance_left-short)
        paid=min(x,self.gov);self.gov-=paid
        return paid
    def cap_credit(self):
        # full risk weight for all private loans; govt bonds omitted from risk proxy.
        # new loans create deposits, reserve stock unchanged; liquidity ratio falls.
        return max(0,min(self.equity/self.p.cap_target-self.loans(),self.reserve/self.p.liquid_target-self.deposits()))
    def sell(self,desired):
        h=self.h; requested=np.minimum(h['shares'],np.maximum(0,desired)/self.share_price)
        self.sell_requested+=requested.sum()*self.share_price
        units=requested.copy();val=units.sum()*self.share_price
        if val>self.foreign:units*=self.foreign/max(val,1e-12);val=self.foreign
        h['shares']-=units;h['cash']+=units*self.share_price;self.foreign-=val;self.foreignshares+=units.sum()
        h['sell_order']=np.minimum(h['shares'],np.maximum(h['sell_order']-units,requested-units))
        return val
    def buy(self,desired,issue=False):
        h=self.h;val=np.minimum(h['cash'],np.maximum(0,desired));requested=val.sum()
        self.buy_requested+=requested
        if requested<=1e-12:return 0.
        # Unfilled domestic sell orders may match current purchases. No self-trading.
        offer=np.where(val<=1e-12,np.minimum(h['sell_order'],h['shares']),0.)
        domestic=min(requested,offer.sum()*self.share_price)
        sold=offer*(domestic/max(offer.sum()*self.share_price,1e-12));h['shares']-=sold;h['sell_order']=np.maximum(0,h['sell_order']-sold);h['cash']+=sold*self.share_price
        remaining=requested-domestic
        primary=min(remaining*.35,self.issue_left) if issue and self.p.allow_issue else 0.
        secondary=min(max(0,remaining-primary),self.foreignshares*self.share_price)
        amount=domestic+primary+secondary;val*=amount/requested
        h['cash']-=val;h['shares']+=val/self.share_price;self.foreign+=secondary;self.foreignshares-=secondary/self.share_price
        self.units+=primary/self.share_price;self.issue_left-=primary
        self.primary_issued+=primary;self.domestic_matched+=domestic;self.grant_cash_to_firms(primary)
        return amount
    def append(self,ages,children=None):
        m=len(ages)
        if not m:return
        h=self.h; ages=np.asarray(ages,int)
        v=dict(id=np.arange(self.next_id,self.next_id+m,dtype=np.int64),age=ages,cash=np.zeros(m),shares=np.zeros(m),debt=np.zeros(m),arrears=np.zeros(m),
               wage=np.full(m,27000*self.price),skill=np.ones(m),job=np.zeros(m,bool),duration=np.full(m,2,int),
               missed=np.zeros(m,int),used=np.zeros(m),displaced=np.zeros(m,bool),rent_factor=np.ones(m),kids=np.zeros((m,18),int),public_due=np.zeros(m),sell_order=np.zeros(m))
        self.next_id+=m
        for k in h:h[k]=np.concatenate((h[k],v[k]),axis=0)
        self.employer=np.append(self.employer,np.full(m,-1,int))
    def demography(self,r):
        h=self.h;n=len(h['age']);population_before=n+h['kids'].sum();h['age']+=1
        death=self.draw(1)<np.clip(.001+.004*np.exp((h['age']-65)/12),0,.45)
        emig=(self.draw(2)<.005)&(~death)
        leaving=death|emig; survivors=np.flatnonzero(~leaving)
        if len(survivors)==0:raise ValueError('population extinct')
        # children age; adult children start their own synthetic single-reference household.
        adult_children=int(h['kids'][:,17].sum());h['kids'][:,1:]=h['kids'][:,:-1].copy();h['kids'][:,0]=0
        birth=(self.draw(3)<.065)&(h['age']>=20)&(h['age']<=42)&(~leaving);h['kids'][:,0]=birth
        # settle estates / emigrants: shares can be liquidated; debt repayment destroys deposits.
        self.sell(np.where(leaving,np.maximum(0,h['debt']+h['arrears']-h['cash']),0.))
        pay=np.where(leaving,np.minimum(h['cash'],h['debt']),0.);h['cash']-=pay;h['debt']-=pay
        loss=h['debt'][leaving].sum();self.equity-=loss;h['debt'][leaving]=0.
        rentpay=np.where(leaving,np.minimum(h['cash'],h['arrears']),0.);h['cash']-=rentpay;h['arrears']-=rentpay;self.receive(rentpay.sum(),0)
        # all remaining private financial assets transferred to heirs or abroad.
        estate_tax=0.
        for i in np.flatnonzero(death):
            j=int(survivors[min(len(survivors)-1,int(agent_uniform([h['id'][i]],self.p.seed,self.year,4)[0]*len(survivors)))]);estate=h['cash'][i]+h['shares'][i]*self.share_price
            tax=min(h['cash'][i],self.p.estate_rate*(1-self.p.tax_erosion)*max(0,estate-self.p.estate_threshold*self.price));estate_tax+=tax;self.gov+=tax
            h['cash'][j]+=h['cash'][i]-tax;h['shares'][j]+=h['shares'][i]
            h['public_due'][j]+=h['public_due'][i]
            h['kids'][j]+=h['kids'][i] # stylized guardianship, no child disappears at death
        emigrant_children=int(h['kids'][emig].sum())
        self.foreign_public_due+=h['public_due'][emig].sum()
        self.foreign+=h['cash'][emig].sum();self.foreignshares+=h['shares'][emig].sum()
        for k in list(h):h[k]=h[k][~leaving]
        self.employer=self.employer[~leaving]
        immigration=int(self.event_rng(5).poisson(.007*n));self.append(np.full(adult_children,18));self.append(self.event_rng(6).integers(20,46,immigration))
        assert len(h['age'])+h['kids'].sum()==population_before+birth.sum()-death.sum()-emig.sum()-emigrant_children+immigration
        return dict(births=int(birth.sum()),deaths=int(death.sum()),emigrants=int(emig.sum()),emigrant_children=emigrant_children,immigrants=immigration,new_adults=adult_children,estate_tax=estate_tax,estate_loan_loss=loss)
    def step(self,t):
        p=self.p;h=self.h;self.year=t;r=self.event_rng(100)
        self.current_sales=np.zeros_like(self.fc);self.primary_issued=0.;self.buy_requested=0.;self.sell_requested=0.;self.domestic_matched=0.;h['sell_order'].fill(0.);self.issue_left=.025*self.plant*self.price
        # Fiscal limit is expressed relative to previous turnover, not GDP; not a legal debt rule.
        debt_space=max(0,1.4*self.sales-self.bonds)
        self.issuance_left=min(.035*self.sales,debt_space) if p.fiscal_rule else float('inf')
        self.gov_unpaid=0.
        dem=self.demography(r);n=len(h['age']); kids=h['kids'].sum(axis=1);working=h['age']<65
        crisis=p.recession and t in (3,4,12);shock=p.bank_shock and t==3
        # macro/market changes use lagged sector outcomes, exogenous stress is common across arms.
        demand_gap=np.clip(self.sales/max(self.last_capacity,1)-1,-.4,.4)
        self.infl=float(np.clip(.65*self.infl+.35*.02+.06*demand_gap+(.035 if crisis else 0),-.02,.13))
        self.price*=1+self.infl;self.tech*=1.005
        policy_rate=.02+(p.rate_shock if t>=3 else 0)+(.01 if crisis else 0)
        self.rate=.65*self.rate+.35*(policy_rate+.02)
        ret=np.clip(.025+.12*demand_gap+.03*self.prev_imbalance+self.event_rng(7).normal(0,.12)-(.35 if crisis else 0),-.6,.6)
        self.share_price*=max(.15,(1+ret)*(1+self.infl))
        if shock:
            # external depositor withdraws outside the modeled bank; reserve and deposits decline equally.
            withdrawal=min(self.reserve,self.foreign,.8*self.reserve);self.reserve-=withdrawal;self.foreign-=withdrawal;self.foreign_cash+=withdrawal
            loss=.08*self.firmloan;self.fl*=.92;self.equity-=loss
        else:withdrawal=loss=0.
        recap=self.recap_bank();refi,refi_repay,returning,refi_interest=self.refinance_bank(policy_rate,shock)
        rent=7000*self.price*h['rent_factor']*(1+.15*kids)*np.where(h['displaced'],.70,1.)
        essential=(9000+3500*kids)*self.price;cost=rent+essential
        # benefit is only first annual period; later reduced assistance, no guarantee indefinitely.
        buffer=(h['cash']+.7*h['shares']*self.share_price)/np.maximum(cost+h['debt']*.10,1)*12
        # autonomy effect permitted to be positive, zero or negative. No direct policy-group label in transitions.
        hiring=np.clip(.47+.25*demand_gap-.16*crisis-.10*(self.cap_credit()<1)+p.job_effect*np.clip(buffer/6,0,2),.02,.92)
        quitprob=np.clip(p.quit_effect*np.clip((buffer-3)/9,0,1),0,.25)
        u=self.draw(8);old=h['job'].copy();quit=old&working&(u<quitprob)
        layprob=np.clip(.035-.10*demand_gap+.10*crisis,.01,.3)
        laid=old&working&(~quit)&(u<quitprob+layprob)
        h['job']=working&np.where(old,~(quit|laid),u<hiring)
        hire=(~old)&h['job'];h['duration']=np.where(h['job']|~working,0,h['duration']+1)
        h['wage']*=1+self.infl+.003;gross=h['wage']*h['skill']*h['job']
        # Actual firm-specific payroll and employer assignment. Hiring is constrained by firm liquidity.
        need_job=h['job'] & ((self.employer<0) | (~self.falive[np.maximum(self.employer,0)]))
        self.employer[need_job]=np.minimum(len(self.fc)-1,np.searchsorted(np.cumsum(self.market_weights()),self.draw(9)[need_job],side="right"))
        self.employer[~h['job']]=-1
        idx=np.maximum(self.employer,0)
        payroll=np.bincount(idx,weights=gross,minlength=len(self.fc))
        firmcredit=self.allocate_credit(np.maximum(0,payroll-self.fc)).sum()
        # No phantom paid salaries or additional borrowing beyond bank limit.
        # Firms cannot promise and count as paid wages that exceed their cash/credit.
        # Ration employment at full modeled annual wage rather than record fictitious paid jobs.
        original_payroll=payroll.sum()
        for i in np.flatnonzero(payroll>self.fc+1e-7):
            workers=np.flatnonzero(h['job']&(idx==i));workers=workers[np.argsort(self.draw(10)[workers],kind="stable")]
            rejected=workers[np.cumsum(gross[workers])>self.fc[i]+1e-7]
            h['job'][rejected]=False;h['duration'][rejected]=1;self.employer[rejected]=-1;gross[rejected]=0.
        hire=(~old)&h['job'];payroll=np.bincount(idx,weights=gross,minlength=len(self.fc));wage_shortfall=original_payroll-payroll.sum()
        self.fc-=payroll;self.fc=np.maximum(0,self.fc);h['cash']+=gross
        # Explicit fiscal adjustment in both control and reform, not a doctrine tax.
        taxrate=min(.60,p.base_labor_tax+(.12*np.clip((self.bonds/max(self.sales,1)-.5)/.9,0,1) if p.fiscal_rule else 0))
        tax=taxrate*gross;h['cash']-=tax;self.gov+=tax.sum()
        benefit=np.where(working&~h['job'],np.minimum(h['wage']*np.where(h['duration']<=1,p.benefit_first,p.benefit_later),18000*self.price),0.)
        pension=np.where(~working,14500*self.price,0.);family=900*self.price*kids
        due=benefit+pension+family;h['public_due']+=due
        total_due=h['public_due'].sum()+self.foreign_public_due
        paid=self.gov_pay(total_due);frac=min(1,paid/max(total_due,1e-12))
        h['cash']+=h['public_due']*frac;h['public_due']*=1-frac
        self.foreign+=self.foreign_public_due*frac;self.foreign_public_due*=1-frac
        self.gov_unpaid+=max(0,total_due-paid)
        # Only actually collected large-estate tax is available; no annual wealth levy.
        program=0.;authorized=0.;grant_primary=0.;grant_paid=reserve_paid=fund_paid=admin=grant_invested=0.
        if (p.reform if p.public_program is None else p.public_program):
            wealth=h['cash']+h['shares']*self.share_price-h['debt']-h['arrears']
            program=min(self.gov,dem['estate_tax']*p.estate_allocation);authorized=program
            admin=.03*program;self.gov_pay(admin);self.receive(admin,3);net=program-admin
            claim=np.where((h['age']>=18)&(h['age']<=30),np.maximum(0,p.grant*np.clip((50000-wealth/self.price)/40000,0,1)-h['used']),0.)*self.price
            grant=claim*min(1,net*p.capital_fraction/max(claim.sum(),1e-12));grant_paid=grant.sum();self.gov_pay(grant_paid);h['cash']+=grant;h['used']+=grant/self.price;before_issue=self.primary_issued;grant_invested=self.buy(grant,issue=True);grant_primary=self.primary_issued-before_issue
            eligible=(wealth<10000*self.price)&working;request=eligible*1200*self.price
            transfer=request*min(1,net*p.reserve_fraction/max(request.sum(),1e-12));reserve_paid=transfer.sum();self.gov_pay(reserve_paid);h['cash']+=transfer
            fund_paid=net*(1-p.capital_fraction-p.reserve_fraction);self.gov_pay(fund_paid);self.fund+=fund_paid
            program=admin+grant_paid+reserve_paid+fund_paid
            purchase=min(self.fund,self.foreignshares*self.share_price);self.fund-=purchase;self.foreign+=purchase;self.foreignshares-=purchase/self.share_price;self.fundshares+=purchase/self.share_price
        # interest paid only when cash available, no phantom interest revenue on distressed loans.
        intr=np.minimum(h['cash'],h['debt']*self.rate);h['cash']-=intr;self.equity+=intr.sum()
        rep=np.minimum(h['cash']*.15,h['debt']*.12);h['cash']-=rep;h['debt']-=rep
        # households liquidate risky assets before new borrowing for necessities.
        self.sell(np.maximum(0,cost-h['cash']))
        desired=np.minimum(np.maximum(0,cost-h['cash']),np.maximum(0,.40*h['wage']-h['debt']))
        credit=desired*min(1,self.cap_credit()/max(desired.sum(),1e-12));h['debt']+=credit;h['cash']+=credit
        rentpaid=np.minimum(rent,h['cash']);h['cash']-=rentpaid;self.receive(rentpaid.sum(),0);h['arrears']+=rent-rentpaid
        other=np.minimum(essential,h['cash']);h['cash']-=other;dom=.8*other.sum();self.receive(dom,1);self.foreign+=other.sum()-dom
        unmet=cost-rentpaid-other;h['missed']=np.where(unmet>1,h['missed']+1,0)
        arrearrep=np.minimum(h['arrears'],h['cash']*.25);h['cash']-=arrearrep;h['arrears']-=arrearrep;self.receive(arrearrep.sum(),0)
        eviction=(h['missed']>=2)&(h['arrears']>rent*.5)&~h['displaced'];h['displaced']|=eviction
        # eviction proxy and bankruptcy proxy: costs are explicitly stylized, not Belgian procedures.
        default=(h['missed']>=3)&(h['debt']>0);default_loss=h['debt'][default].sum();self.equity-=default_loss;h['debt'][default]=0.
        # after insolvency arrears written off as matching firm's rental receivable.
        arrear_loss=h['arrears'][default|eviction].sum();h['arrears'][default|eviction]=0.
        training=(self.draw(11)<.06)&working&(buffer>6)&(h['cash']>3000*self.price)
        trainingcost=training*500*self.price;h['cash']-=trainingcost;self.receive(trainingcost.sum(),3);h['skill']*=1+.015*training
        extra=np.minimum(h['cash']*.06,np.maximum(0,h['cash']-cost*.25));h['cash']-=extra;self.receive(.8*extra.sum(),1);self.foreign+=.2*extra.sum()
        voluntary=np.where(self.draw(12)<.1,h['shares']*self.share_price*.03,0);sold=self.sell(voluntary)
        self.buy(np.maximum(0,h['cash']-cost*.5)*.05)
        # govt purchases domestic output, exports paid by foreign depositors.
        public_due=2500*self.price*n;public=self.gov_pay(public_due);self.gov_unpaid+=public_due-public;self.procurement_canceled+=public_due-public;self.receive(public,3)
        export=min(self.foreign,5000*self.price*n*(.75 if crisis else 1));self.foreign-=export;self.receive(export,2)
        sales=rentpaid.sum()+dom+.8*extra.sum()+trainingcost.sum()+public+export+admin
        # Firms make investment decisions independently and compete for limited credit.
        capacity=self.plant*.48*self.tech*self.price
        fcap=self.fk*.48*self.tech*self.price
        fgap=np.clip(self.current_sales/np.maximum(fcap,1)-1,-.5,.5)
        desired=.055*self.fk*self.price*(1+fgap)*(1-min(.8,self.rate*4))*self.falive
        newloan=self.allocate_credit(np.maximum(0,desired-self.fc*.12)).sum()
        inv=np.minimum(desired,self.fc*.20);self.fc-=inv;self.foreign+=inv.sum();invest=inv.sum();self.fk=.96*self.fk+inv/self.price
        fi=np.minimum(self.fc,self.fl*self.rate);self.fc-=fi;self.equity+=fi.sum();finterest=fi.sum()
        rep=np.minimum(self.fc*.08,self.fl*.08);self.fc-=rep;self.fl-=rep
        profit=self.current_sales-payroll-fi-.04*self.fk*self.price-arrear_loss*self.market_weights(0)
        taxf=np.minimum(self.fc,.20*np.maximum(0,profit));self.fc-=taxf;self.gov+=taxf.sum()
        wc=np.zeros_like(self.fc);worker_contribution=0.
        if (p.reform if p.worker_program is None else p.worker_program):
            counts=np.bincount(idx,weights=h['job'],minlength=len(self.fc))
            wc=np.minimum(.1*np.maximum(0,profit-taxf-.05*self.fk*self.price),.15*np.maximum(0,self.fc-payroll*.10))*(counts>0)
            self.fc-=wc;worker_contribution=wc.sum()
            transfer=np.where(h['job'],wc[idx]/np.maximum(counts[idx],1),0.);h['cash']+=transfer;self.buy(transfer,issue=True)
        div=np.minimum(self.fc*.05,.20*np.maximum(0,profit-taxf-wc));self.fc-=div;dividend=div.sum()
        h['cash']+=dividend*h['shares']/self.units;self.fund+=dividend*self.fundshares/self.units;self.foreign+=dividend*self.foreignshares/self.units
        # Update prices and enter/exit. Pool shares absorb economic losses through subsequent price proxy;
        # company-specific equity rights and valuation are not yet modeled.
        self.fprice=np.clip(self.fprice*(1+.05*fgap),.65,1.6)
        fail=self.falive & (self.fc<.008*np.maximum(self.fk*self.price,1)) & (self.fl>self.fc+self.fk*self.price*.5)
        failed=int(fail.sum());firm_loss=0.;collateral_recovery=0.
        # Keep at least one firm per sector to avoid artificial missing goods markets.
        for sector in range(4):
            ii=np.flatnonzero(self.falive&(self.sector==sector))
            if len(ii) and np.all(fail[ii]):fail[ii[0]]=False
        failed=int(fail.sum())
        if failed:
            # Liquidation proceeds are paid by an external buyer, no fictitious recovery.
            recover=.35*self.fk[fail]*self.price
            recover*=min(1,self.foreign/max(recover.sum(),1e-12));collateral_recovery=recover.sum()
            self.foreign-=collateral_recovery;self.fc[fail]+=recover
            paid=np.minimum(self.fc[fail],self.fl[fail]);self.fc[fail]-=paid;self.fl[fail]-=paid
            # Remaining cash stays with the pool/other firms after liquidation; capital is written down.
            left=self.fc[fail].sum();self.fc[fail]=0.
            firm_loss=self.fl[fail].sum();self.equity-=firm_loss;self.fl[fail]=0.;self.fk[fail]=0.;self.falive[fail]=False
            self.grant_cash_to_firms(left); self.employer[np.isin(self.employer,np.flatnonzero(fail))]=-1
        # Entry funded by willing founders from liquid savings, no free capital creation.
        entrants=0
        for i in np.flatnonzero(~self.falive):
            if entrants>=2:break
            eligible=np.flatnonzero(working&(h['cash']>30000*self.price))
            fr=self.event_rng(1000+int(i))
            if len(eligible)==0 or fr.random()>.35:continue
            j=int(fr.choice(eligible));amount=10000*self.price
            h['cash'][j]-=amount;self.fc[i]=amount;self.falive[i]=True;self.fprice[i]=1.;self.fprod[i]=fr.uniform(.8,1.2)
            # The founder receives newly issued pool equity; this is not yet a privately controlled start-up.
            h['shares'][j]+=amount/self.share_price;self.units+=amount/self.share_price;self.fid[i]=self.next_fid;self.next_fid+=1;entrants+=1
            self.fk[i]=amount*.5/self.price;self.fc[i]-=amount*.5;self.foreign+=amount*.5
        self.market_entries+=entrants;self.market_exits+=failed
        self.fs=self.current_sales.copy()
        hh=[];largest=[]
        for sector in range(4):
            vv=self.fs[self.sector==sector];vv=vv/max(vv.sum(),1e-12);hh.append(float((vv**2).sum()*10000));largest.append(float(vv.max(initial=0)))
        # pay a share of actually received public-fund dividends to residents.
        fund_distribution=min(self.fund,.30*dividend*self.fundshares/self.units);self.fund-=fund_distribution;h['cash']+=fund_distribution/n
        # pay govt bond interest, finance actual shortage, not an imposed zero debt.
        gint=self.bonds*policy_rate+self.gov_arrears;paidint=self.gov_pay(gint);self.gov_arrears=gint-paidint;self.equity+=paidint
        # repay govt bonds using spare government deposits.
        repay=min(self.bonds,max(0,self.gov-500*self.price*n));self.gov-=repay;self.bonds-=repay
        # banking interest margin retained except a capped payout to households.
        bd=min(max(0,self.equity-.18*self.loans()),.02*max(0,self.equity));self.equity-=bd;h['cash']+=bd*(1-self.bank_foreign_fraction)/n;self.foreign+=bd*self.bank_foreign_fraction
        self.prev_imbalance=float(np.clip((self.buy_requested-self.sell_requested-self.primary_issued)/max(self.units*self.share_price,1),-1,1));self.last_capacity=capacity;self.sales=sales;self.last_profit=profit.sum()
        err=self.check();wealth=(h['cash']+h['shares']*self.share_price-h['debt']-h['arrears'])/self.price
        # no benefit double counting, conservative zero post-job income for six-month measure.
        months=12*np.maximum(0,h['cash']+.7*h['shares']*self.share_price)/(cost+h['debt']*.1)
        top_n=max(1,int(.1*n));top=np.sort(wealth)[-top_n:].sum()/wealth.sum() if wealth.sum()>0 else float('nan')
        row=dict(year=t,real_procurement_canceled=(public_due-public)/self.price,adults=n,children=int(kids.sum()),retired=int((~working).sum()),**dem,
                 real_domestic_sales=sales/self.price,real_sales_per_adult=sales/self.price/n,inflation=self.infl,
                 unemployment_proxy=(working&~h['job']).sum()/max(1,working.sum()),real_wage_employed=gross.sum()/max(1,h['job'].sum())/self.price,
                 hired=int(hire.sum()),voluntary_quits=int(quit.sum()),training=int(training.sum()),median_net_financial_wealth=float(np.median(wealth)),
                 six_month_autonomy=float(np.mean(months>=6)),top10_net_wealth_share=top,household_debt=h['debt'].sum()/self.price,
                 rent_arrears=h['arrears'].sum()/self.price,evictions_proxy=int(eviction.sum()),defaults=int(default.sum()),unmet=unmet.sum()/self.price,
                 bank_credit=(credit.sum()+firmcredit+newloan)/self.price,
                 real_private_bank_recap=recap/self.price,real_refinance=refi/self.price,real_refinance_repaid=refi_repay/self.price,real_returned_deposits=returning/self.price,real_refinance_interest=refi_interest/self.price,real_cb_funding=self.funding/self.price,real_unpaid_public=self.gov_unpaid/self.price,real_social_arrears=(h['public_due'].sum()+self.foreign_public_due)/self.price,real_total_public_obligations=(self.bonds+self.gov_arrears+h['public_due'].sum()+self.foreign_public_due)/self.price,real_bond_interest_arrears=self.gov_arrears/self.price,
                 real_primary_issued=self.primary_issued/self.price,real_domestic_matched=self.domestic_matched/self.price,real_buy_requested=self.buy_requested/self.price,real_sell_requested=self.sell_requested/self.price,real_grant_primary=grant_primary/self.price,real_estate_tax=dem['estate_tax']/self.price,real_program_authorized=authorized/self.price,active_firms=int(self.falive.sum()),firm_entries=entrants,firm_exits=failed,real_firm_writeoff=firm_loss/self.price,real_collateral_recovery=collateral_recovery/self.price,mean_sector_hhi=float(np.mean(hh)),max_sector_hhi=max(hh),max_sector_firm_share=max(largest),
                 median_cash=float(np.median(h['cash']/self.price)),median_shares=float(np.median(h['shares']*self.share_price/self.price)),median_debt=float(np.median(h['debt']/self.price)),labor_tax_rate=taxrate,bank_equity=self.equity/self.price,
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
    cases={'control':Params(),'reform':Params(reform=True),
           'bank_only':Params(bank_shock=True),'bank_no_refi':Params(bank_shock=True,refinance=False,private_recap=False),
           'crisis_control':Params(recession=True,bank_shock=True,rate_shock=.02,tax_erosion=.25),
           'crisis_reform':Params(reform=True,recession=True,bank_shock=True,rate_shock=.02,tax_erosion=.25),
           'uncapped_debt':Params(fiscal_rule=False),'no_primary':Params(reform=True,allow_issue=False),
           'estate_sensitivity':Params(reform=True,estate_tail=True),
           'estate_no_primary':Params(reform=True,estate_tail=True,allow_issue=False),
           'estate_control':Params(estate_tail=True),
           'estate_scarcity':Params(reform=True,estate_tail=True,foreign_supply=0.),
           'estate_scarcity_no_issue':Params(reform=True,estate_tail=True,foreign_supply=0.,allow_issue=False),
           'fiscal_adjustment':Params(base_labor_tax=.35),
           'bank_refi_only':Params(bank_shock=True,private_recap=False),
           'few_firms':Params(firm_count=8,reform=True),'loose_underwriting':Params(underwriting=False,bank_shock=True)}
    rows=[dict(case=k,**r) for k,p in cases.items() for r in Economy(p).run()]
    out.mkdir(parents=True,exist_ok=True)
    with (out/'results.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/'parameters.json').write_text(json.dumps({k:asdict(p) for k,p in cases.items()},indent=2))
    for r in rows:
        if r['year'] in (3,30):print(r['case'],r['year'],*[round(r[k],4) for k in ('unemployment_proxy','six_month_autonomy','median_net_financial_wealth','bank_credit','real_public_debt','bank_balance_error')])
    return rows
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=Path(__file__).parent);args=a.parse_args();run_cases(args.out)
