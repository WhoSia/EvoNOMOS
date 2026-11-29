"""Hypothetical paired-effect and positive-cluster accrual planning; no real data."""
from math import sqrt
from scipy.stats import t, nct, binom, betabinom, chi2
from scipy.special import ndtr
from scipy.integrate import quad
from functools import lru_cache
from math import isfinite
import json

def minimum(predicate,low=20,high=10000):
    if not predicate(high):return None
    while low<high:
        mid=(low+high)//2
        if predicate(mid):high=mid
        else:low=mid+1
    return low

@lru_cache(maxsize=None)
def paired_power(n,delta,sd):
    df=n-1;cut=t.ppf(.975,df);nc=sqrt(n)*delta/sd
    # Integrate the conditional normal tails over the chi-square quantile.
    # scipy.stats.nct can return NaN in the remote tail at large df.
    def integrand(u):
        z=cut*sqrt(chi2.ppf(u,df)/df)
        return ndtr(nc-z)+ndtr(-nc-z)
    value,error=quad(integrand,0,1,epsabs=1e-9,epsrel=1e-9,limit=150)
    if not isfinite(value) or error>1e-7 or not -1e-9<=value<=1+1e-9:raise ArithmeticError("power integration failed")
    return min(1.,max(0.,float(value)))

def positive_probability(p,rho,m=5):
    if rho==0:return 1-(1-p)**m
    a=p*(1/rho-1);b=(1-p)*(1/rho-1)
    return float(1-betabinom.pmf(0,m,a,b))

def plan():
    out=[]
    for p in (.02,.05,.10,.20):
        for skill in (.10,.25):
            for sd in (.05,.10):
                delta=skill*p*(1-p)
                n_t=minimum(lambda n:paired_power(n,delta,sd)>=.80)
                for rho in (0,.2,.5):
                    q=positive_probability(p,rho)
                    n_event=minimum(lambda n:binom.sf(9,n,q)>=.90)
                    n=max(n_t,n_event) if n_t is not None and n_event is not None else None
                    out.append({'p':p,'skill_gain':skill,'sd':sd,'icc':rho,'delta':delta,'positive_cluster_probability':q,'n_t':n_t,'n_event':n_event,'scenario_joint_n':n})
    return out

def selfcheck(rows):
    assert len(rows)==48
    assert abs(positive_probability(.1,0)-(1-.9**5))<1e-12
    assert positive_probability(.1,.5)<positive_probability(.1,.2)<positive_probability(.1,0)
    for r in rows:
        for key,predicate in [('n_t',lambda n:paired_power(n,r['delta'],r['sd'])>=.8),('n_event',lambda n:binom.sf(9,n,r['positive_cluster_probability'])>=.9)]:
            n=r[key]
            if n is None:assert not predicate(10000)
            else:assert predicate(n) and (n==20 or not predicate(n-1))
    assert all(r['scenario_joint_n']>=20 for r in rows if r['scenario_joint_n'] is not None)
    for delta,sd in { (r['delta'],r['sd']) for r in rows }:
        curve=[paired_power(n,delta,sd) for n in (20,40,80,160,320,640,1280,2560,5120,10000)]
        assert all(a<=b+1e-8 for a,b in zip(curve,curve[1:]))
        for n in (20,40,80):
            cut=t.ppf(.975,n-1);nc=sqrt(n)*delta/sd
            other=nct.sf(cut,n-1,nc)+nct.cdf(-cut,n-1,nc)
            if isfinite(other):assert abs(paired_power(n,delta,sd)-other)<1e-7
if __name__=='__main__':
    rows=plan();selfcheck(rows)
    print(json.dumps({'status':'SCENARIO_ONLY','rows':rows,'limits':'Conditional iid normal paired cluster means; beta-binomial accrual within fixed size-five clusters; no censoring or real prevalence, no final sample size.'},indent=2))
