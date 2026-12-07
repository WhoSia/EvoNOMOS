"""Secondary analysis of published Table 3, Wang & Arisholm (2009), p.300.
No participant-level data, causal order estimate, or observed failure penalty.
"""
from fractions import Fraction as Q
import json

ROWS = [('CC','easy',28,18,78), ('CC','hard',33,8,68),
        ('DC','easy',31,8,96), ('DC','hard',33,4,63)]
CAP = Q(480)


def stats(row):
    design, order, n, k, m = row
    assert 0 < k < n and 0 < m < CAP
    p = Q(k,n)
    # Reported successful means are rounded. The cap is a whole-session bound,
    # not a measured duration for unsuccessful attempts.
    lo, hi = p*(Q(m)-Q(1,2)), p*(Q(m)+Q(1,2))+(1-p)*CAP
    return p, Q(m), lo, hi


def run():
    out = []
    for i in (0,2):
        e,h = ROWS[i:i+2]
        pe,me,le,ue = stats(e)
        ph,mh,lh,uh = stats(h)
        assert pe>ph and me>mh
        assert max(le,lh)<=min(ue,uh)
        delta = pe-ph
        a = pe*me-ph*mh
        threshold = a/delta
        spread = (pe+ph)/2/delta
        assert threshold-spread>0
        def loss(p,m,lam):
            return p*m+(1-p)*lam
        assert loss(pe,me,threshold)==loss(ph,mh,threshold)
        assert loss(pe,me,0)>loss(ph,mh,0)
        assert loss(pe,me,threshold+1)<loss(ph,mh,threshold+1)
        # Witness both possible rankings of actual total effort (center means).
        elo,ehi = pe*me,pe*me+(1-pe)*CAP
        hlo,hhi = ph*mh,ph*mh+(1-ph)*CAP
        assert elo<hhi and hlo<ehi
        out.append(dict(design=e[0],success_easy=str(pe),success_hard=str(ph),
            mean_success_easy=int(me),mean_success_hard=int(mh),
            mean_all_easy_bounds=[str(le),str(ue)],mean_all_hard_bounds=[str(lh),str(uh)],
            failure_penalty_threshold=str(threshold),
            threshold_rounding_bounds=[str(threshold-spread),str(threshold+spread)],
            actual_effort_ranking_not_identified=True))
    return {'source':'Wang & Arisholm 2009 Table 3 p.300',
            'rows':ROWS,'failure_duration_cap_minutes':int(CAP),'comparisons':out,
            'scope':'descriptive sensitivity; hypothetical loss replaces failed time; no causal inference'}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))
