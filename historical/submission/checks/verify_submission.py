#!/usr/bin/env python3
"""Verify supplied aggregate arithmetic and the disjoint-pair certificate identity.
This does not reproduce EEG extraction or replace a participant-level research audit.
Requires numpy, pandas, scipy; run from any working directory.
"""
from pathlib import Path
from itertools import combinations
import json
import numpy as np
import pandas as pd
from scipy.stats import binom, beta
ROOT = Path(__file__).resolve().parents[1]
E = ROOT/'evidence'
EXPECTED = {
'dortmund': (19, {'maximum':[1.46,59.15,44.96,2.64,63.54,48.27],
    'zero_fill':[47.91,95.01,84.89,2.58,71.07,6.18],
    'marginal':[0,.12,65.08,.96,3.10,83.50]}),
'lemon': (18, {'maximum':[0,4.79,.59,0,7.16,.64],
    'zero_fill':[3.64,82.12,10.47,0,9.66,0],
    'marginal':[2.80,4.36,34.62,3.64,27.16,75.34]})}
checks = 0
for cohort,(removed,methods) in EXPECTED.items():
    df = pd.read_csv(E/cohort/'summary.csv')
    rows = df[(df.mechanism=='random') & (df.removed_channels==removed)
              & (df.subset=='all') & (df.rule=='tolerance')]
    for method, expected in methods.items():
        got = []
        for regime in ('frozen_natural','matched_mechanism'):
            row = rows[(rows.method==method)&(rows.regime==regime)].iloc[0]
            got += [round(float(row[k])*100,2) for k in
                    ('reference','diffuse_detection','sparse_detection')]
        if not np.allclose(got,expected,atol=.005):
            raise AssertionError((cohort,method,got,expected))
        checks += len(got)
ranks={}
for m in (199,79,190):
    ranks[m] = next((k for k in range(1,m+1) if binom.sf(k-1,m,.95)<=.05),None)
assert ranks == {199:195,79:79,190:186}
interval = [float(beta.ppf(.025,24,197)),float(beta.ppf(.975,25,196))]
assert np.allclose(interval,[.0711588731316938,.15796074132057777],atol=1e-12)
# Enumerate all hit counts and all deletions of up to 3 distinct supports.
# Disjoint pairs mean each electrode deletion destroys at most one support.
cases=0
for m in range(13):
    for h in range(m+1):
        hits=set(range(h))
        exhaustive=all(m-k>=4 and bool(hits-set(erased))
                       for k in range(min(3,m)+1)
                       for erased in combinations(range(m),k))
        formula=(m>=7 and h>=4)
        assert exhaustive==formula,(m,h)
        cases+=1
print(json.dumps({'spectral_rate_checks_passed':checks,'tolerance_ranks':ranks,
 'r8_EO_exact95_interval':interval,'certificate_exhaustive_cases_passed':cases,
 'scope':'aggregate arithmetic and elementary certificate checks; not a full raw-data rerun'},indent=2))
