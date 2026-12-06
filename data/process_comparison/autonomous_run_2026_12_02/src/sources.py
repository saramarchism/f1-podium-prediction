"""Bounded collection of FIA public documents. The offline analysis reads extracts."""
import argparse
import concurrent.futures
import csv
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import subprocess
import time
import threading
from urllib.parse import quote, urljoin, urlsplit

BASE = "https://www.fia.com"
SEASONS = {2019: 971, 2020: 1059, 2021: 1108, 2022: 2005,
           2023: 2042, 2024: 2043, 2025: 2071}
ARCHIVE = "/documents/championships/fia-formula-one-world-championship-14/season/season-{}-{}"
EVENT_TITLE = re.compile(r'<div class="event-title[^"]*">([^<]+)</div>')
ROW = re.compile(r'<li class="document-row[^"]*">.*?</li>', re.S)
ALIASES = {"Brazilian Grand Prix": "São Paulo Grand Prix",
           "São Paulo Grand Prix": "Brazilian Grand Prix",
           "Mexican Grand Prix": "Mexico City Grand Prix",
           "Mexico City Grand Prix": "Mexican Grand Prix",
           "Saudi Arabian Grand Prix": "Saudi Arabia Grand Prix"}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def retrieve(job, rate_limit):
    key, url, cache = job
    path = cache / key
    metadata = cache / (key + ".json")
    if metadata.exists():
        entry = json.loads(metadata.read_text())
        if entry["url"] != url:
            raise ValueError(f"Cache key {key} has a different URL")
        if "sha256" in entry and sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Cached bytes changed for {key}")
        return entry
    if rate_limit.is_set():
        return {"key": key, "url": url, "error": "Not requested after HTTP 429"}
    entry = {"key": key, "url": url, "access_utc": utc_now()}
    try:
        time.sleep(0.65)
        download = subprocess.run(
            ["curl", "-fLsS", "--max-time", "14", "--max-redirs", "3",
             "--proto", "=https", "--proto-redir", "=https", "--max-filesize", "8388608",
             "--user-agent", "F1 podium research (bounded archive lookup)",
             "--output", str(path), "--write-out", "%{http_code} %{url_effective}", url],
            capture_output=True, text=True, timeout=16,
        )
        status, final_url = download.stdout.split(" ", 1)
        if download.returncode:
            if status == "429":
                rate_limit.set()
            raise ValueError(f"{status} {download.stderr.strip()}")
        if urlsplit(final_url).hostname not in ("www.fia.com", "fia.com"):
            raise ValueError("Unexpected final host")
        data = path.read_bytes()
        if key.endswith(".pdf") and not data.startswith(b"%PDF"):
            raise ValueError("Response is not a PDF")
        entry.update(final_url=final_url, status=int(status), bytes=len(data),
                     sha256=sha256(data).hexdigest())
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        entry["error"] = str(error)
        path.unlink(missing_ok=True)
    metadata.write_text(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def collect(jobs, rate_limit):
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        return list(executor.map(lambda job: retrieve(job, rate_limit), jobs))


def event_options(html):
    select = re.search(r'<select[^>]+id="facetapi_select_facet_form_2">(.*?)</select>', html, re.S)
    if not select:
        return {}
    return {unescape(name.strip()): urljoin(BASE, unescape(path))
            for path, name in re.findall(r'<option value="([^"]+)">([^<]+)</option>', select[1])
            if "/event/" in path}


def filed_documents(html):
    for row in ROW.findall(html):
        url = re.search(r'<a href="([^"]+)"', row)
        title = re.search(r'<div class="title">\s*(.*?)\s*</div>', row, re.S)
        published = re.search(r'Published on\s*<span[^>]*>([^<]+)</span>\s*([^<]*?)\s*<', row)
        unix_key = re.search(r'<li class="document-row key-(\d{10})">', row)
        if url and title:
            yield {"url": urljoin(BASE, quote(unescape(url[1]), safe="/:%?=&")),
                   "title": " ".join(unescape(re.sub(r"<[^>]*>", "", title[1])).split()),
                   "published": " ".join(published.groups()) if published else "",
                   "archive_sort_key": int(unix_key[1]) if unix_key else None}



def classification_docs(html):
    rows = list(filed_documents(html))
    result = {}
    patterns = {
        "qualifying": r"(?<!sprint )final qualifying classification|qualifying final classification",
        "race": r"final race classification|race final classification|race classification.*(?:amend|revis)",
    }
    for kind, pattern in patterns.items():
        matches = [row for row in rows
                   if re.search(pattern, row["title"], re.I)
                   and not re.search(r"provisional|sprint", row["title"], re.I)]
        result[kind] = list({row["url"]: row for row in reversed(matches)}.values())
    result["provisional_qualifying"] = [row for row in rows
        if re.search(r"provisional qualifying classification|qualifying provisional classification",
                     row["title"], re.I) and "sprint" not in row["title"].lower()]
    return result


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--indexes-only", action="store_true")
    args = parser.parse_args()
    cache = args.cache
    cache.mkdir(parents=True, exist_ok=True)
    rate_limit = threading.Event()
    season_entries = collect([(f"season-{year}.html", BASE + ARCHIVE.format(year, key), cache)
                              for year, key in SEASONS.items()], rate_limit)
    year_options = {year: event_options((cache / entry["key"]).read_text())
                    for year, entry in zip(SEASONS, season_entries) if "error" not in entry}
    with Path("data/raw/races.csv").open() as handle:
        races = sorted((r for r in csv.DictReader(handle) if int(r["year"]) in SEASONS),
                       key=lambda r: (r["year"], int(r["round"])))
    indexes = {}
    jobs = []
    for race in races:
        race_id = race["raceId"]
        options = year_options.get(int(race["year"]), {})
        names = (race["name"], ALIASES.get(race["name"], ""), "Formula 1 " + race["name"])
        by_casefold = {name.casefold(): url for name, url in options.items()}
        event = next((by_casefold[name.casefold()] for name in names
                      if name.casefold() in by_casefold), None)
        indexes[race_id] = {"event_url": event}
        if event:
            jobs.append((f"event-{race_id}.html", event, cache))
        else:
            print("No matching FIA event", race_id, race["name"], flush=True)
    if not args.indexes_only:
        for entry in collect(jobs, rate_limit):
            race_id = entry["key"].removeprefix("event-").removesuffix(".html")
            index = indexes[race_id]
            if "error" not in entry:
                html = (cache / entry["key"]).read_text()
                titles = EVENT_TITLE.findall(html)
                if len(titles) != 1:
                    index["index_issue"] = f"Expected one event section, found {len(titles)}"
                else:
                    index.update(classification_docs(html))
                    index["event_title"] = unescape(titles[0])
        dump(Path("evidence/document_index.json"), indexes)
        jobs = []
        for race_id, index in indexes.items():
            for kind in ("qualifying", "race"):
                for version, doc in enumerate(index.get(kind, []), start=1):
                    jobs.append((f"{race_id}-{kind}-{version}.pdf", doc["url"], cache))
        print(f"Retrieving {len(jobs)} classification PDFs", flush=True)
        collect(jobs, rate_limit)
    ledger = [json.loads(p.read_text()) for p in sorted(cache.glob("*.json"))]
    dump(Path("evidence/access_log.json"), ledger)


if __name__ == "__main__":
    main()
