import numpy as np, pandas as pd
from snip_addendum import *
src=open('test_addendum.py').read()
a=src.index('def make_px'); b=src.index('res = {}')
exec(src[a:b])
ps=[directional_audit(*make_ea(0.5,500,3000+s),px,hb,n_perm=400,rng=np.random.default_rng(s))["p_value"] for s in range(200)]
ps=np.array(ps); print("FP@0.05",np.mean(ps<0.05),"FP@0.10",np.mean(ps<0.10),"mean p",ps.mean())
# power at 54% and 56% with n=700
pwr={}
for sk in (0.54,0.56):
    pw=[directional_audit(*make_ea(sk,700,500+s),px,hb,n_perm=400,rng=np.random.default_rng(s))["p_value"] for s in range(40)]
    pwr[sk]=float(np.mean(np.array(pw)<0.05)); print(sk,"power@0.05",pwr[sk])

assert 0.02 <= float(np.mean(ps < 0.05)) <= 0.10
assert pwr[0.54] < 0.4 and 0.5 <= pwr[0.56] <= 0.9
print("power tests OK")
