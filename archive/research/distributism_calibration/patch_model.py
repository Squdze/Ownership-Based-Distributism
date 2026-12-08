from pathlib import Path
p=Path(__file__).with_name('policy_model.py');s=p.read_text()
s=s.replace('    reform: bool=False','    reform: bool=False\n    public_program: bool | None=None\n    worker_program: bool | None=None')
s=s.replace('class Economy:\n','''def agent_uniform(ids,seed,year,event):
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
''')
s=s.replace("h=self.h; h['job']", "h=self.h; h['id']=np.arange(n,dtype=np.int64); self.next_id=n; self.year=0; self.procurement_canceled=0.; h['job']",1)
s=s.replace("v=dict(age=ages,cash=", "v=dict(id=np.arange(self.next_id,self.next_id+m,dtype=np.int64),age=ages,cash=")
s=s.replace('        for k in h:h[k]=np.concatenate','        self.next_id+=m\n        for k in h:h[k]=np.concatenate')
s=s.replace('death=r.random(n)<','death=self.draw(1)<').replace('emig=(r.random(n)<','emig=(self.draw(2)<').replace('birth=(r.random(n)<','birth=(self.draw(3)<')
s=s.replace('j=int(r.choice(survivors));estate=',"j=int(survivors[min(len(survivors)-1,int(agent_uniform([h['id'][i]],self.p.seed,self.year,4)[0]*len(survivors)))]);estate=")
s=s.replace('immigration=int(r.poisson(.007*n));self.append(np.full(adult_children,18));self.append(r.integers(20,46,immigration))','immigration=int(self.event_rng(5).poisson(.007*n));self.append(np.full(adult_children,18));self.append(self.event_rng(6).integers(20,46,immigration))')
s=s.replace('p=self.p;h=self.h;r=np.random.default_rng(p.seed+1000*t)','p=self.p;h=self.h;self.year=t;r=self.event_rng(100)')
s=s.replace('r.normal(0,.12)','self.event_rng(7).normal(0,.12)')
s=s.replace('u=r.random(n);old=', 'u=self.draw(8);old=')
s=s.replace('self.employer[need_job]=r.choice(len(self.fc),size=int(need_job.sum()),p=self.market_weights())','self.employer[need_job]=np.minimum(len(self.fc)-1,np.searchsorted(np.cumsum(self.market_weights()),self.draw(9)[need_job],side="right"))')
s=s.replace('workers=r.permutation(workers)','workers=workers[np.argsort(self.draw(10)[workers],kind="stable")]')
s=s.replace('training=(r.random(n)<','training=(self.draw(11)<').replace('voluntary=np.where(r.random(n)<','voluntary=np.where(self.draw(12)<')
s=s.replace('if p.reform:', 'if (p.reform if p.public_program is None else p.public_program):',1)
s=s.replace('if p.reform:', 'if (p.reform if p.worker_program is None else p.worker_program):',1)
s=s.replace('if len(eligible)==0 or r.random()>.35:continue','fr=self.event_rng(1000+int(i))\n            if len(eligible)==0 or fr.random()>.35:continue')
s=s.replace('j=int(r.choice(eligible));amount=','j=int(fr.choice(eligible));amount=').replace('self.fprod[i]=r.uniform(.8,1.2)','self.fprod[i]=fr.uniform(.8,1.2)')
s=s.replace('self.gov_unpaid+=public_due-public;self.receive(public,3)','self.gov_unpaid+=public_due-public;self.procurement_canceled+=public_due-public;self.receive(public,3)')
s=s.replace('row=dict(year=t,adults=n','row=dict(year=t,real_procurement_canceled=(public_due-public)/self.price,adults=n')
# Correct individual cumulative limit: entitlement at current means test minus prior transfers, not fresh full claim each year.
s=s.replace('np.maximum(0,np.minimum(p.grant-h[\'used\'],p.grant*np.clip((50000-wealth/self.price)/40000,0,1)))','np.maximum(0,p.grant*np.clip((50000-wealth/self.price)/40000,0,1)-h[\'used\'])')
p.write_text(s)
