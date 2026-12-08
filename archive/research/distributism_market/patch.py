from pathlib import Path
p=Path(__file__).parent/'market_model.py';s=p.read_text()
s=s.replace('    allow_issue: bool=True','    allow_issue: bool=True\n    private_recap: bool=True\n    base_labor_tax: float=.22\n    estate_tail: bool=False')
s=s.replace("'estate_rate','estate_allocation'", "'estate_rate','estate_allocation','base_labor_tax'")
s=s.replace('h=self.h; h[\'job\'] &= h[\'age\']<65', '''h=self.h; h['job'] &= h['age']<65
        h['public_due']=np.zeros(n)
        if p.estate_tail:
            # Artificial sensitivity test, not an estimate of Belgian wealth distribution.
            ii=np.flatnonzero(h['age']>=70)[:max(1,n//200)]
            h['cash'][ii]+=1250000.;h['shares'][ii]+=750000.''')
s=s.replace('self.gov_arrears=0.; self.market_entries', 'self.gov_arrears=0.;self.foreign_public_due=0.;self.bank_foreign_fraction=0.; self.market_entries')
s=s.replace('if self.p.fiscal_rule:short=min(short,self.issuance_left)', 'if self.p.fiscal_rule:short=min(short,self.issuance_left,max(0,self.reserve/self.p.liquid_target-self.deposits()))')
s=s.replace('    def refinance_bank(self,policy_rate,shock):', '''    def recap_bank(self):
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
    def refinance_bank(self,policy_rate,shock):''')
s=s.replace('rent_factor=np.ones(m),kids=np.zeros((m,18),int))','rent_factor=np.ones(m),kids=np.zeros((m,18),int),public_due=np.zeros(m))')
s=s.replace("h['kids'][j]+=h['kids'][i]", "h['public_due'][j]+=h['public_due'][i]\n            h['kids'][j]+=h['kids'][i]")
s=s.replace("self.foreign+=h['cash'][emig].sum()", "self.foreign_public_due+=h['public_due'][emig].sum()\n        self.foreign+=h['cash'][emig].sum()")
s=s.replace('refi,refi_repay,returning,refi_interest=self.refinance_bank(policy_rate,shock)', 'recap=self.recap_bank();refi,refi_repay,returning,refi_interest=self.refinance_bank(policy_rate,shock)')
s=s.replace('        ratio=np.minimum(1,self.fc/np.maximum(payroll,1e-12));wage_shortfall=float((payroll*(1-ratio)).sum())\n        gross*=ratio[idx];payroll=np.bincount(idx,weights=gross,minlength=len(self.fc));self.fc-=payroll;h[\'cash\']+=gross', '''        # Firms cannot promise and count as paid wages that exceed their cash/credit.
        # Ration employment at full modeled annual wage rather than record fictitious paid jobs.
        original_payroll=payroll.sum()
        for i in np.flatnonzero(payroll>self.fc+1e-7):
            workers=np.flatnonzero(h['job']&(idx==i));workers=r.permutation(workers)
            rejected=workers[np.cumsum(gross[workers])>self.fc[i]+1e-7]
            h['job'][rejected]=False;h['duration'][rejected]=1;self.employer[rejected]=-1;gross[rejected]=0.
        hire=(~old)&h['job'];payroll=np.bincount(idx,weights=gross,minlength=len(self.fc));wage_shortfall=original_payroll-payroll.sum()
        self.fc-=payroll;self.fc=np.maximum(0,self.fc);h['cash']+=gross''')
s=s.replace('taxrate=.22+(.12*np.clip', 'taxrate=min(.60,p.base_labor_tax+(.12*np.clip').replace("/ .9,0,1)","/ .9,0,1)")
s=s.replace('-.5)/.9,0,1) if p.fiscal_rule else 0)\n', '-.5)/.9,0,1) if p.fiscal_rule else 0))\n')
s=s.replace('due=(benefit+pension+family);paid=self.gov_pay(due.sum());h[\'cash\']+=due*min(1,paid/max(due.sum(),1e-12));self.gov_unpaid+=due.sum()-paid', '''due=benefit+pension+family;h['public_due']+=due
        total_due=h['public_due'].sum()+self.foreign_public_due
        paid=self.gov_pay(total_due);frac=min(1,paid/max(total_due,1e-12))
        h['cash']+=h['public_due']*frac;h['public_due']*=1-frac
        self.foreign+=self.foreign_public_due*frac;self.foreign_public_due*=1-frac
        self.gov_unpaid+=max(0,total_due-paid)''')
s=s.replace('program=0.;grant_paid=reserve_paid=fund_paid=admin=grant_invested=0.', 'program=0.;authorized=0.;grant_primary=0.;grant_paid=reserve_paid=fund_paid=admin=grant_invested=0.')
s=s.replace('program=min(self.gov,dem[\'estate_tax\']*p.estate_allocation)', 'program=min(self.gov,dem[\'estate_tax\']*p.estate_allocation);authorized=program')
s=s.replace('grant_invested=self.buy(grant,issue=True)', 'before_issue=self.primary_issued;grant_invested=self.buy(grant,issue=True);grant_primary=self.primary_issued-before_issue')
s=s.replace('self.fc[fail]=0.;self.fl[fail]=self.fl[fail]', 'self.fc[fail]=0.')
s=s.replace('bd=min(max(0,self.equity-.18*self.loans()),.02*max(0,self.equity));self.equity-=bd;h[\'cash\']+=bd/n', "bd=min(max(0,self.equity-.18*self.loans()),.02*max(0,self.equity));self.equity-=bd;h['cash']+=bd*(1-self.bank_foreign_fraction)/n;self.foreign+=bd*self.bank_foreign_fraction")
s=s.replace('real_refinance=refi/self.price,','real_private_bank_recap=recap/self.price,real_refinance=refi/self.price,')
s=s.replace('real_unpaid_public=self.gov_unpaid/self.price,','real_unpaid_public=self.gov_unpaid/self.price,real_social_arrears=(h[\'public_due\'].sum()+self.foreign_public_due)/self.price,real_total_public_obligations=(self.bonds+self.gov_arrears+h[\'public_due\'].sum()+self.foreign_public_due)/self.price,')
s=s.replace('real_primary_issued=self.primary_issued/self.price,','real_primary_issued=self.primary_issued/self.price,real_grant_primary=grant_primary/self.price,real_estate_tax=dem[\'estate_tax\']/self.price,real_program_authorized=authorized/self.price,')
s=s.replace("'bank_no_refi':Params(bank_shock=True,refinance=False)","'bank_no_refi':Params(bank_shock=True,refinance=False,private_recap=False)")
s=s.replace("'crisis_control':Params(recession=True,bank_shock=True,rate_shock=.02)","'crisis_control':Params(recession=True,bank_shock=True,rate_shock=.02,tax_erosion=.25)")
s=s.replace("'estate_sensitivity':Params(reform=True,estate_threshold=100000.),", "'estate_sensitivity':Params(reform=True,estate_tail=True),\n           'estate_no_primary':Params(reform=True,estate_tail=True,allow_issue=False),\n           'estate_control':Params(estate_tail=True),\n           'fiscal_adjustment':Params(base_labor_tax=.35),\n           'bank_refi_only':Params(bank_shock=True,private_recap=False),")
# Fix alignment of shock comparator to allow a baseline with neither refinancing nor recap.
s=s.replace("for r in rows:\n", "for r in rows:\n")
p.write_text(s)
