"""Momentum engine: verified, complete historical versions available at cutoff.

Not connected to uncertified real history. Team history resets every season;
driver history can cross seasons within the explicitly supplied calendar.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from statistics import mean


@dataclass(frozen=True)
class RaceResult:
    driver_id: str
    constructor_id: str
    position: int | None
    status: str


@dataclass(frozen=True)
class ResultVersion:
    race_id: str
    published_at: datetime
    version_id: str
    source_sha256: str
    certified: bool
    rows: tuple[RaceResult, ...]

    def validate(self):
        if self.published_at.tzinfo is None:
            raise ValueError('Publication must include timezone')
        if self.certified is not True:
            raise ValueError('Uncertified historical version')
        if len(self.source_sha256) != 64 or any(c not in '0123456789abcdef' for c in self.source_sha256):
            raise ValueError('Source SHA-256 required')
        if len({r.driver_id for r in self.rows}) != len(self.rows):
            raise ValueError('Duplicate driver in historical version')
        ranked = sorted(r.position for r in self.rows if r.position is not None)
        if len(ranked) < 3 or ranked != list(range(1, len(ranked)+1)):
            raise ValueError('Incomplete/non-contiguous historical classification')
        for r in self.rows:
            if r.status not in {'classified', 'not_classified', 'disqualified', 'did_not_start'}:
                raise ValueError('Unknown official result status')
            if (r.status == 'classified') != (r.position is not None):
                raise ValueError('Missing rank/status semantics conflict')


def _rates(rows):
    ranked = [r.position for r in rows if r.position is not None]
    return dict(mean_classified_finish=mean(ranked) if ranked else None,
                classified_count=len(ranked),
                podium_rate=mean(int(r.position is not None and r.position <= 3) for r in rows) if rows else None,
                unclassified_rate=mean(int(r.position is None) for r in rows) if rows else None)


def build_momentum(inputs, calendar, versions, window=5):
    """Return features/provenance only. Missing prior GP blocks the build.

    calendar: race ID -> (year, round), including excluded prediction GP that
    can supply history. inputs contain no labels. Never fills a history gap by
    pretending that the missing GP did not happen.
    """
    if window < 1:
        raise ValueError('Positive momentum window required')
    if len(set(calendar.values())) != len(calendar):
        raise ValueError('Season/round calendar keys must be unique')
    by_race = defaultdict(list)
    for version in versions:
        if version.race_id not in calendar:
            raise ValueError('History event absent from explicit calendar')
        if version.published_at.tzinfo is None:
            raise ValueError('Publication must include timezone')
        by_race[version.race_id].append(version)
    if len({(r['raceId'], r['driverId']) for r in inputs}) != len(inputs):
        raise ValueError('Duplicate prediction row')
    output = []
    cutoffs = {}
    for row in inputs:
        rid, did, tid = row['raceId'], row['driverId'], row['constructorId']
        cutoff = datetime.fromisoformat(row['cutoff_local'])
        if cutoff.tzinfo is None:
            raise ValueError('Prediction cutoff must include timezone')
        if rid not in calendar:
            raise ValueError('Prediction event absent from calendar')
        if rid in cutoffs and cutoffs[rid] != cutoff:
            raise ValueError('Teammates must share the race cutoff')
        cutoffs[rid] = cutoff
        prior = sorted([key for key in calendar if calendar[key] < calendar[rid]], key=calendar.get)
        selected = []
        for key in prior:
            candidates = [v for v in by_race[key] if v.published_at <= cutoff]
            if not candidates:
                raise ValueError(f'History gap before {rid}: {key}; do not silently skip prior GP')
            latest = max(v.published_at for v in candidates)
            latest_versions = [v for v in candidates if v.published_at == latest]
            if len(latest_versions) != 1:
                raise ValueError('Ambiguous historical version at cutoff')
            version = latest_versions[0]
            version.validate()
            selected.append(version)
        driver = [(v, r) for v in selected for r in v.rows if r.driver_id == did][-window:]
        team_gp = [(v, [r for r in v.rows if r.constructor_id == tid]) for v in selected
                   if calendar[v.race_id][0] == calendar[rid][0] and any(r.constructor_id == tid for r in v.rows)]
        recent_team = team_gp[-window:]
        dr = _rates([r for _, r in driver])
        team_rates = [_rates(rr) for _, rr in recent_team]
        season_rates = [_rates(rr) for _, rr in team_gp]
        def gp_mean(rates, name):
            vals = [r[name] for r in rates if r[name] is not None]
            return mean(vals) if vals else None
        used = {v.race_id: v for v, _ in driver + recent_team + team_gp}
        output.append(dict(raceId=rid, driverId=did,
            driver_recent_mean_classified_finish=dr['mean_classified_finish'],
            driver_recent_podium_rate=dr['podium_rate'],
            driver_recent_unclassified_rate=dr['unclassified_rate'],
            driver_history_count=len(driver), driver_classified_history_count=dr['classified_count'],
            team_recent_mean_classified_finish=gp_mean(team_rates, 'mean_classified_finish'),
            team_recent_podium_rate=gp_mean(team_rates, 'podium_rate'),
            team_recent_unclassified_rate=gp_mean(team_rates, 'unclassified_rate'),
            team_history_gp_count=len(recent_team),
            team_recent_classified_gp_count=sum(r['classified_count'] > 0 for r in team_rates),
            team_recent_entry_count=sum(len(rr) for _, rr in recent_team),
            team_season_podium_rate=gp_mean(season_rates, 'podium_rate'),
            team_season_gp_count=len(team_gp),
            history_raceIds='|'.join(sorted(used, key=calendar.get)),
            history_version_ids='|'.join(used[k].version_id for k in sorted(used, key=calendar.get)),
            history_latest_publication=max((v.published_at for v in used.values()), default=None)))
    return output
