from pathlib import Path
p=Path(__file__).parent/'market_model.py';s=p.read_text()
s=s.replace('    estate_tail: bool=False','    estate_tail: bool=False\n    foreign_supply: float=1.0')
s=s.replace("'estate_allocation','base_labor_tax'", "'estate_allocation','base_labor_tax','foreign_supply'")
s=s.replace("h['public_due']=np.zeros(n)","h['public_due']=np.zeros(n);h['sell_order']=np.zeros(n)")
s=s.replace('self.foreignshares=20000*n;', 'self.foreignshares=20000*n*p.foreign_supply;')
s=s.replace('self.gov_arrears=0.;self.foreign_public_due=0.;','self.gov_arrears=0.;self.foreign_public_due=0.;self.prev_imbalance=0.;')
a=s.index('    def sell(self,desired):'); b=s.index('    def append(self,ages,children=None):',a)
s=s[:a]+'''    def sell(self,desired):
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
        sold=offer*(domestic/max(offer.sum()*self.share_price,1e-12));h['shares']-=sold;h['sell_order']-=sold;h['cash']+=sold*self.share_price
        remaining=requested-domestic
        primary=min(remaining*.35,self.issue_left) if issue and self.p.allow_issue else 0.
        secondary=min(max(0,remaining-primary),self.foreignshares*self.share_price)
        amount=domestic+primary+secondary;val*=amount/requested
        h['cash']-=val;h['shares']+=val/self.share_price;self.foreign+=secondary;self.foreignshares-=secondary/self.share_price
        self.units+=primary/self.share_price;self.issue_left-=primary
        self.primary_issued+=primary;self.domestic_matched+=domestic;self.grant_cash_to_firms(primary)
        return amount
''' + s[b:]
s=s.replace('public_due=np.zeros(m))','public_due=np.zeros(m),sell_order=np.zeros(m))')
s=s.replace('self.current_sales=np.zeros_like(self.fc);self.primary_issued=0.;self.issue_left=',"self.current_sales=np.zeros_like(self.fc);self.primary_issued=0.;self.buy_requested=0.;self.sell_requested=0.;self.domestic_matched=0.;h['sell_order'].fill(0.);self.issue_left=")
s=s.replace('ret=np.clip(.025+.12*demand_gap+r.normal(0,.12)-(.35 if crisis else 0),-.6,.6)','ret=np.clip(.025+.12*demand_gap+.03*self.prev_imbalance+r.normal(0,.12)-(.35 if crisis else 0),-.6,.6)')
s=s.replace('self.last_capacity=capacity;self.sales=sales;', 'self.prev_imbalance=float(np.clip((self.buy_requested-self.sell_requested-self.primary_issued)/max(self.units*self.share_price,1),-1,1));self.last_capacity=capacity;self.sales=sales;')
s=s.replace('real_primary_issued=self.primary_issued/self.price,','real_primary_issued=self.primary_issued/self.price,real_domestic_matched=self.domestic_matched/self.price,real_buy_requested=self.buy_requested/self.price,real_sell_requested=self.sell_requested/self.price,')
s=s.replace("'estate_control':Params(estate_tail=True),", "'estate_control':Params(estate_tail=True),\n           'estate_scarcity':Params(reform=True,estate_tail=True,foreign_supply=0.),\n           'estate_scarcity_no_issue':Params(reform=True,estate_tail=True,foreign_supply=0.,allow_issue=False),")
# Fix potential sell floating-point noise and ensure estate orders that leave cannot become sale orders of heirs.
s=s.replace("h['sell_order']-=sold;h['cash']+=sold*self.share_price", "h['sell_order']=np.maximum(0,h['sell_order']-sold);h['cash']+=sold*self.share_price")
s=s.replace("for k in ('cash','debt','shares','arrears','used','kids')", "for k in ('cash','debt','shares','arrears','used','kids','public_due','sell_order')")
p.write_text(s)
