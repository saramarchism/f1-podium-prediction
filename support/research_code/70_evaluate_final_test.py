"""One final evaluation of models frozen before any test scoring. Never tune."""
import csv
import json
import joblib
import pandas as pd
from threadpoolctl import threadpool_limits

from model_search_v2 import FINAL_FREEZE, FEATURE_FREEZE, baseline
from momentum_model import features
from podium_model import features as reference_features, top_three
from verified_momentum import ROOT, sha, verify_freeze, HISTORY_FREEZE, INPUT_FREEZE

OUT=ROOT/'results/final_test_v2'
RESULT_FREEZE='data/freezes/2019_2025_final_test_v2.json'


def load_test_labels(path):
    """Only called after fixed-model predictions have been generated."""
    rows=[]
    with path.open(newline='') as stream:
        for row in csv.DictReader(stream):
            if row['split']!='test':
                continue
            if row['input_audit_passed']!='1' or row['target_verified']!='1':
                raise ValueError('Unverified test label/input')
            value=int(row['podium'])
            if value not in {0,1}:
                raise ValueError('Non-binary test target')
            rows.append(dict(raceId=row['raceId'],driverId=row['driverId'],podium=value))
    frame=pd.DataFrame(rows)
    if frame.duplicated(['raceId','driverId']).any() or not frame.groupby('raceId')['podium'].sum().eq(3).all():
        raise ValueError('Invalid test target population')
    return frame


def join_labels(predictions,labels):
    out=predictions.merge(labels,on=['raceId','driverId'],how='outer',validate='one_to_one',indicator=True)
    if len(out)!=len(predictions) or not out['_merge'].eq('both').all():
        raise ValueError('Test prediction/label population mismatch')
    return out.drop(columns='_merge')


def main():
    if (ROOT/RESULT_FREEZE).exists():
        verify_freeze(RESULT_FREEZE)
        print('Final test v2 results verified; no repeated scoring or model fitting.')
        return
    # Verify both direct model pins and original nested source/feature freezes.
    final=verify_freeze(FINAL_FREEZE)
    for path in [HISTORY_FREEZE,INPUT_FREEZE,FEATURE_FREEZE]:
        verify_freeze(path)
    feature_manifest=json.loads((ROOT/FEATURE_FREEZE).read_text())
    all_predictors=pd.read_csv(ROOT/feature_manifest['feature_csv'],dtype=str,keep_default_na=False)
    test=all_predictors[all_predictors['split']=='test'].copy()
    if not test['momentum_verified'].eq('1').all() or test.duplicated(['raceId','driverId']).any():
        raise ValueError('Unverified/duplicate test predictors')
    columns=final['features']
    test[columns]=test[columns].replace('',float('nan')).apply(pd.to_numeric,errors='raise')
    development=all_predictors[all_predictors['split'].isin(['train','validation'])]
    baseline.validate_chronology(development,test)
    if len(development)!=final['final_fit_rows']:
        raise ValueError('Final-fit population changed')
    print(f'Test feature filter: {len(all_predictors)} -> {len(test)}; development {len(development)} excluded from scoring.')
    model=joblib.load(ROOT/final['model_artifact'])
    reference=joblib.load(ROOT/final['reference_artifact'])
    predictions=test[['raceId','driverId','year']].copy()
    predictions['probability']=model.predict_proba(features(test,'qualifying_driver_team'))[:,1]
    predictions['top3_pick']=top_three(predictions).astype(int)
    reference_pred=test[['raceId','driverId','year']].copy()
    reference_pred['probability']=reference.predict_proba(reference_features(test))[:,1]
    reference_pred['top3_pick']=top_three(reference_pred).astype(int)
    # Decisions are complete before the label loader runs. No fitting occurs
    # anywhere in this evaluation script.
    OUT.mkdir(exist_ok=True)
    predictions.to_csv(OUT/'predictions_before_label_join.csv',index=False)
    reference_pred.to_csv(OUT/'reference_predictions_before_label_join.csv',index=False)
    labels=load_test_labels(ROOT/'data/derived/2019_2025_verified_core_v3.csv')
    pred=join_labels(predictions,labels)
    ref=join_labels(reference_pred,labels)
    print(f'Test predictions/labels one-to-one join: {len(predictions)} + {len(labels)} -> {len(pred)}; zero drops.')
    metrics=baseline.evaluate(pred);ref_metrics=baseline.evaluate(ref)
    pred.to_csv(OUT/'predictions.csv',index=False);ref.to_csv(OUT/'reference_predictions.csv',index=False)
    per_race=pred.assign(hit=pred['podium']*pred['top3_pick']).groupby('raceId').agg(podium_hits=('hit','sum'))
    ref_hits=ref.assign(hit=ref['podium']*ref['top3_pick']).groupby('raceId')['hit'].sum()
    per_race['baseline_hits']=ref_hits
    per_race['hit_difference']=per_race['podium_hits']-per_race['baseline_hits']
    per_race.to_csv(OUT/'by_race.csv')
    yearly={year:dict(model=baseline.evaluate(group),reference=baseline.evaluate(ref[ref['year']==year]))
            for year,group in pred.groupby('year')}
    # Names are display lookups only, joined after predictions/scoring.
    drivers=pd.read_csv(ROOT/'data/raw/drivers.csv',dtype=str)
    drivers['driver']=drivers['forename']+' '+drivers['surname']
    races=pd.read_csv(ROOT/'data/raw/races.csv',dtype=str)[['raceId','name']]
    detail=pred.merge(drivers[['driverId','driver']],on='driverId',validate='many_to_one',how='left').merge(
        races,on='raceId',validate='many_to_one',how='left')
    if len(detail)!=len(pred) or detail[['driver','name']].isna().any().any():
        raise ValueError('Test display-name join mismatch')
    detail['error_type']=['correct_podium' if y and p else 'missed_podium' if y else 'false_positive' if p else 'correct_non_podium'
        for y,p in zip(detail['podium'],detail['top3_pick'])]
    detail.to_csv(OUT/'driver_error_details.csv',index=False)
    counts=dict(hits=int(per_race['podium_hits'].sum()),baseline_hits=int(ref_hits.sum()),
        exact_podium_gp=int(per_race['podium_hits'].eq(3).sum()),
        baseline_exact_podium_gp=int(ref_hits.eq(3).sum()),
        missed_podium_drivers=int(detail['error_type'].eq('missed_podium').sum()),
        false_positives=int(detail['error_type'].eq('false_positive').sum()),
        improved_gp=int(per_race['hit_difference'].gt(0).sum()),
        worsened_gp=int(per_race['hit_difference'].lt(0).sum()),
        unchanged_gp=int(per_race['hit_difference'].eq(0).sum()))
    summary=dict(generator='src/70_evaluate_final_test.py',model_freeze=FINAL_FREEZE,
        selected_configuration=final['selected_configuration'],model_metrics=metrics,reference_metrics=ref_metrics,
        by_year=yearly,counts=counts,final_fit_gp=final['final_fit_gp'],final_fit_rows=final['final_fit_rows'],
        evaluated_test_years=sorted(pred['year'].unique().tolist()),
        test_performance_evaluated=True,model_fitting_in_evaluation=False,
        predictions_generated_before_label_join=True,test_used_for_model_selection=False,
        hyperparameters_fixed_before_test=True,post_test_tuning_allowed=False,
        sequential_prior_test_results_used_as_predictors=True,test_refitting=False,
        human_metric_check_completed=False,causes_of_errors_verified=False)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    report=['# Final test: 2024–2025','', 'Generator: src/70_evaluate_final_test.py.','',
        f"Frozen configuration: {final['selected_configuration']['id']}. Both selected model and qualifying-only reference were fitted on {final['final_fit_gp']} development GP / {final['final_fit_rows']} rows (2019–2023) before test. Test: {metrics['races']} GP / {metrics['driver_rows']} rows (2024–2025). No test fitting or tuning.",'',
        '| Predictor | Mean podium hits / 3 | Exact membership | Brier | Log loss |','|---|---:|---:|---:|---:|',
        f"| Qualifying only | {ref_metrics['mean_podium_hits_out_of_3']:.3f} | {ref_metrics['exact_podium_membership_rate']:.1%} | {ref_metrics['brier']:.4f} | {ref_metrics['log_loss']:.4f} |",
        f"| Selected momentum model | {metrics['mean_podium_hits_out_of_3']:.3f} | {metrics['exact_podium_membership_rate']:.1%} | {metrics['brier']:.4f} | {metrics['log_loss']:.4f} |",'',
        f"Membership hits: {counts['hits']} versus {counts['baseline_hits']} of {3*metrics['races']} possible. Full three-member podium: {counts['exact_podium_gp']} versus {counts['baseline_exact_podium_gp']} GP. These metrics do not measure exact first/second/third ordering. Mean-hit improvement: {metrics['mean_podium_hits_out_of_3']-ref_metrics['mean_podium_hits_out_of_3']:+.3f} per GP.",'',
        f"Relative to reference: {counts['improved_gp']} GP improve, {counts['worsened_gp']} worsen, {counts['unchanged_gp']} are unchanged. Selected model misses {counts['missed_podium_drivers']} podium drivers and makes {counts['false_positives']} false-positive picks. Named errors are in driver_error_details.csv; no weather/strategy/retirement cause is assigned without independent evidence.",'',
        '| Year | Momentum mean hits | Reference mean hits | GP |','|---|---:|---:|---:|']
    for year,results in yearly.items():
        report.append(f"| {year} | {results['model']['mean_podium_hits_out_of_3']:.3f} | {results['reference']['mean_podium_hits_out_of_3']:.3f} | {results['model']['races']} |")
    report += ['',
        'The configuration, both fitted artifacts, feature allowlist, source data and this evaluation code were frozen before opening test labels for scoring. Scores are generated first; labels are then joined one-to-one. Independent driver probabilities need not sum to three; top-three membership picks are deterministic.', '',
        'This is sequential forecasting: a later test GP can use results of earlier test GP only after their verified publication. The model stays fixed throughout 2024–2025. Test is now consumed and may not guide further model selection. A subsequent exploratory change would need a genuinely new future holdout for an independent evaluation.', '',
        'Limits: only two test seasons, dependent GP sharing teams/drivers, historical source-policy caveats, missing-rank treatment and season-start cold starts. Recent results are predictive associations, not causal engine/strategy measurements. The final model has more fitting data than the earlier validation candidate, so test/validation differences are not solely a period comparison.', '',
        f"Independent human check pending: recompute intersections from driver_error_details.csv, sum hits in each GP and divide by {metrics['races']}; compare with the generated numerator {counts['hits']}. Script output alone is not Sara’s completed verification."]
    (OUT/'report.md').write_text('\n'.join(report)+'\n')
    files=[FINAL_FREEZE,'src/70_evaluate_final_test.py',*['results/final_test_v2/'+p.name for p in OUT.iterdir() if p.is_file()]]
    freeze=dict(version='final_test_v2',test_consumed=True,no_post_test_tuning=True,
        source_sha256={f:sha(f) for f in sorted(set(files))})
    (ROOT/RESULT_FREEZE).write_text(json.dumps(freeze,indent=2)+'\n')
    (ROOT/'data/active_model.json').write_text(json.dumps(dict(version='final_model_v2',
        model_freeze=FINAL_FREEZE,test_freeze=RESULT_FREEZE,model_artifact=final['model_artifact'],
        selected_configuration=final['selected_configuration'],test_consumed=True),indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    with threadpool_limits(limits=1):
        main()
