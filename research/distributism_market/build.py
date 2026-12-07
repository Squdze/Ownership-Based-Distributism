from pathlib import Path
p=Path(__file__).parent
s=(p/'legacy.py').read_text()
s=s.replace('"""Synthetic coupled economy, NOT calibrated Belgium or a complete SFC model.', '"""Synthetic coupled economy with credit recovery and multiple firms, NOT calibrated Belgium or a complete SFC model.')
s=s.replace('One aggregate domestic firm, bank, government, public fund and foreign sector.', 'Independent domestic firms in four stylized sectors; one bank, public fund and foreign sector. Equity holdings are diversified pool units, not company-specific votes.')
s=s.replace('    levy: float=.006','    estate_threshold: float=1000000.\n    estate_rate: float=.20\n    estate_allocation: float=.50\n    refinance: bool=True\n    fiscal_rule: bool=True\n    firm_count: int=40\n    allow_issue: bool=True')
s=s.replace("'tax_erosion','capital_fraction','reserve_fraction','benefit_first','benefit_later'", "'tax_erosion','capital_fraction','reserve_fraction','benefit_first','benefit_later','estate_rate','estate_allocation'")
s=s.replace('min(self.levy,self.grant,self.rate_shock)<0','min(self.estate_threshold,self.grant,self.rate_shock)<0 or self.firm_count<4')
s=s.replace('self.rows=[];self.check()', '''self.rows=[]
        m=p.firm_count; self.sector=np.arange(m)%4; self.firm_rng=np.random.default_rng(p.seed+900000)
        size=self.firm_rng.lognormal(0,.65,m);size/=size.sum()
        self.fc=size*self.firm;self.fl=size*self.firmloan;self.fk=size*self.plant
        self.fs=size*self.sales; self.fprod=self.firm_rng.uniform(.8,1.2,m);self.fprice=np.ones(m)
        self.fid=np.arange(m); self.next_fid=m; self.falive=np.ones(m,bool);self.employer=np.full(n,-1,int)
        self.cb_claim=self.funding;self.cb_other=self.reserve-self.funding;self.cb_income=0.
        self.gov_arrears=0.; self.market_entries=0;self.market_exits=0;self.check()''')
s=s.replace('self.h[\'cash\'].sum()+self.firm+self.gov+self.fund+self.foreign','self.h[\'cash\'].sum()+self.firm+self.gov+self.fund+self.foreign')
# change balances properties, no aggregate writes except initial and explicit replacements
s=s.replace('    def deposits(self):', '''    @property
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
        v=needs*min(1,self.cap_credit()/max(needs.sum(),1e-12));self.fl+=v;self.fc+=v
        return v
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
    def deposits(self):''')
s=s.replace("        return err\n    def gov_pay(self,x):\n        x=float(x);short=max(0,x-self.gov);self.bonds+=short;self.gov+=short;self.gov-=x",'''        if hasattr(self,'cb_claim'):
            assert abs(self.cb_claim-self.funding)<tol
            assert abs(self.cb_claim+self.cb_other-self.reserve-self.foreign_cash-self.cb_income)<tol
            assert min(self.fc.min(),self.fl.min(),self.fk.min())>=-1e-5
        return err
    def gov_pay(self,x):
        x=float(x);short=max(0,x-self.gov)
        if self.p.fiscal_rule:short=min(short,self.issuance_left)
        self.bonds+=short;self.gov+=short
        self.issuance_left=max(0,self.issuance_left-short)
        paid=min(x,self.gov);self.gov-=paid
        return paid''')
s=s.replace('    def buy(self,desired):','    def buy(self,desired,issue=False):')
s=s.replace('        if units>self.foreignshares:val*=self.foreignshares/units;units=self.foreignshares\n        h[\'cash\']-=val;h[\'shares\']+=val/self.share_price;self.foreign+=val.sum();self.foreignshares-=units\n        return val.sum()', '''        primary=0.
        if issue and self.p.allow_issue:
            # Subscription to diversified new pool units, bounded by firm investment demand.
            primary=min(val.sum()*.35,self.issue_left)
        secondary=min(max(0,val.sum()-primary),self.foreignshares*self.share_price)
        amount=primary+secondary
        if val.sum()>0:val*=amount/val.sum()
        h['cash']-=val;h['shares']+=val/self.share_price;self.foreign+=secondary;self.foreignshares-=secondary/self.share_price
        self.units+=primary/self.share_price;self.issue_left-=primary
        self.primary_issued+=primary; self.grant_cash_to_firms(primary)
        return amount''')
s=s.replace("        for k in h:h[k]=np.concatenate((h[k],v[k]),axis=0)","        for k in h:h[k]=np.concatenate((h[k],v[k]),axis=0)\n        self.employer=np.append(self.employer,np.full(m,-1,int))")
s=s.replace("self.firm+=rentpay.sum()","self.receive(rentpay.sum(),0)")
s=s.replace("tax=min(h['cash'][i],.10*max(0,estate-50000*self.price))", "tax=min(h['cash'][i],self.p.estate_rate*(1-self.p.tax_erosion)*max(0,estate-self.p.estate_threshold*self.price))")
s=s.replace("        for k in list(h):h[k]=h[k][~leaving]", "        for k in list(h):h[k]=h[k][~leaving]\n        self.employer=self.employer[~leaving]")
s=s.replace('        dem=self.demography(r);', '''        self.current_sales=np.zeros_like(self.fc);self.primary_issued=0.;self.issue_left=.025*self.plant*self.price
        # Fiscal limit is expressed relative to previous turnover, not GDP; not a legal debt rule.
        debt_space=max(0,1.4*self.sales-self.bonds)
        self.issuance_left=min(.035*self.sales,debt_space) if p.fiscal_rule else float('inf')
        self.gov_unpaid=0.
        dem=self.demography(r);''')
s=s.replace('loss=.08*self.firmloan;self.firmloan-=loss;self.equity-=loss','loss=.08*self.firmloan;self.fl*=.92;self.equity-=loss')
s=s.replace('        else:withdrawal=loss=0.\n        rent=', '''        else:withdrawal=loss=0.
        refi,refi_repay,returning,refi_interest=self.refinance_bank(policy_rate,shock)
        rent=''')
a=s.index('        # firm working capital credit');b=s.index('        # reform levy',a)
s=s[:a]+'''        # Actual firm-specific payroll and employer assignment. Hiring is constrained by firm liquidity.
        need_job=h['job'] & ((self.employer<0) | (~self.falive[np.maximum(self.employer,0)]))
        self.employer[need_job]=r.choice(len(self.fc),size=int(need_job.sum()),p=self.market_weights())
        self.employer[~h['job']]=-1
        idx=np.maximum(self.employer,0)
        payroll=np.bincount(idx,weights=gross,minlength=len(self.fc))
        firmcredit=self.allocate_credit(np.maximum(0,payroll-self.fc)).sum()
        # No phantom paid salaries or additional borrowing beyond bank limit.
        ratio=np.minimum(1,self.fc/np.maximum(payroll,1e-12));wage_shortfall=float((payroll*(1-ratio)).sum())
        gross*=ratio[idx];payroll=np.bincount(idx,weights=gross,minlength=len(self.fc));self.fc-=payroll;h['cash']+=gross
        # Explicit fiscal adjustment in both control and reform, not a doctrine tax.
        taxrate=.22+(.12*np.clip((self.bonds/max(self.sales,1)-.5)/.9,0,1) if p.fiscal_rule else 0)
        tax=taxrate*gross;h['cash']-=tax;self.gov+=tax.sum()
        benefit=np.where(working&~h['job'],np.minimum(h['wage']*np.where(h['duration']<=1,p.benefit_first,p.benefit_later),18000*self.price),0.)
        pension=np.where(~working,14500*self.price,0.);family=900*self.price*kids
        due=(benefit+pension+family);paid=self.gov_pay(due.sum());h['cash']+=due*min(1,paid/max(due.sum(),1e-12));self.gov_unpaid+=due.sum()-paid
''' +s[b:]
a=s.index('        # reform levy'); b=s.index('            claim=',a)
s=s[:a]+'''        # Only actually collected large-estate tax is available; no annual wealth levy.
        program=0.;grant_paid=reserve_paid=fund_paid=admin=grant_invested=0.
        if p.reform:
            wealth=h['cash']+h['shares']*self.share_price-h['debt']-h['arrears']
            program=min(self.gov,dem['estate_tax']*p.estate_allocation)
            admin=.03*program;self.gov_pay(admin);self.receive(admin,3);net=program-admin
''' +s[b:]
s=s.replace('grant_invested=self.buy(grant)','grant_invested=self.buy(grant,issue=True)')
s=s.replace('self.firm+=rentpaid.sum()','self.receive(rentpaid.sum(),0)').replace('self.firm+=dom','self.receive(dom,1)').replace('self.firm+=arrearrep.sum()','self.receive(arrearrep.sum(),0)').replace('self.firm+=trainingcost.sum()','self.receive(trainingcost.sum(),3)').replace('self.firm+=.8*extra.sum()','self.receive(.8*extra.sum(),1)')
s=s.replace('public=2500*self.price*n;self.gov_pay(public);self.firm+=public','public_due=2500*self.price*n;public=self.gov_pay(public_due);self.gov_unpaid+=public_due-public;self.receive(public,3)')
s=s.replace('self.foreign-=export;self.firm+=export','self.foreign-=export;self.receive(export,2)')
a=s.index('        # private firm capex');b=s.index('        # pay a share',a)
s=s[:a]+'''        # Firms make investment decisions independently and compete for limited credit.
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
        if p.reform:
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
        failed=int(fail.sum());firm_loss=0.
        # Keep at least one firm per sector to avoid artificial missing goods markets.
        for sector in range(4):
            ii=np.flatnonzero(self.falive&(self.sector==sector))
            if len(ii) and np.all(fail[ii]):fail[ii[0]]=False
        failed=int(fail.sum())
        if failed:
            paid=np.minimum(self.fc[fail],self.fl[fail]);self.fc[fail]-=paid;self.fl[fail]-=paid
            # Remaining cash stays with the pool/other firms after liquidation; capital is written down.
            left=self.fc[fail].sum();self.fc[fail]=0.;self.fl[fail]=0. if False else self.fl[fail]
            firm_loss=self.fl[fail].sum();self.equity-=firm_loss;self.fl[fail]=0.;self.fk[fail]=0.;self.falive[fail]=False
            self.grant_cash_to_firms(left); self.employer[np.isin(self.employer,np.flatnonzero(fail))]=-1
        # Entry funded by willing founders from liquid savings, no free capital creation.
        entrants=0
        for i in np.flatnonzero(~self.falive):
            if entrants>=2:break
            eligible=np.flatnonzero(working&(h['cash']>30000*self.price))
            if len(eligible)==0 or r.random()>.35:continue
            j=int(r.choice(eligible));amount=10000*self.price
            h['cash'][j]-=amount;self.fc[i]=amount;self.falive[i]=True;self.fprice[i]=1.;self.fprod[i]=r.uniform(.8,1.2)
            # The founder receives newly issued pool equity; this is not yet a privately controlled start-up.
            h['shares'][j]+=amount/self.share_price;self.units+=amount/self.share_price;self.fid[i]=self.next_fid;self.next_fid+=1;entrants+=1
            self.fk[i]=amount*.5/self.price;self.fc[i]-=amount*.5;self.foreign+=amount*.5
        self.market_entries+=entrants;self.market_exits+=failed
        self.fs=self.current_sales.copy()
        hh=[];largest=[]
        for sector in range(4):
            vv=self.fs[self.sector==sector];vv=vv/max(vv.sum(),1e-12);hh.append(float((vv**2).sum()*10000));largest.append(float(vv.max(initial=0)))
''' +s[b:]
s=s.replace('gint=self.bonds*policy_rate;self.gov_pay(gint);self.equity+=gint','gint=self.bonds*policy_rate+self.gov_arrears;paidint=self.gov_pay(gint);self.gov_arrears=gint-paidint;self.equity+=paidint')
s=s.replace('bank_credit=(credit.sum()+firmcredit+newloan)/self.price,','bank_credit=(credit.sum()+firmcredit+newloan)/self.price,\n                 real_refinance=refi/self.price,real_refinance_repaid=refi_repay/self.price,real_returned_deposits=returning/self.price,real_refinance_interest=refi_interest/self.price,real_cb_funding=self.funding/self.price,real_unpaid_public=self.gov_unpaid/self.price,real_bond_interest_arrears=self.gov_arrears/self.price,\n                 real_primary_issued=self.primary_issued/self.price,active_firms=int(self.falive.sum()),firm_entries=entrants,firm_exits=failed,real_firm_writeoff=firm_loss/self.price,mean_sector_hhi=float(np.mean(hh)),max_sector_hhi=max(hh),max_sector_firm_share=max(largest),\n                 median_cash=float(np.median(h[\'cash\']/self.price)),median_shares=float(np.median(h[\'shares\']*self.share_price/self.price)),median_debt=float(np.median(h[\'debt\']/self.price)),labor_tax_rate=taxrate,')
s=s.replace('self.last_profit=profit','self.last_profit=profit.sum()')
# remove extraneous line and implement proportional firm profit already
s=s.replace('self.fl[fail]=0. if False else self.fl[fail]','self.fl[fail]=self.fl[fail]')
# Initial current_sales for demography etc only at step; central bank check shock has external cash tracking.
# fund contributions when no grants requested are assigned to fund under old rule; instead no reallocation beyond chosen cap. fix program spend vs authorized.
s=s.replace('fund_paid=max(0,net-grant_paid-reserve_paid);self.gov_pay(fund_paid);self.fund+=fund_paid','fund_paid=net*(1-p.capital_fraction-p.reserve_fraction);self.gov_pay(fund_paid);self.fund+=fund_paid\n            program=admin+grant_paid+reserve_paid+fund_paid')
# new cases
start=s.index("    cases={'control':")
end=s.index('    rows=',start)
s=s[:start]+'''    cases={'control':Params(),'reform':Params(reform=True),
           'bank_only':Params(bank_shock=True),'bank_no_refi':Params(bank_shock=True,refinance=False),
           'crisis_control':Params(recession=True,bank_shock=True,rate_shock=.02),
           'crisis_reform':Params(reform=True,recession=True,bank_shock=True,rate_shock=.02,tax_erosion=.25),
           'uncapped_debt':Params(fiscal_rule=False),'no_primary':Params(reform=True,allow_issue=False),
           'estate_sensitivity':Params(reform=True,estate_threshold=100000.),
           'few_firms':Params(firm_count=8,reform=True)}
''' +s[end:]
(p/'market_model.py').write_text(s)
