"""Describe held-out validation errors; never infer causes or change admission."""
import json
import pandas as pd
from podium_model import top_three
from verified_momentum import ROOT, sha, verify_freeze

OUT = ROOT/'results/momentum_comparison_v1'


def main():
    selection = verify_freeze('data/freezes/2019_2025_model_selection_v1.json')
    variant = selection['selected_variant']
    selected_file = f'results/momentum_comparison_v1/{variant}_validation_predictions.csv'
    base_file = 'results/momentum_comparison_v1/qualifying_validation_predictions.csv'
    selected = pd.read_csv(ROOT/selected_file, dtype={'raceId':str,'driverId':str})
    base = pd.read_csv(ROOT/base_file, dtype={'raceId':str,'driverId':str})
    if not top_three(selected).astype(int).eq(selected['top3_pick']).all():
        raise ValueError('Saved selected picks differ from probabilities')
    comparison = selected.merge(base[['raceId','driverId','top3_pick']],on=['raceId','driverId'],
        validate='one_to_one',how='outer',indicator=True,suffixes=('','_baseline'))
    if len(comparison) != len(selected) or not comparison['_merge'].eq('both').all():
        raise ValueError('Prediction comparison population mismatch')
    comparison = comparison.drop(columns='_merge')
    races = pd.read_csv(ROOT/'data/raw/races.csv',dtype=str)[['raceId','name']]
    drivers = pd.read_csv(ROOT/'data/raw/drivers.csv',dtype=str)
    drivers['driver'] = drivers['forename']+' '+drivers['surname']
    comparison = comparison.merge(races,on='raceId',validate='many_to_one',how='left').merge(
        drivers[['driverId','driver']],on='driverId',validate='many_to_one',how='left')
    if comparison[['name','driver']].isna().any().any() or len(comparison)!=len(selected):
        raise ValueError('Display identity join lost rows')
    comparison['error_type'] = [
        'correct_podium' if y and p else 'missed_podium' if y else 'false_positive' if p else 'correct_non_podium'
        for y,p in zip(comparison['podium'],comparison['top3_pick'])]
    comparison.to_csv(OUT/'validation_driver_error_details.csv',index=False)
    rows=[]
    for rid, group in comparison.groupby('raceId',sort=False):
        def names(mask):
            return '; '.join(group.loc[mask,'driver'])
        y=group['podium'].eq(1); p=group['top3_pick'].eq(1); b=group['top3_pick_baseline'].eq(1)
        hits=int((y&p).sum()); baseline_hits=int((y&b).sum())
        rows.append(dict(raceId=rid,year=int(group['year'].iloc[0]),race=group['name'].iloc[0],
            predicted_members=names(p),actual_members=names(y),missed_members=names(y&~p),
            false_positive_members=names(~y&p),podium_hits=hits,baseline_hits=baseline_hits,
            hit_difference=hits-baseline_hits))
    per_race=pd.DataFrame(rows)
    per_race.to_csv(OUT/'validation_race_error_details.csv',index=False)
    counts = dict(races=len(per_race), selected_hits=int(per_race['podium_hits'].sum()),
        baseline_hits=int(per_race['baseline_hits'].sum()), improved_races=int(per_race['hit_difference'].gt(0).sum()),
        worsened_races=int(per_race['hit_difference'].lt(0).sum()),unchanged_races=int(per_race['hit_difference'].eq(0).sum()),
        exact_podium_races=int(per_race['podium_hits'].eq(3).sum()),
        false_positives=int(comparison['error_type'].eq('false_positive').sum()),
        missed_podium_drivers=int(comparison['error_type'].eq('missed_podium').sum()))
    summary = dict(generator='src/68_analyze_momentum_validation.py',selected_variant=variant,
        counts=counts,test_labels_used=False,test_performance_evaluated=False,
        explanatory_causes_verified=False,human_metric_check_completed=False,
        input_sha256={f:sha(f) for f in [selected_file,base_file,'data/freezes/2019_2025_model_selection_v1.json']})
    report=['# Momentum model: validation error analysis','', 'Generator: src/68_analyze_momentum_validation.py.','',
        f"Selected model: {variant}. Correct podium memberships: {counts['selected_hits']} of {3*counts['races']} possible; mean {counts['selected_hits']}/{counts['races']} = {counts['selected_hits']/counts['races']:.6f} per GP. All three members recovered in {counts['exact_podium_races']}/{counts['races']} GP. This does not measure exact order.",'',
        f"Compared with qualifying only: {counts['improved_races']} GP improve, {counts['worsened_races']} worsen and {counts['unchanged_races']} are unchanged. Total membership hits: {counts['baseline_hits']} → {counts['selected_hits']}. There are {counts['missed_podium_drivers']} missed podium drivers and {counts['false_positives']} false positives.",'',
        'The detailed CSVs list the named predicted/actual/missed drivers for every validation GP. These are descriptive prediction errors. No cause such as weather, strategy, retirement or model bias is assigned without separate evidence. Source admission and cutoff rules are not revised using them. Selecting the best variant on these same validation GP makes final-test evaluation necessary.', '',
        'For Sara’s independent metric check: open validation_race_error_details.csv, independently count the intersection of predicted_members and actual_members for each GP, sum those counts and divide by the number of GP. Recompute the fraction with an intersection of three. The saved podium_hits column is a comparison value, not a substitute for that independent calculation. This automated script is not described as a completed human check.','',
        'Final-test predictions and performance remain untouched. Output hashes are recorded in error_analysis_summary.json.']
    (OUT/'error_analysis.md').write_text('\n'.join(report)+'\n')
    summary['output_sha256']={f:sha(f) for f in [
        'results/momentum_comparison_v1/validation_driver_error_details.csv',
        'results/momentum_comparison_v1/validation_race_error_details.csv',
        'results/momentum_comparison_v1/error_analysis.md']}
    (OUT/'error_analysis_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(f'Prediction one-to-one and display many-to-one joins: {len(selected)} -> {len(comparison)}; zero drops.')
    print(json.dumps(counts,indent=2))


if __name__ == '__main__':
    main()
