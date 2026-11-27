"""Post hoc decision sensitivity analysis of a frozen public-EEG study.

This script reads the completed study and writes only into this extension folder.
It does not train, select a new method, modify old results, or estimate clinical utility.
"""
from pathlib import Path
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
os.environ.setdefault('OMP_NUM_THREADS', '2')
import argparse
import datetime
import hashlib
import json
import math
import platform

import numpy as np
import pandas as pd
from scipy.stats import beta, binom


HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, np.ndarray):
        return clean(x.tolist())
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if np.isfinite(x) else None
    return x


def cp_interval(k, n):
    return [0. if k == 0 else float(beta.ppf(.025, k, n-k+1)),
            1. if k == n else float(beta.ppf(.975, k+1, n-k))]


def first_tolerance_rank(m, alpha, delta):
    # P_calibration(risk > alpha) = P[Bin(m,1-alpha) >= k].
    k = np.arange(1, m+1)
    valid = k[binom.sf(k-1, m, 1-alpha) <= delta]
    return int(valid[0]) if len(valid) else m+1


def main(study):
    plan_path = HERE/'posthoc_plan.json'
    plan = json.loads(plan_path.read_text())
    for rel, digest in plan['input_sha256'].items():
        assert sha(study/rel) == digest, f'Input changed: {rel}'
    r = study/'results'
    fit = np.load(r/'fitted_reference.npz', allow_pickle=False)
    ids = fit['test_ids'].astype(str)
    n = len(ids)
    assert n == 182 and len(set(ids)) == n
    alpha = .05
    original_thresholds = pd.read_csv(r/'thresholds.csv')
    original_thresholds = original_thresholds.query('alpha == .05').set_index('method')
    q_ordinary = float(original_thresholds.loc['max_cp', 'threshold'])
    q_tolerance = float(original_thresholds.loc['max_tol', 'threshold'])
    assert q_tolerance >= q_ordinary
    z = fit['ztest']
    valid = fit['masktest']
    base_scores = np.max(np.where(valid, np.abs(z), -np.inf), axis=1)
    cal_scores = np.max(np.where(fit['maskcal'], np.abs(fit['zcal']), -np.inf), axis=1)
    np.testing.assert_array_equal(base_scores, fit['test_max'])
    np.testing.assert_array_equal(cal_scores, fit['cal_max'])
    base_o = base_scores > q_ordinary
    base_t = base_scores > q_tolerance
    reference_reduction = base_o.astype(int)-base_t.astype(int)
    assert np.all(reference_reduction >= 0)

    original_flags = pd.read_csv(r/'primary_individual_flags.csv')
    original_flags = original_flags.query("alpha == .05 and method in ['max_cp','max_tol']")
    original_flags = original_flags.pivot(index='participant_id', columns='method', values='flag').loc[ids]
    np.testing.assert_array_equal(base_o, original_flags.max_cp)
    np.testing.assert_array_equal(base_t, original_flags.max_tol)
    original_utility = pd.read_csv(r/'utility_individual_selected.csv')
    original_utility = original_utility.query("alpha == .05 and amplitude == 3 and method in ['max_cp','max_tol']")
    sparse_channels = json.loads((r/'execution_start.json').read_text())['sparse_channel_indices']
    patterns = {'diffuse_alpha': np.arange(2, 189, 3),
                'sparse_alpha': np.asarray(sparse_channels)*3+2}
    perturbed_scores = {}
    losses = {}
    detail = pd.DataFrame({'participant_id': ids, 'reference_ordinary_flag': base_o.astype(int),
                           'reference_tolerance_flag': base_t.astype(int),
                           'reference_alert_avoided': reference_reduction})
    summary_rows = []
    sign_rows = []
    rng = np.random.default_rng(plan['uncertainty']['bootstrap_seed'])
    repeats = plan['uncertainty']['bootstrap_repeats']
    weights = rng.multinomial(n, np.full(n, 1/n), size=repeats)
    boot_reference = weights @ reference_reduction/n
    for pattern, cols in patterns.items():
        sign_scores = []
        for sign in [-1, 1]:
            zz = z.copy()
            zz[:, cols] += sign*3.
            sign_scores.append(np.max(np.where(valid, np.abs(zz), -np.inf), axis=1))
        scores = np.column_stack(sign_scores)
        perturbed_scores[pattern] = scores
        ordinary = scores > q_ordinary
        tolerance = scores > q_tolerance
        sign_loss = ordinary.astype(int)-tolerance.astype(int)
        assert np.all(sign_loss >= 0)
        d = sign_loss.mean(axis=1)
        losses[pattern] = d
        o = ordinary.mean(axis=1)
        t = tolerance.mean(axis=1)
        saved = original_utility[original_utility.pattern == pattern].pivot(
            index='participant_id', columns='method', values='sign_averaged_flag').loc[ids]
        np.testing.assert_array_equal(o, saved.max_cp)
        np.testing.assert_array_equal(t, saved.max_tol)
        boot_loss = weights @ d/n
        interval = np.quantile(boot_loss, [.025, .975])
        detail[pattern+'_ordinary_sign_average'] = o
        detail[pattern+'_tolerance_sign_average'] = t
        detail[pattern+'_paired_detection_loss'] = d
        detail[pattern+'_negative_sign_loss'] = sign_loss[:, 0]
        detail[pattern+'_positive_sign_loss'] = sign_loss[:, 1]
        # Ratio inference is not stabilized by discarding zero denominators.
        boot_ratio = np.full(repeats, np.inf)
        np.divide(boot_loss, boot_reference, out=boot_ratio, where=boot_reference>0)
        ratio_sorted = np.sort(boot_ratio)
        summary_rows.append({
            'pattern': pattern, 'alpha': alpha, 'amplitude': 3., 'independent_participants': n,
            'synthetic_signed_copies': 2*n,
            'ordinary_flagged_signed_copies': int(ordinary.sum()),
            'tolerance_flagged_signed_copies': int(tolerance.sum()),
            'ordinary_sign_averaged_detection': float(o.mean()),
            'tolerance_sign_averaged_detection': float(t.mean()),
            'lost_flagged_signed_copies': int(sign_loss.sum()),
            'paired_detection_loss': float(d.mean()),
            'paired_loss_ci95_low': float(interval[0]),
            'paired_loss_ci95_high': float(interval[1]),
            'participants_loss_zero': int((d == 0).sum()),
            'participants_loss_half': int((d == .5).sum()),
            'participants_loss_one': int((d == 1).sum()),
            'reference_alerts_avoided': int(reference_reduction.sum()),
            'paired_reference_reduction': float(reference_reduction.mean()),
            'detection_loss_per_reference_reduction': float(d.mean()/reference_reduction.mean()),
            'ratio_bootstrap_zero_denominator_fraction': float((boot_reference == 0).mean()),
            'ratio_bootstrap_lower_empirical_quantile': float(ratio_sorted[int(math.floor(.025*(repeats-1)))]),
            'ratio_bootstrap_upper_empirical_quantile': float(ratio_sorted[int(math.ceil(.975*(repeats-1)))]),
            'ratio_upper_percentile_unbounded': bool(np.isinf(ratio_sorted[int(math.ceil(.975*(repeats-1)))])),
            'ratio_uncertainty_note': 'Zero-denominator bootstrap replicates retained as infinity; descriptive instability check, not a finite certified ratio interval',
            'interval_scope': 'Participant bootstrap; fixed training and calibration; synthetic response only',
        })
        for sign_index, sign in enumerate([-1, 1]):
            for i, participant in enumerate(ids):
                sign_rows.append({'participant_id': participant, 'pattern': pattern, 'sign': sign,
                                  'ordinary_flag': int(ordinary[i, sign_index]),
                                  'tolerance_flag': int(tolerance[i, sign_index]),
                                  'lost_flag': int(sign_loss[i, sign_index])})

    reference = {
        'n': n, 'ordinary_flags': int(base_o.sum()), 'tolerance_flags': int(base_t.sum()),
        'both_flagged': int((base_o & base_t).sum()),
        'ordinary_only': int((base_o & ~base_t).sum()),
        'tolerance_only': int((~base_o & base_t).sum()),
        'neither_flagged': int((~base_o & ~base_t).sum()),
        'paired_reduction': float(reference_reduction.mean()),
        'paired_reduction_exact_ci95': cp_interval(int(reference_reduction.sum()), n),
        'interval_scope': 'Nested paired event counted once per reference participant; fixed model/calibration',
    }

    cost_rows = []
    for pattern, d in losses.items():
        for pi in plan['cost_illustration']['mixture_fraction_pi']:
            break_even = pi*d.mean()/((1-pi)*reference_reduction.mean())
            # cMiss=1, r=cFA/cMiss=1; positive means tolerance has higher loss.
            participant_cost_delta = pi*d-(1-pi)*reference_reduction
            boot_cost = weights @ participant_cost_delta/n
            low, high = np.quantile(boot_cost, [.025, .975])
            o = detail[pattern+'_ordinary_sign_average'].to_numpy()
            t = detail[pattern+'_tolerance_sign_average'].to_numpy()
            ordinary_cost = (1-pi)*base_o.mean()+pi*(1-o.mean())
            tolerance_cost = (1-pi)*base_t.mean()+pi*(1-t.mean())
            np.testing.assert_allclose(tolerance_cost-ordinary_cost, participant_cost_delta.mean(), atol=1e-14)
            cost_rows.append({'pattern': pattern, 'illustrative_pi': pi,
                'break_even_cFA_over_cMiss': float(break_even),
                'equal_unit_cost_ordinary_per_1000': 1000*ordinary_cost,
                'equal_unit_cost_tolerance_per_1000': 1000*tolerance_cost,
                'equal_unit_cost_tolerance_minus_ordinary_per_1000': 1000*participant_cost_delta.mean(),
                'paired_cost_difference_ci95_low_per_1000': 1000*low,
                'paired_cost_difference_ci95_high_per_1000': 1000*high,
                'equal_cost_max_pi_favoring_tolerance': float(reference_reduction.mean()/(reference_reduction.mean()+d.mean())),
                'preferred_side': 'Tolerance for cost ratio above break-even; ordinary below; equality ties',
                'scope': 'Illustrative synthetic mixture; not estimated prevalence or clinical cost-effectiveness'})

    # Entire predeclared post hoc grid is reported; no optimum is selected.
    grid_rows = []
    for m in plan['assurance_grid']['calibration_budgets']:
        source = np.sort(cal_scores[:m])
        ordinary_k = int(np.ceil((m+1)*(1-alpha)-1e-12))
        ordinary_q = float(source[ordinary_k-1]) if ordinary_k <= m else np.inf
        ordinary_base = base_scores > ordinary_q
        ordinary_detection = {p: (s > ordinary_q).mean() for p, s in perturbed_scores.items()}
        settings = [('ordinary', None, ordinary_k)]
        settings += [('tolerance', delta, first_tolerance_rank(m, alpha, delta))
                     for delta in plan['assurance_grid']['deltas']]
        for method, delta, k in settings:
            finite = k <= m
            q = float(source[k-1]) if finite else np.inf
            base = base_scores > q
            rec = {'alpha': alpha, 'm': m, 'method': method, 'nominal_delta': delta,
                   'nominal_calibration_assurance': None if delta is None else 1-delta,
                   'selected_rank': k, 'threshold': q, 'finite_threshold': finite,
                   'exact_calibration_violation_probability': float(binom.sf(k-1, m, 1-alpha)) if finite else 0.,
                   'exact_mean_reference_risk': (m+1-k)/(m+1) if finite else 0.,
                   'exact_risk_95th_percentile': float(beta.ppf(.95, m+1-k, k)) if finite else 0.,
                   'minimum_m_for_finite_tolerance_threshold': None if delta is None else int(math.ceil(math.log(delta)/math.log(1-alpha))),
                   'reference_n': n, 'heldout_reference_alerts': int(base.sum()),
                   'heldout_reference_rate': float(base.mean()),
                   'reference_alert_reduction_vs_same_m_ordinary': int(ordinary_base.sum()-base.sum()),
                   'reference_rate_reduction_vs_same_m_ordinary': float(ordinary_base.mean()-base.mean()),
                   'full_budget_ordinary_threshold': q_ordinary,
                   'same_budget_ordinary_threshold': ordinary_q,
                   'interpretation': 'Post hoc reuse; no method selection or new certification claim'}
            for pattern, s in perturbed_scores.items():
                rate = float((s > q).mean())
                full_ordinary_rate = float((s > q_ordinary).mean())
                rec[pattern+'_3sd_response'] = rate
                rec[pattern+'_loss_vs_same_m_ordinary'] = float(ordinary_detection[pattern]-rate)
                rec[pattern+'_loss_vs_full_m199_ordinary'] = full_ordinary_rate-rate
            grid_rows.append(rec)

    results = HERE/'results'
    results.mkdir(exist_ok=True)
    detail.to_csv(results/'paired_participant_outcomes.csv', index=False)
    pd.DataFrame(sign_rows).to_csv(results/'signed_perturbation_outcomes.csv', index=False)
    pd.DataFrame(summary_rows).to_csv(results/'paired_detection_costs.csv', index=False)
    pd.DataFrame(cost_rows).to_csv(results/'illustrative_expected_costs.csv', index=False)
    grid = pd.DataFrame(grid_rows)
    grid.to_csv(results/'assurance_budget_grid.csv', index=False)
    grid.query('m == 199').to_csv(results/'assurance_grid_m199.csv', index=False)
    (results/'paired_reference_reduction.json').write_text(json.dumps(clean(reference), indent=2, allow_nan=False))
    # Verify this read-only extension did not touch any source input.
    for rel, digest in plan['input_sha256'].items():
        assert sha(study/rel) == digest, f'Input changed during extension: {rel}'
    original_budget = pd.read_csv(r/'calibration_budget_results.csv')
    for _, row in original_budget.query("alpha == .05 and method in ['max_cp','max_tol']").iterrows():
        method = 'ordinary' if row.method == 'max_cp' else 'tolerance'
        rows = grid[(grid.m == row.m) & (grid.method == method)]
        if method == 'tolerance':
            rows = rows[np.isclose(rows.nominal_delta, .05)]
        assert len(rows) == 1
        actual = rows.iloc[0]
        assert int(actual.selected_rank) == int(row['rank'])
        np.testing.assert_allclose(actual.threshold, row.threshold, rtol=0, atol=1e-12)
        assert int(actual.heldout_reference_alerts) == int(row.flagged)
        np.testing.assert_allclose(actual.diffuse_alpha_3sd_response, row.diffuse3sd_flag_rate, rtol=0, atol=1e-14)
    for m, group in grid[grid.method == 'tolerance'].groupby('m'):
        group = group.sort_values('nominal_delta', ascending=False)
        assert np.all(np.diff(group.selected_rank) >= 0)
        assert np.all(group.exact_calibration_violation_probability <= group.nominal_delta+1e-14)
        for response in ['heldout_reference_alerts', 'diffuse_alpha_3sd_response', 'sparse_alpha_3sd_response']:
            assert np.all(np.diff(group[response]) <= 1e-14)
    completion = {'completed_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'post_hoc': True, 'independent_validation': False,
        'input_hashes_unchanged': True, 'bootstrap_seed': plan['uncertainty']['bootstrap_seed'],
        'bootstrap_repeats': repeats, 'independent_participants': n,
        'reference': reference, 'paired_detection_costs': summary_rows,
        'plan_sha256': sha(plan_path), 'code_sha256': sha(__file__),
        'original_results_reproduced': 'Baseline flags, both sign-averaged 3-SD outcomes, all alpha=.05 maximum budget rows',
        'checks': 'No reverse nested events, no duplicate participants, correct saved-mask score equality, original budget results reproduced, all delta ranks/bounds/monotone threshold responses checked',
        'runtime': {'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__},
        'outputs_sha256': {str(p.relative_to(HERE)): sha(p) for p in sorted(results.glob('*'))}}
    (HERE/'completion_record.json').write_text(json.dumps(clean(completion), indent=2, allow_nan=False))
    print('REFERENCE', json.dumps(clean(reference)))
    print('\nPAIRED LOSS\n'+pd.DataFrame(summary_rows).to_string(index=False))
    print('\nCOST\n'+pd.DataFrame(cost_rows).to_string(index=False))
    display = ['method','nominal_delta','selected_rank','threshold','exact_calibration_violation_probability',
        'exact_mean_reference_risk','heldout_reference_alerts','diffuse_alpha_3sd_response',
        'sparse_alpha_3sd_response','diffuse_alpha_loss_vs_same_m_ordinary','sparse_alpha_loss_vs_same_m_ordinary']
    print('\nM199 GRID\n'+grid.query('m == 199')[display].to_string(index=False))
    print('\nCompleted without changing original study inputs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--study-root', type=Path, default=HERE.parent/'aimh_complete')
    args = parser.parse_args()
    main(args.study_root.resolve())
