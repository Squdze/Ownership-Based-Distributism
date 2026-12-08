"""Standalone illustrative ownership/control network. Not integrated or Belgian data."""
import numpy as np
from empirical import write
# Rows: founder, dispersed households; columns: holding, operating company.
D=np.array([[.6,0.],[.4,.4]])
# Rows: corporate owners; columns: companies they own.
C=np.array([[0.,.6],[0.,0.]])
# Direct and indirect ultimate cash-flow rights, assuming proportional rights.
def ultimate(d,c):
    assert np.all(d>=0) and np.all(c>=0)
    assert np.allclose(d.sum(axis=0)+c.sum(axis=0),1)
    if max(abs(np.linalg.eigvals(c)))>=1-1e-12:raise ValueError('unresolved circular ownership')
    u=np.linalg.solve((np.eye(len(c))-c).T,d.T).T
    assert np.allclose(u.sum(axis=0),1)
    return u
# Strict majority chain: aggregated dispersed households NOT assumed to act in concert.
def controlled_votes(d,c,i):
    owned=d[i].copy(); controlled=set()
    while True:
        new=set(np.flatnonzero(owned>.5+1e-12))-controlled
        if not new:return owned,controlled
        for j in sorted(new):owned+=c[j];controlled.add(j)
if __name__=='__main__':
    u=ultimate(D,C);v,controlled=controlled_votes(D,C,0)
    write('ownership_example.csv',[dict(company=['holding','operating_company'][j],founder_cash_flow=u[0,j],founder_direct_vote=D[0,j],founder_controlled_vote=v[j],founder_majority_control=j in controlled) for j in range(2)])
