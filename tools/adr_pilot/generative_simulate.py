"""Hypothetical signal-model Brier planning; no empirical forecasts."""
import json
from itertools import product
from math import sqrt
from pathlib import Path
import numpy as np
from scipy.stats import binom, betabinom, nct, t, chi2
from scipy.special import ndtr
from scipy.integrate import quad

M, REPS, SEED = 5, 10000, 20261201

def minimum(f):
    lo, hi = 20, 10000
    if not f(hi): return None
    while lo < hi:
        mid = (lo+hi)//2
        if f(mid): hi=mid
        else: lo=mid+1
    return lo

def power(n, mu, sd):
    if sd == 0: return 0.0
    df=n-1; cut=t.ppf(.975,df); nc=sqrt(n)*mu/sd
    v=nct.sf(cut,df,nc)+nct.cdf(-cut,df,nc)
    if not np.isfinite(v):
        def integrand(u):
            z=cut*sqrt(chi2.ppf(u,df)/df)
            return ndtr(nc-z)+ndtr(-nc-z)
        v,err=quad(integrand,0,1,epsabs=1e-9,epsrel=1e-9)
        assert err<1e-7
    return float(v)

def distribution(p,rho,eta,skill):
    s1=p*(1-eta)+(1-p)*eta
    post=np.array([p*eta/(1-s1),p*(1-eta)/s1])
    maxskill=float(np.dot([1-s1,s1],(post-p)**2)/(p*(1-p)))
    if maxskill+1e-12<skill: return None,maxskill
    lam=1-sqrt(max(0,1-skill/maxskill))
    q=p+lam*(post-p)
    d=np.array([[(p-y)**2-(q[s]-y)**2 for s in range(2)] for y in range(2)])
    mass=[]; vals=[]; events=[]
    for k in range(M+1):
        pk=binom.pmf(k,M,p) if rho==0 else betabinom.pmf(k,M,p*(1/rho-1),(1-p)*(1/rho-1))
        for a,b in product(range(k+1),range(M-k+1)):
            prob=pk*binom.pmf(a,k,1-eta)*binom.pmf(b,M-k,eta)
            if prob==0: continue
            mass.append(prob); events.append(k>0)
            vals.append((a*d[1,1]+(k-a)*d[1,0]+b*d[0,1]+(M-k-b)*d[0,0])/M)
    w,x,e=np.array(mass),np.array(vals),np.array(events,dtype=int)
    assert abs(w.sum()-1)<1e-10
    w/=w.sum(); mu=float(w@x); sd=float(sqrt(w@(x-mu)**2))
    assert abs(mu-skill*p*(1-p))<1e-10
    if eta==0:
        expected=skill*abs(1-2*p)*sqrt(p*(1-p)*(1+(M-1)*rho)/M)
        assert abs(sd-expected)<1e-10
    return (w,x,e,mu,sd),maxskill

def wilson(k,n):
    p=k/n; z=1.959963984540054; den=1+z*z/n
    mid=(p+z*z/(2*n))/den; half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [mid-half,mid+half]

def run():
    rng=np.random.default_rng(SEED); rows=[]
    for p,rho,eta,skill in product((.02,.05,.1,.2),(0,.2,.5),(0,.05,.2),(.1,.25)):
        out,maxskill=distribution(p,rho,eta,skill)
        row=dict(p=p,rho=rho,eta=eta,skill=skill,maxskill=maxskill)
        if out is None: rows.append(dict(row,status='UNATTAINABLE')); continue
        w,x,e,mu,sd=out; eventprob=float(w@e)
        n_t=minimum(lambda n:power(n,mu,sd)>=.8)
        n_event=minimum(lambda n:binom.sf(9,n,eventprob)>=.9)
        row.update(mu=mu,sd=sd,n_t=n_t,n_event=n_event,eventprob=eventprob)
        if n_t is None or n_event is None: rows.append(dict(row,status='CAP'));continue
        n=max(n_t,n_event)
        counts=rng.multinomial(n,w,size=REPS)
        # Center around exact population mean to reduce variance cancellation.
        z=x-mu; dz=counts@z/n; means=mu+dz
        ss=(counts@(z*z)-n*dz*dz)/(n-1)
        defined=ss>1e-24
        stat=np.divide(means*np.sqrt(n),np.sqrt(np.maximum(ss,0)),out=np.zeros(REPS),where=defined)
        reject=defined&(abs(stat)>t.ppf(.975,n-1)); accrual=(counts@e)>=10
        joint=reject&accrual
        row.update(status='SIMULATED',n=n,t_approx=power(n,mu,sd),sim_power=float(reject.mean()),sim_accrual=float(accrual.mean()),joint=float(joint.mean()),joint_ci=wilson(int(joint.sum()),REPS),zero_variance=int((~defined).sum()))
        rows.append(row)
    return {'seed':SEED,'replicates':REPS,'rows':rows,'scope':'hypothetical signal model; no empirical planning authorization'}

if __name__=='__main__':
    result=run();Path(__file__).with_name('results.json').write_text(json.dumps(result,indent=2)+'\n')
    rows=[r for r in result['rows'] if r['status']=='SIMULATED']
    print('simulated',len(rows),'unattainable',sum(r['status']=='UNATTAINABLE' for r in result['rows']),'cap',sum(r['status']=='CAP' for r in result['rows']))
    print('n range',min(r['n'] for r in rows),max(r['n'] for r in rows),'sd range',min(r['sd'] for r in rows),max(r['sd'] for r in rows))
    print('joint below .8',sum(r['joint']<.8 for r in rows),'power below .8',sum(r['sim_power']<.8 for r in rows),'zero variance',sum(r['zero_variance'] for r in rows))
    print('worst power discrepancy',max(rows,key=lambda r:abs(r['sim_power']-r['t_approx'])))
    print('worst joint',min(rows,key=lambda r:r['joint']))
