# The frozen hybrid cannot abstain on risk while an assessment remains eligible

This property was identified during the post-hoc omission audit on 18 November 2026. It changes no fitted parameter, threshold or original result.

For an eligible masked negative, let f be the lost-pair fraction, b the clipped nonnegative distance from the alert threshold, and c the spatial concentration of missing pair directions. At least 4 of 12 pairs survive, so 0 <= f <= 2/3. Because the call is negative, 0 <= b <= 5. Each missing-pair direction is a unit vector; the triangle inequality gives 0 <= c <= 1 (and c=0 with no missing pair).

The frozen log-odds are

    L = -5.084621127392391
        + 4.244582982482399 f
        - 2.855281298619743 b
        - 0.4027528481085392 f b
        + 2.2460914332476167 c
        + 2.114539157582271 f².

Both terms involving b are nonpositive. The terms involving f and f² increase over the admissible interval, and the coefficient of c is positive. Consequently

    L <= -5.084621127392391
         + 4.244582982482399 × (2/3)
         + 2.114539157582271 × (4/9)
         + 2.2460914332476167
       = 0.930987475324501033333333333333…

The logistic function is increasing, hence

    p <= logistic(0.9309874753245010333…)
      = 0.717275579877594968169799067255…
      < 0.80.

This is a conservative feature-domain upper bound; it does not assert that the combination f=2/3, c=1 is attainable for the particular eight missing directions. Since the original policy sends an eligible negative to risk-based ABSTAIN only above 0.80, that branch is unreachable for these frozen coefficients. It is not merely unused in R8/R9 by chance.

All eligible positives and eligible no-selected-pair-erasure calls are mandatory REPORT. Other eligible negatives are REPORT at p<=0.30 and QUALIFY otherwise. Therefore, among native reference-eligible cases, ABSTAIN is exactly masked assessment ineligibility. Retaining the three visible action labels is valid, but the evaluated implementation uses risk to choose between REPORT and QUALIFY; its ABSTAIN action is controlled by the minimum-pair requirement.

The independent verifier checks the coefficient signs and computes this bound with 70-digit Decimal arithmetic. It also checks the observed identity in all 28 original-hybrid cohort/state/condition groups (including zero-loss controls): risk_abstain_omissions=0 and abstain_cases=reference_eligible_cases−masked_eligible_cases. The nonspatial comparator already routes every eligible nonreport to QUALIFY by construction; its risk-abstention count is also zero.

Scientific implication: improvements in definitive reporting come from qualifying uncertain negative assessments. Mechanical unavailability must not be counted as successful risk-based interception. This bound is specific to the frozen original hybrid, its four-pair eligibility rule, clipped-margin features and concentration definition; it is not a universal claim about logistic triage.
