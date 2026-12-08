import itertools,csv
from pathlib import Path
import numpy as np
from legacy import Economy,Params
out=Path(__file__).parent
for reform in [False,True]:
 a=Economy(Params(reform=reform));a.run()
 b=Economy(Params(reform=reform,recession=True,bank_shock=True,rate_shock=.02,tax_erosion=.25 if reform else 0));b.run()
 assert np.array_equal(a.h['age'],b.h['age']) and np.array_equal(a.h['kids'],b.h['kids'])
 def components(e):return np.array([e.h['cash'],e.h['shares']*e.share_price,-e.h['debt'],-e.h['arrears']])/e.price
 A,B=components(a),components(b); effects=np.zeros(4)
 for perm in itertools.permutations(range(4)):
  x=A.copy(); before=np.median(x.sum(axis=0))
  for i in perm:
   x[i]=B[i];after=np.median(x.sum(axis=0));effects[i]+=(after-before)/24;before=after
 gap=np.median(B.sum(axis=0))-np.median(A.sum(axis=0))
 assert abs(gap-effects.sum())<1e-8
 print(reform,'gap',gap,'effects',effects,'medians A',np.median(A,axis=1),'B',np.median(B,axis=1))
 with (out/('legacy_decomposition_reform.csv' if reform else 'legacy_decomposition_control.csv')).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['component','shapley_median_difference_eur','control_component_median','crisis_component_median']);w.writerows(zip(['cash','shares','negative_debt','negative_rent_arrears'],effects,np.median(A,axis=1),np.median(B,axis=1)))
