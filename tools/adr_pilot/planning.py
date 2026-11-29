"""Scenario sizing only; independent organization-level paired effects assumed."""
from math import ceil,sqrt,log
from statistics import NormalDist
import json

def wilson(x,n):
    z=NormalDist().inv_cdf(.975);p=x/n;d=1+z*z/n
    c=(p+z*z/(2*n))/d;h=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return c-h,c+h

def paired_clusters(delta,sd,alpha=.05,power=.8):
    if not 0<delta<=1 or not 0<sd<=1 or not 0<alpha<1 or not .5<power<1:raise ValueError('invalid scenario')
    z=NormalDist().inv_cdf(1-alpha/2)+NormalDist().inv_cdf(power)
    return ceil((z*sd/delta)**2)

def main():
    lo,hi=wilson(4,34)
    out={'history_descriptive':{'eligible':4,'total':34,'rate':4/34,'wilson95':[lo,hi],'targets':[{'eligible':n,'point':ceil(n/(4/34)),'optimistic':ceil(n/hi),'pessimistic':ceil(n/lo)} for n in (30,60)]},'adr_sensitivity':[{'delta_brier':d,'sd_cluster':s,'approx_clusters':paired_clusters(d,s)} for d in (.02,.05,.10) for s in (.05,.10,.20)],'scope':'Normal approximation, two-sided alpha=.05 power=.8, hypothetical independent organization-cluster differences. Not a final sample size. Wilson rate is from unrelated Click co-change calibration, not ADR supersession prevalence. Estimate ADR prevalence/censoring and paired cluster variance in separate calibration; AUC requires both classes.'}
    assert paired_clusters(.05,.10)==32 and paired_clusters(.02,.20)==785
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
