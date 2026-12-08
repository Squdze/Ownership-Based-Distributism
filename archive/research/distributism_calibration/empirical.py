"""Aggregate public anchors, not Belgian microdata or a national forecast."""
import numpy as np,csv
from pathlib import Path
OUT=Path(__file__).parent
N=5225771; TOTAL=3.145e12; P90=1.16e6; SHARES=np.array([.077,.379,.544]); FRACTIONS=np.array([.5,.4,.1]); MEANS=TOTAL*SHARES/(N*FRACTIONS)
def write(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def population(tail,n=20000):
    assert n%10==0
    sizes=[n//2,4*n//10,n//10]; p=[(np.arange(k)+.5)/k for k in sizes]
    def bounded(u,lo,hi,mean):
        a,b=.00001,10000.
        for _ in range(100):
            c=(a+b)/2
            if np.mean(lo+(hi-lo)*u**c)>mean:a=c
            else:b=c
        return lo+(hi-lo)*u**((a+b)/2)
    lower=bounded(p[0],-100000,300000,MEANS[0]); middle=bounded(p[1],300000,P90,MEANS[1]); u=p[2]
    excess={'exponential':-np.log1p(-u),'pareto':(1-u)**(-1/1.55)-1,'bounded':u}[tail]
    top=P90+excess/excess.mean()*(MEANS[2]-P90)
    w=np.concatenate([lower,middle,top]); assert np.all(np.diff(w)>=0)
    assert np.allclose([lower.mean(),middle.mean(),top.mean()],MEANS)
    return w
def wealth_experiment():
    groups=[]; summaries=[]; tax=[]
    for tail in ['bounded','exponential','pareto']:
        w=population(tail);n=len(w);weight=N/n
        for k,part in enumerate(np.split(w,[n//2,9*n//10])):
            groups.append(dict(tail=tail,group=['bottom50','middle40','top10'][k],mean=part.mean(),wealth_share=part.sum()/w.sum(),min=part.min(),max=part.max(),weight=weight))
        summaries.append(dict(tail=tail,mean=w.mean(),median=np.median(w),top10_share=w[-n//10:].sum()/w.sum(),top1_share=w[-n//100:].sum()/w.sum(),top01_share=w[-n//1000:].sum()/w.sum(),p90_boundary=P90,maximum=w.max()))
        for event_rate in [.005,.01,.02]:
            for heirs in [1,2]:
                for threshold in [1e6,5e6]:
                    for inclusion in [.5,1.]:
                        gross=np.maximum(w*inclusion,0)/heirs
                        annual=weight*event_rate*heirs*.20*np.maximum(gross-threshold,0).sum()
                        tax.append(dict(tail=tail,estate_event_probability=event_rate,heirs=heirs,threshold=threshold,inclusion_fraction=inclusion,rate=.20,illustrative_tax=annual))
    write('wealth_groups.csv',groups);write('wealth_tail.csv',summaries);write('estate_sensitivity.csv',tax)
    return summaries,tax
# Eurostat EDP release 21 October 2026. Units EUR million.
HIST=[(2022,561690,19889,580379),(2023,603142,24820,617215),(2024,619368,27242,644027),(2025,640853,33423,692832)]
def fiscal():
    historical=[]
    for i,(y,g,d,b) in enumerate(HIST):
        if i:
            last=HIST[i-1][3]; residual=b-last-d
            historical.append(dict(year=y,gdp=g,deficit=d,debt=b,stock_flow_adjustment=residual,naive_debt_given_actual_deficit=last+d,naive_absolute_error=abs(residual),actual_debt_gdp=100*b/g))
    write('historical_fiscal.csv',historical)
    # EC forecast 17 Nov 2026 is external baseline. HICP only proxy for GDP deflator.
    forecast=[(2026,.007,.036,111.2,5.2),(2027,.008,.032,113.4,5.5),(2028,.012,.025,115.8,5.7)]
    cases={'baseline':(0,0,0),'offset_spending':(379.3,379.3,0),'new_tax_funded':(379.3,379.3,0),'unfunded':(379.3,0,0),'balanced_adverse_feedback':(379.3,379.3,-.25),'balanced_favorable_feedback':(379.3,379.3,.25)}
    rows=[]
    for case,(spend,offset,feedback) in cases.items():
        g=HIST[-1][1];delta=0.
        for year,growth,deflator,base_debt,deficit in forecast:
            g*=(1+growth)*(1+deflator)
            delta=delta*1.03+spend-offset-spend*feedback
            rows.append(dict(case=case,year=year,nominal_gdp_proxy_m=g,base_debt_pct=base_debt,base_deficit_pct=deficit,program_spend_m=spend,offset_or_new_revenue_m=offset,assumed_indirect_fiscal_effect_m=spend*feedback,additional_debt_m=delta,debt_pct_scenario=base_debt+100*delta/g))
    write('fiscal_overlay.csv',rows);return historical,rows
if __name__=='__main__':
    a,b=wealth_experiment();print('wealth',a);print('tax examples',[r for r in b if r['estate_event_probability']==.01 and r['heirs']==2 and r['threshold']==5e6 and r['inclusion_fraction']==1]);print('fiscal',fiscal()[0])
