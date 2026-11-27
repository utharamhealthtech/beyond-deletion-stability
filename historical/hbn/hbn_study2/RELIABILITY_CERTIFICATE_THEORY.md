# Study 2: Reliability certificate semantics and validation plan

## Proposition (fixed decision rule; electrode-restoration monotonicity)

Consider a set of K fixed electrode-pair statistics z_j, an unchanging alert threshold q, and minimum eligibility g. A deletion mask M leaves a subset O of pairs available, with |O| >= g. Define D(O) = 1[max_(j in O) z_j > q]. For the **same recording and same originally QC-valid selected pairs**, restoring deleted electrodes creates a superset S of O. Thus max_(j in S) z_j >= max_(j in O) z_j and |S| >= |O|. **If D(O)=1, D(S)=1**, so an observed positive partial alert is invariant to adding back deleted electrodes. If there was no simulated loss among originally valid selected pairs, the partial call equals the complete-selected-pair call by identity.

## Counterexample: no nontrivial deterministic negative certificate without assumptions

Suppose D(O)=0 and at least one originally eligible selected pair was erased. The unobserved statistic z_j can take arbitrary values under the present model. One completion can have z_j<=q (negative), and another z_j>q (positive). Hence no unconditional one-sided-negative guarantee follows from the partial data. A conditional risk estimate can only offer an **empirical** reliability assessment under specified missingness and data distributions. It cannot be recast as an individual worst-case negative certificate.

## Proposed statistical evidence

For each subject i with multiple simulated masks and paired EO/EC rows, let A_i(t) be the fraction of cases receiving REPORT under candidate t, and L_i(t) the fraction both REPORTED and discordant from the unmasked fixed-reference call. Both are in [0,1]. Under independent exchangeable subjects, a predeclared finite grid of K values and delta confidence level, Hoeffding plus union bound yields simultaneous upper and lower bounds:

epsilon = sqrt(log(4K/delta)/(2n));
R(t) <= (mean(L_i(t)) + epsilon) / (mean(A_i(t)) - epsilon)

when the denominator is strictly positive. The bound is uniform over all predeclared grid points and therefore permits selecting t on the same calibration data, **provided all other fitting was confined to disjoint training subjects**. Bound can be vacuous at n around 100; report vacuity rather than implying control. Alternative subject-stratified confidence intervals are descriptive only, not formal guarantees.

## Reliability taxonomy

- **REPORT**: evidence sufficient by exact positive/complete-state invariance, OR an empirically calibrated negative acceptance rule. An empirically accepted negative is not pointwise certified.
- **QUALIFY**: eligible partial negative with nontrivial predicted omission risk; provide explicit mask dependence, not a definite clearance.
- **ABSTAIN**: insufficient feature coverage or unacceptable estimated omission risk.
- Alert correctness for EO or clinical disease is a different statistical property. Positive monotonicity does not control EO false alerts; those need separate EO calibration and independent EO validation.

## External testing firewall

Candidate HBN Release 9 (on005514), identified only by public metadata, 269 RestingState EEG subject identifiers; metadata index hash d061b4b93371418e332d140f81b2cbb27e6a2de3d7af10b3f118f39a9c7c007f; verified zero subject IDs overlapping R10/R11. No R9 EEG, event, or feature data were inspected during readiness. Before any R9 feature access, freeze a new Study-2 method and evaluation protocol with SHA and explicitly name R9 as test. The Study 1 freeze must remain unchanged.

## Publication framing

Do not claim the generic idea of abstention, conformal risk control or selective classification is novel. The potential technical contribution is a transparent decomposition between (1) exact one-sided **decision stability** under pair deletion, (2) measured/calibrated empirical risk for negatives, and (3) spatial missingness-sensitive report/qualify/abstain coverage, with independent transfer validation. Disclose cohort heterogeneity, distribution shift, calibration uncertainty, surrogate label, non-physical failure models, and any unfavorable comparisons.
