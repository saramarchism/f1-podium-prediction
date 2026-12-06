"""Select on internal temporal folds, check one challenger, refit and freeze."""
import json
import joblib
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits

from model_search_v2 import (ROOT,SPEC,FEATURE_FREEZE,V1_FREEZE,FINAL_FREEZE,baseline,
    load_development,make_model,chronological_fold,predict,choose_candidate,passes_validation_gate)
from momentum_model import features, VARIANTS
from podium_model import make_model as make_reference, features as reference_features
from verified_momentum import sha,verify_freeze

OUT = ROOT/'results/model_search_v2'


def main():
    if (ROOT/FINAL_FREEZE).exists():
        verify_freeze(FINAL_FREEZE)
        print('Final model v2 verified; no repeated search or test scoring.')
        return
    settings = json.loads((ROOT/SPEC).read_text())
    frame,ignored = load_development()
    train = frame[frame['split']=='train'].copy()
    val = frame[frame['split']=='validation'].copy()
    baseline.validate_chronology(train,val)
    OUT.mkdir(exist_ok=True)
    pooled,fold_metrics,artifacts = [],[],[]
    for candidate in settings['candidates']:
        predictions=[]
        for index,definition in enumerate(settings['internal_folds']):
            fit_rows,score_rows = chronological_fold(train,definition)
            print(f"{candidate['id']} fold {index+1}: training filter {len(train)} -> {len(fit_rows)}; score {len(score_rows)}; whole GP only.")
            model = make_model(candidate,settings)
            model.fit(features(fit_rows,'qualifying_driver_team'),fit_rows['podium'])
            pred = predict(model,score_rows)
            predictions.append(pred)
            fold_metrics.append(dict(id=candidate['id'],fold=index+1,train_rows=len(fit_rows),
                train_gp=fit_rows['raceId'].nunique(),score_rows=len(score_rows),**baseline.evaluate(pred)))
        combined = pd.concat(predictions,ignore_index=True)
        if combined.duplicated(['raceId','driverId']).any():
            raise ValueError('Repeated out-of-fold score observation')
        pooled.append(dict(id=candidate['id'],**baseline.evaluate(combined)))
        file=f"results/model_search_v2/{candidate['id']}_internal_predictions.csv"
        combined.to_csv(ROOT/file,index=False);artifacts.append(file)
    winner=choose_candidate(pooled,[c['id'] for c in settings['candidates']])['id']
    incumbent_pred = pd.read_csv(ROOT/'results/momentum_comparison_v1/qualifying_driver_team_validation_predictions.csv',
        dtype={'raceId':str,'driverId':str})
    incumbent_metrics=baseline.evaluate(incumbent_pred)
    candidate=next(c for c in settings['candidates'] if c['id']==winner)
    if winner=='logistic_C1':
        challenger_metrics=incumbent_metrics
        adopted=False
        new_validation_evaluations=0
    else:
        model=make_model(candidate,settings)
        model.fit(features(train,'qualifying_driver_team'),train['podium'])
        pred=predict(model,val)
        file='results/model_search_v2/challenger_validation_predictions.csv'
        pred.to_csv(ROOT/file,index=False);artifacts.append(file)
        challenger_metrics=baseline.evaluate(pred)
        adopted=passes_validation_gate(challenger_metrics,incumbent_metrics)
        new_validation_evaluations=1
    chosen_id=winner if adopted else 'logistic_C1'
    chosen=next(c for c in settings['candidates'] if c['id']==chosen_id)
    # Parameters now fixed. Both deployable models are refit on the same full
    # development period before any test label is accessed for evaluation.
    final_model=make_model(chosen,settings)
    final_model.fit(features(frame,'qualifying_driver_team'),frame['podium'])
    reference=make_reference().fit(reference_features(frame),frame['podium'])
    final_path='models/final_momentum_v2.joblib'
    reference_path='models/final_qualifying_reference_v2.joblib'
    joblib.dump(final_model,ROOT/final_path);joblib.dump(reference,ROOT/reference_path)
    artifacts.extend([final_path,reference_path])
    summary=dict(generator='src/69_bounded_model_search.py',spec_file=SPEC,
        candidates=pooled,fold_metrics=fold_metrics,internal_winner=winner,
        challenger_validation=challenger_metrics,incumbent_validation=incumbent_metrics,
        challenger_adopted=adopted,selected_configuration=chosen,
        new_validation_evaluations=new_validation_evaluations,
        final_fit_rows=len(frame),final_fit_gp=frame['raceId'].nunique(),
        final_fit_years=sorted(frame['year'].unique().tolist()),ignored_test_rows=ignored,
        test_labels_used=False,test_performance_evaluated=False,seed=settings['seed'],
        sklearn_version=sklearn.__version__,feature_allowlist=VARIANTS['qualifying_driver_team'],
        source_selection_changed=False,search_stopped=True)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    report=['# Bounded model improvement before final test','', 'Generator: src/69_bounded_model_search.py.','',
        'Sara requested one limited improvement cycle before test. The complete specification was saved in data/model_spec_momentum_v2.json before searching. Existing v1 freezes are preserved. No new features, source repairs, race exclusions or cutoff changes.', '',
        'Seven configurations: three regularisation strengths for logistic regression and four shallow histogram gradient boosting configurations. Internal expanding season folds: 2019 → 2020 and 2019–2020 → 2021. All drivers of a GP stay together. Every imputer/scaler is fitted only on its fold training rows. Boosting early stopping is disabled to avoid an implicit random holdout. The pooled primary metric weights GP equally, with Brier and candidate order as tie breakers. Folds share historical structure and are not independent replications.', '',
        '| Configuration | Internal mean hits / 3 | Brier | Log loss |','|---|---:|---:|---:|']
    for r in pooled:
        report.append(f"| {r['id']} | {r['mean_podium_hits_out_of_3']:.3f} | {r['brier']:.4f} | {r['log_loss']:.4f} |")
    report += ['',f"Internal winner: **{winner}**. New validation challenger evaluations: {new_validation_evaluations}. Challenger accepted: {adopted}. Final fixed configuration: **{chosen_id}**.", '',
        f"Validation mean hits / Brier — candidate: {challenger_metrics['mean_podium_hits_out_of_3']:.3f} / {challenger_metrics['brier']:.4f}; incumbent: {incumbent_metrics['mean_podium_hits_out_of_3']:.3f} / {incumbent_metrics['brier']:.4f}. Only this comparison was allowed; no alternative candidate is tried if it fails.", '',
        f"After fixing the configuration, selected model and qualifying-only reference were refitted on the same {summary['final_fit_gp']} GP / {len(frame)} development rows (2019–2023). This uses validation labels for the final fit only after selection; test remains untouched. Final test estimates this refitted predictor, rather than the earlier 56-GP fitted model.", '',
        'No further model selection is allowed after opening test. Training data remain small in independent GP terms and the engine/regulation changes are represented only indirectly by results and team season resets. Improved internal CV or validation cannot guarantee final-test improvement. Sequential prior-race predictors are retained with no test retraining.', '',
        'Final model and reference, exact features, specification, source freezes and scoring code are bound in data/freezes/2019_2025_final_model_v2.json before test evaluation.']
    (OUT/'report.md').write_text('\n'.join(report)+'\n')
    files=[SPEC,FEATURE_FREEZE,V1_FREEZE,'src/model_search_v2.py','src/69_bounded_model_search.py',
        'src/70_evaluate_final_test.py','src/momentum_model.py','src/podium_model.py',
        'src/54_train_qualifying_baseline.py','src/67_compare_momentum_models.py',
        'data/derived/2019_2025_momentum_features_v1.csv','data/derived/2019_2025_verified_core_v3.csv',
        'results/momentum_comparison_v1/qualifying_driver_team_validation_predictions.csv',
        'results/model_search_v2/summary.json','results/model_search_v2/report.md',*artifacts]
    freeze=dict(version='final_model_v2',selected_configuration=chosen,model_artifact=final_path,
        reference_artifact=reference_path,features=VARIANTS['qualifying_driver_team'],
        test_performance_evaluated=False,final_fit_gp=summary['final_fit_gp'],
        final_fit_rows=len(frame),source_sha256={f:sha(f) for f in files})
    (ROOT/FINAL_FREEZE).write_text(json.dumps(freeze,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in {'fold_metrics','feature_allowlist'}},indent=2))


if __name__=='__main__':
    with threadpool_limits(limits=1):
        main()
