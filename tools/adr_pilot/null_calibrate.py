"""Equal-mean null sensitivity; conditional synthetic forecasts, not reader data."""
import json, itertools
from pathlib import Path
import numpy as np
from scipy.stats import binom, betabinom, t
from math import sqrt
M=5; REPS=20000; SEED=20261202

def forecast(p,eta,skill):
    r=p*(1-eta)+(1-p)*eta
    q=np.array([p*eta/(1-r),p*(1-eta)/r]); mx=float(np.dot([1-r,r],(q-p)**2)/(p*(1-p)))
    if skill>mx+1e-12:return None,mx
    lam=1-sqrt(max(0,1-skill/mx)); return p+lam*(q-p),mx

def dist(p,rho,ea,eb,skill):
    qa,ma=forecast(p,ea,skill);qb,mb=forecast(p,eb,skill)
    if qa is None or qb is None:return None,ma,mb
    w=[];d=[];ev=[];ba=[];bb=[]
    for k in range(M+1):
        pk=binom.pmf(k,M,p) if rho==0 else betabinom.pmf(k,M,p*(1/rho-1),(1-p)*(1/rho-1))
        probs=[binom.pmf(np.arange(k+1),k,1-ea),binom.pmf(np.arange(M-k+1),M-k,ea),binom.pmf(np.arange(k+1),k,1-eb),binom.pmf(np.arange(M-k+1),M-k,eb)]
        for a,b,c,e in itertools.product(*(np.flatnonzero(z>0) for z in probs)):
            prob=pk*probs[0][a]*probs[1][b]*probs[2][c]*probs[3][e]
            sa=(a*(qa[1]-1)**2+(k-a)*(qa[0]-1)**2+b*qa[1]**2+(M-k-b)*qa[0]**2)/M
            sb=(c*(qb[1]-1)**2+(k-c)*(qb[0]-1)**2+e*qb[1]**2+(M-k-e)*qb[0]**2)/M
            w.append(prob);d.append(sa-sb);ev.append(k>0);ba.append(sa);bb.append(sb)
    w,d,ev,ba,bb=map(np.array,(w,d,ev,ba,bb));assert abs(w.sum()-1)<1e-10;w/=w.sum();mu=float(w@d)
    assert abs(mu)<1e-10
    expected=(1-skill)*p*(1-p)
    assert abs(w@ba-expected)<1e-10 and abs(w@bb-expected)<1e-10
    return (w,d,ev,mu,float(np.sqrt(w@(d-mu)**2))),ma,mb

def ci(k,n):
    p=k/n;z=1.959963984540054;den=1+z*z/n;mid=(p+z*z/(2*n))/den;half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [mid-half,mid+half]

def main():
    rng=np.random.default_rng(SEED);rows=[]
    for p,rho,(ea,eb),skill in itertools.product([.02,.05,.1,.2],[0,.2,.5],[(0,.05),(.05,.2)],[.1,.25]):
        out,ma,mb=dist(p,rho,ea,eb,skill);base=dict(p=p,rho=rho,etaA=ea,etaB=eb,skill=skill,maxskillA=ma,maxskillB=mb)
        if out is None:rows.append(dict(base,status='UNATTAINABLE'));continue
        w,d,e,mu,sd=out;z=d-mu
        for n in [20,22,100,300]:
            counts=rng.multinomial(n,w,size=REPS)
            dz=counts@z/n;means=mu+dz;var=(counts@(z*z)-n*dz*dz)/(n-1);defined=var>1e-24
            stat=np.divide(means*np.sqrt(n),np.sqrt(np.maximum(var,0)),out=np.zeros(REPS),where=defined)
            rej=defined&(abs(stat)>t.ppf(.975,n-1));gate=counts@e>=10;nr=int(rej.sum());ng=int(gate.sum());both=int((rej&gate).sum())
            rows.append(dict(base,status='SIMULATED',n=n,mu=mu,sd=sd,categories=len(w),reject=nr/REPS,ci=ci(nr,REPS),zero_variance=int((~defined).sum()),accrual=ng/REPS,joint=both/REPS,conditional_on_accrual=both/ng if ng else None))
    out={'status':'SCENARIO_ONLY','seed':SEED,'reps':REPS,'rows':rows,'limitations':'Equal expected Brier loss, not exchangeability; known prevalence, artificial conditional signals; pointwise Monte Carlo intervals, no simultaneous coverage or empirical type-I guarantee.'}
    Path(__file__).with_name('results.json').write_text(json.dumps(out,indent=2)+'\n')
    rs=[r for r in rows if r['status']=='SIMULATED']; print('sim',len(rs),'unattainable model configs',len(rows)-len(rs),'replicates',len(rs)*REPS)
    print('range',min(r['reject'] for r in rs),max(r['reject'] for r in rs),'above',sum(r['ci'][0]>.05 for r in rs),'below',sum(r['ci'][1]<.05 for r in rs),'zero',sum(r['zero_variance'] for r in rs))
    for n in [20,22,100,300]:
        g=[r for r in rs if r['n']==n];print(n,len(g),min(r['reject'] for r in g),max(r['reject'] for r in g),sum(r['ci'][0]>.05 for r in g),sum(r['ci'][1]<.05 for r in g))
    print('worst',max(rs,key=lambda r:r['reject']));print('lowest',min(rs,key=lambda r:r['reject']))
if __name__=='__main__':main()
