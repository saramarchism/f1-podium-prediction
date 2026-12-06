"""Cached public Jolpica snapshots for the isolated, explicitly unaudited lab."""
import hashlib
import json
import ssl
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen

from verified_momentum import ROOT

BASE='https://api.jolpi.ca/ergast/f1'


class FeedError(ValueError):
    pass


class JolpicaFeed:
    def __init__(self, directory=None, clock=None):
        self.directory=Path(directory) if directory else ROOT/'data/experimental/jolpica'
        self.clock=clock or (lambda:datetime.now(timezone.utc))
        self.lock=threading.RLock()
        self.last_request=0.0

    def _index(self):
        file=self.directory/'index.json'
        return json.loads(file.read_text()) if file.exists() else {}

    def _read(self,record):
        body=(self.directory/record['snapshot_file']).read_bytes()
        if hashlib.sha256(body).hexdigest()!=record['sha256']:raise FeedError('Experimental snapshot hash mismatch.')
        return json.loads(body)

    def _page(self,url,asof=None):
        with self.lock:
            now=self.clock(); index=self._index(); records=index.get(url,[])
            eligible=[r for r in records if datetime.fromisoformat(r['retrieved_at'])<=min(now,asof or now)]
            if eligible:
                last=max(eligible,key=lambda r:r['retrieved_at'])
                age=(now-datetime.fromisoformat(last['retrieved_at'])).total_seconds()
                if age<600 or (asof and now>asof):return self._read(last),last
            if asof and now>asof:
                raise FeedError('No captured API snapshot exists before this race’s cutoff. A late fetch cannot reconstruct it.')
            # One request per second and cache reuse, below the documented burst
            # limit. No retry loop on throttling or network failure.
            time.sleep(max(0,1.0-(time.monotonic()-self.last_request)))
            context=ssl.create_default_context()
            if not ssl.get_default_verify_paths().cafile and Path('/etc/ssl/cert.pem').exists():
                context=ssl.create_default_context(cafile='/etc/ssl/cert.pem')
            self.last_request=time.monotonic()
            try:
                with urlopen(Request(url,headers={'User-Agent':'Sara-F1-Experimental-Project/1.0'}),timeout=15,context=context) as response:
                    body=response.read(4_000_001)
                    if len(body)>4_000_000:raise FeedError('Experimental feed response exceeds the size limit.')
            except HTTPError as exc:
                raise FeedError(f'Jolpica returned HTTP {exc.code}; no automatic retry was made.') from exc
            except (URLError,TimeoutError,OSError) as exc:
                raise FeedError('The public feed is unavailable. No forecast was invented; try again later.') from exc
            try:payload=json.loads(body)
            except (ValueError,UnicodeDecodeError) as exc:raise FeedError('The public feed did not return valid JSON.') from exc
            captured=self.clock()
            self.directory.mkdir(parents=True,exist_ok=True)
            digest=hashlib.sha256(body).hexdigest(); name=digest+'.json'
            if not (self.directory/name).exists():(self.directory/name).write_bytes(body)
            record=dict(source_url=url,retrieved_at=captured.isoformat(),sha256=digest,snapshot_file=name)
            index.setdefault(url,[]).append(record)
            temporary=self.directory/'index.tmp';temporary.write_text(json.dumps(index,indent=2)+'\n')
            temporary.replace(self.directory/'index.json')
            if asof and captured>asof:raise FeedError('The feed was captured after cutoff; it cannot be used for this forecast.')
            return payload,record

    def table(self,year,kind='schedule',round_number=None,asof=None):
        year=int(year)
        if not 2025<=year<=self.clock().year+1:raise FeedError('Experimental season is outside the supported range.')
        if kind not in {'schedule','results','qualifying'}:raise FeedError('Unsupported feed table.')
        if round_number is not None and not 1<=int(round_number)<=30:raise FeedError('Invalid race round.')
        route=str(year)+(f'/{int(round_number)}' if round_number is not None else '')
        if kind!='schedule':route+='/'+kind
        merged={}; sources=[]; offset=0; total=None
        for _ in range(20):
            payload,record=self._page(f'{BASE}/{route}.json?limit=100&offset={offset}',asof)
            try:
                meta=payload['MRData']; count=int(meta['total']); races=meta['RaceTable']['Races']
            except (KeyError,ValueError,TypeError) as exc:raise FeedError('Unexpected public-feed schema.') from exc
            if total is not None and count!=total:raise FeedError('Feed population changed during pagination; refresh later.')
            total=count;sources.append(record)
            for race in races:
                key=(race['season'],race['round'])
                if int(key[0])!=year:raise FeedError('Feed returned the wrong season.')
                if key not in merged:merged[key]={**race,**({kind.title()+'Results':[]} if kind=='qualifying' else {'Results':[]} if kind=='results' else {})}
                if kind!='schedule':
                    field='QualifyingResults' if kind=='qualifying' else 'Results'
                    merged[key][field].extend(race.get(field,[]))
            offset+=100
            if offset>=total:break
        else:raise FeedError('Experimental feed pagination limit exceeded.')
        return sorted(merged.values(),key=lambda r:int(r['round'])),sources
