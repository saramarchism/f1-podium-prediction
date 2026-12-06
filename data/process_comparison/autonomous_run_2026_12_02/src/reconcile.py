"""Reconcile FIA document facts to the supplied immutable IDs and cutoff contract."""
import argparse
from datetime import datetime, time, timedelta, timezone
import json
from pathlib import Path
import re
import unicodedata
from zoneinfo import ZoneInfo

from project import dump, grouped, load_json, read_csv, split_for, verify_inputs

CIRCUIT_ZONES = {
    1: "Australia/Melbourne", 3: "Asia/Bahrain", 4: "Europe/Madrid",
    5: "Europe/Istanbul", 6: "Europe/Monaco", 7: "America/Toronto",
    9: "Europe/London", 10: "Europe/Berlin", 11: "Europe/Budapest",
    13: "Europe/Brussels", 14: "Europe/Rome", 15: "Asia/Singapore",
    17: "Asia/Shanghai", 18: "America/Sao_Paulo", 20: "Europe/Berlin",
    21: "Europe/Rome", 22: "Asia/Tokyo", 24: "Asia/Dubai",
    32: "America/Mexico_City", 34: "Europe/Paris", 39: "Europe/Amsterdam",
    69: "America/Chicago", 70: "Europe/Vienna", 71: "Europe/Moscow",
    73: "Asia/Baku", 75: "Europe/Lisbon", 76: "Europe/Rome",
    77: "Asia/Riyadh", 78: "Asia/Qatar", 79: "America/New_York",
    80: "America/Los_Angeles",
}
ARCHIVE_ZONE = ZoneInfo("Europe/Paris")
TEAM_PATTERNS = {
    "mercedes": r"mercedes",
    "red_bull": r"red bull racing",
    "ferrari": r"ferrari",
    "mclaren": r"mclaren",
    "renault": r"renault",
    "alpine": r"alpine",
    "toro_rosso": r"toro rosso",
    "alphatauri": r"alpha\s*tauri",
    "rb": r"racing bulls|\brb\b",
    "sauber": r"sauber",
    "alfa": r"alfa romeo|alta romeo",
    "haas": r"haas",
    "racing_point": r"racing point",
    "aston_martin": r"aston martin(?! red bull)",
    "williams": r"williams",
}


def basic(text):
    return "".join(char for char in unicodedata.normalize("NFKD", text).casefold()
                   if not unicodedata.combining(char))


def archive_stamp(doc):
    stamp = datetime.strptime(doc["published"], "%d.%m.%y %H:%M CET").replace(tzinfo=ARCHIVE_ZONE)
    epoch = doc["archive_sort_key"]
    if epoch and abs(stamp.timestamp() - epoch) > 61:
        # Keep the actual time encoded by the archive if its minute or DST fold differs.
        candidate = datetime.fromtimestamp(epoch, timezone.utc).astimezone(ARCHIVE_ZONE)
        if candidate.replace(tzinfo=None) != stamp.replace(tzinfo=None):
            raise ValueError("Archive display disagrees with timestamp key")
        stamp = candidate
    return stamp


def metadata(cover, zone):
    number = re.search(r"(?mi)^Document\s*:?\s*(\d+)", cover)
    date = re.search(r"(?mi)^Date\s*:?\s*(\d{1,2}\s+[A-Za-z]+\s+20\d\d)", cover)
    clock = re.search(r"(?mi)^Time\s*:?\s*(\d\d?[:h.]\d\d)", cover)
    if not (number and date and clock):
        raise ValueError("Issue date, time or document number was not extracted")
    date_text = " ".join(date[1].split())
    clock_text = re.sub("[h.]", ":", clock[1])
    for pattern in ("%d %B %Y %H:%M", "%d %b %Y %H:%M"):
        try:
            return number[1], datetime.strptime(f"{date_text} {clock_text}", pattern).replace(tzinfo=zone)
        except ValueError:
            continue
    raise ValueError("Issue date or timestamp could not be parsed")


def section(line, current):
    if re.match(r"^\W*(?:not class(?:ified)?\b|not cl\b|not ci\b|unclassified)", line, re.I):
        return "unclassified"
    if re.match(r"^\W*(?:disqualified|excluded)", line, re.I):
        return "disqualified"
    if re.match(r"^\W*(?:did not start|dns|not started)", line, re.I):
        return "did_not_start"
    if re.match(r"^\W*withdrawn", line, re.I):
        return "withdrawn"
    if re.match(r"^\W*(?:pole pos|(?:overall )?faste|notes|penalties|timekeeper|\* penalties)", line, re.I):
        return "end"
    return current


def parse_table(text, anchors, drivers, constructors):
    roster = []
    issues = []
    started = False
    current = "ranked"
    for line in text.splitlines():
        folded = basic(line).strip()
        if re.search(r"\bno\s+driver\b", folded) and ("entrant" in folded or "nat" in folded):
            started = True
            continue
        if not started:
            continue
        current = section(folded, current)
        if current == "end":
            break
        fields = re.match(r"^(\d{1,2})\s+(?:(\d{1,2})\s+)?(.+)$", folded)
        if not fields:
            # OCR can drop the leftmost numeric columns. Keep this detectable.
            if any(re.search(rf"\b{re.escape(basic(d['surname']))}\b", folded)
                   for d in drivers.values()) and not re.search("lap|stewards", folded):
                issues.append("Unparsed driver row")
            continue
        first, second, rest = fields.groups()
        rank = int(first) if second and current == "ranked" else None
        number = second or first
        matches = [anchor for anchor in anchors.get(number, [])
                   if re.search(rf"\b{re.escape(basic(drivers[anchor['driverId']]['surname']))}\b", rest)]
        if len(matches) != 1:
            issues.append(f"No unique identity for car {number}")
            continue
        anchor = matches[0]
        team_id = anchor["constructorId"]
        team_ref = constructors[team_id]["constructorRef"]
        if not re.search(TEAM_PATTERNS.get(team_ref, re.escape(team_ref)), rest):
            issues.append(f"Could not match official entrant to constructor {team_id}")
            continue
        if current == "ranked" and rank is None:
            issues.append("Ranked table row without a readable rank")
            # A race snapshot can still corroborate participation even when the rank got lost.
            status = "unread_rank"
        elif current == "unclassified" and re.search(r"\b(?:no time|dns)\b", rest):
            status = "no_time"
        else:
            status = current
        roster.append(dict(rank=rank, driver_id=anchor["driverId"], constructor_id=team_id,
                           status=status, car_number=number,
                           retired=bool(status == "unclassified" and re.search(r"\bDNF\b", line))))
    if not started:
        issues.append("No classification table found")
    if len({row["driver_id"] for row in roster}) != len(roster):
        issues.append("A driver was parsed twice")
    return roster, sorted(set(issues))


def snapshot(race_id, kind, version, item, zone, work, ocr, anchors, drivers, constructors):
    stem = f"{race_id}-{kind}-{version}"
    pages = list(sorted(work.glob(f"{stem}.page*.txt")))
    if not pages:
        return {"issue": "FIA PDF unavailable", "source": item}
    try:
        stamp = archive_stamp(item).astimezone(zone)
        number, issued = metadata(pages[0].read_text(), zone)
        delay = (stamp - issued).total_seconds() / 60
        if not -1 <= delay <= 360:
            raise ValueError(f"Unresolved archive and printed issue-time difference ({delay:g} min)")
        if (match := re.search(r"(?i)\bdoc\s*(\d+)", item["title"])) and match[1] != number:
            raise ValueError("Printed document number disagrees with archive title")
    except ValueError as error:
        return {"issue": str(error), "source": item}
    scanned = any(page.stem in ocr for page in pages)
    text = "\n".join(ocr.get(page.stem, page.read_text()) for page in pages)
    roster, issues = parse_table(text, anchors, drivers, constructors)
    return dict(source=item, document_number=number, issued_local=issued.isoformat(),
                published_local=stamp.isoformat(), extraction="OCR" if scanned else "PDF text",
                roster=roster, table_issues=issues)


def indexed_snapshot(item, indexed, zone, anchors, drivers, constructors):
    if not indexed or "rows" not in indexed:
        return None
    if indexed["url"].split("#", 1)[0] != item["url"]:
        raise ValueError("Indexed result is for a different version")
    try:
        stamp = archive_stamp(item).astimezone(zone)
        clock = time.fromisoformat(indexed["printed_time"])
        issues = []
        possible_issues = [datetime.combine(stamp.date() - timedelta(days=offset), clock, tzinfo=zone)
                           for offset in (0, 1)]
        times = [value for value in possible_issues
                 if -60 <= (stamp - value).total_seconds() <= 21600]
        if len(times) != 1:
            raise ValueError("Indexed printed time disagrees with archive publication")
        number = indexed["document_number"]
        if (match := re.search(r"(?i)\bdoc\s*(\d+)", item["title"])) and match[1] != number:
            raise ValueError("Indexed document number disagrees with archive title")
        roster = []
        for raw in indexed["rows"]:
            match_line = f"{raw['name']} {raw['team']}"
            matched = [entry for entry in anchors.get(raw["car"], [])
                       if re.search(rf"\b{re.escape(basic(drivers[entry['driverId']]['surname']))}\b",
                                    basic(match_line))]
            if len(matched) != 1:
                issues.append(f"No unique identity for indexed car {raw['car']}")
                continue
            entry = matched[0]
            team = constructors[entry["constructorId"]]["constructorRef"]
            if not re.search(TEAM_PATTERNS.get(team, re.escape(team)), basic(raw["team"])):
                issues.append(f"Could not match indexed entrant {raw['team']} to {team}")
                continue
            row = dict(rank=raw["rank"], driver_id=entry["driverId"],
                       constructor_id=entry["constructorId"], status=raw["status"],
                       car_number=raw["car"])
            if "laps" in raw:
                row["published_laps"] = raw["laps"]
            if raw.get("retired"):
                row["retired"] = True
            if "source" in raw:
                row["supplemental_source"] = raw["source"]
            roster.append(row)
        if len({row["driver_id"] for row in roster}) != len(roster):
            issues.append("A driver was parsed twice")
        return dict(source=item, indexed_source=indexed["url"], document_number=number,
                    issued_local=times[0].isoformat(), published_local=stamp.isoformat(),
                    extraction="Search-indexed classification table", roster=roster,
                    table_issues=issues)
    except ValueError as error:
        return {"issue": str(error), "source": item}


def cutoff(race, index, q, zone, start):
    if "published_local" not in q:
        return None, "First final qualifying publication or document unavailable"
    try:
        dates = {archive_stamp(doc).astimezone(zone).date()
                 for doc in index["provisional_qualifying"]}
    except ValueError:
        return None, "Could not normalize provisional qualifying timestamp"
    if len(dates) != 1:
        return None, "Actual local qualifying date unresolved in the provisional archive"
    q_date = dates.pop()
    actual_race_date = datetime.fromisoformat(race["date"]).date()
    q_stamp = datetime.fromisoformat(q["published_local"])
    if q_date > actual_race_date:
        return None, "Qualifying date is after recorded race date"
    if q_stamp.date() != q_date or q_date == actual_race_date:
        if start and start["date"] == race["date"]:
            earliest = datetime.fromisoformat(f"{start['date']}T{start['lower_bound']}").replace(tzinfo=zone)
            if q_stamp < earliest:
                return q_stamp, None
        return None, "Post-midnight or same-day case requires corroborated actual race-start time"
    return datetime.combine(q_date, time.max, tzinfo=zone), None


def podium(rows):
    top = sorted((row for row in rows if row["rank"] in (1, 2, 3)),
                 key=lambda row: row["rank"])
    if [row["rank"] for row in top] != [1, 2, 3] or len({row["driver_id"] for row in top}) != 3:
        return []
    return top


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("ocr", type=Path)
    args = parser.parse_args()
    verify_inputs()
    drivers = {row["driverId"]: row for row in read_csv("data/raw/drivers.csv")}
    constructors = {row["constructorId"]: row for row in read_csv("data/raw/constructors.csv")}
    races = sorted((r for r in read_csv("data/raw/races.csv") if 2019 <= int(r["year"]) <= 2025),
                   key=lambda r: (r["year"], int(r["round"])))
    qualifying = grouped(read_csv("data/raw/qualifying.csv"), "raceId")
    results = grouped(read_csv("data/raw/results.csv"), "raceId")
    index = load_json("evidence/document_index.json")
    local_dates = load_json("evidence/local_race_dates.json")
    indexed = {(row["race_id"], row["kind"], row["url"].split("#", 1)[0]): row
               for row in load_json("evidence/indexed_classifications.json")}
    starts = load_json("evidence/race_start_evidence.json")
    ocr = {Path(value["path"]).stem: value["text"]
           for item in args.ocr.read_text().splitlines() if "text" in (value := json.loads(item))}
    history = []
    extracts = []
    for race in races:
        race_id = race["raceId"]
        if race_id in local_dates:
            race = dict(race, date=local_dates[race_id]["local_date"])
        zone = ZoneInfo(CIRCUIT_ZONES[int(race["circuitId"])])
        docs = index.get(race_id, {})
        raw_q, raw_r = qualifying[race_id], results[race_id]
        raw_by_kind = {"qualifying": raw_q + raw_r, "race": raw_r}
        event = dict(race_id=race_id, year=int(race["year"]), round=int(race["round"]),
                     race=race["name"], race_date=race["date"], split=split_for(int(race["year"])),
                     timezone=zone.key, qualifying_versions=[], race_versions=[])
        for kind in raw_by_kind:
            # Numbers only index within the same official classification and are cross-checked
            # against the printed surname and entrant before assigning stable IDs.
            deduplicated = {(row["number"], row["driverId"], row["constructorId"]): row
                            for row in raw_by_kind[kind]}
            anchors = grouped(deduplicated.values(), "number")
            for version, doc in enumerate(docs.get(kind, []), start=1):
                official = snapshot(race_id, kind, version, doc, zone, args.work, ocr,
                                    anchors, drivers, constructors)
                if official.get("issue") == "FIA PDF unavailable":
                    found = indexed.get((race_id, kind, doc["url"]))
                    official = indexed_snapshot(doc, found, zone, anchors, drivers, constructors) or official
                event[f"{kind}_versions"].append(official)
        q = next(iter(event["qualifying_versions"]), {})
        event_cutoff, timing_issue = cutoff(race, docs, q, zone, starts.get(race_id))
        reasons = []
        if timing_issue:
            reasons.append(timing_issue)
        ranks = sorted(row["rank"] for row in q.get("roster", []) if row["rank"] is not None)
        if not ranks or ranks != list(range(1, len(ranks) + 1)) or len(ranks) < 3 or q.get("table_issues"):
            reasons.append("First final qualifying roster or ranks were not fully reconciled")
        else:
            event["roster"] = [row for row in q["roster"]
                               if row["status"] not in ("withdrawn", "did_not_start")]
            raw_ranks = {row["driverId"]: int(row["position"]) for row in raw_q}
            fan_ranks = {row["driver_id"]: row["rank"] for row in q["roster"]}
            event["raw_qualifying_discrepancies"] = [
                dict(driver_id=driver, raw_present=driver in raw_ranks,
                     official_present=driver in fan_ranks, raw_rank=raw_ranks.get(driver),
                     official_rank=fan_ranks.get(driver))
                for driver in sorted(fan_ranks.keys() | raw_ranks.keys())
                if (driver in fan_ranks) != (driver in raw_ranks) or
                fan_ranks.get(driver) != raw_ranks.get(driver)]
        latest = next(iter(reversed(event["race_versions"])), {})
        raw_podium = [row["driverId"] for row in sorted(
            (row for row in raw_r if row["position"] in ("1", "2", "3")),
            key=lambda row: int(row["position"]))]
        official_podium = [row["driver_id"] for row in podium(latest.get("roster", []))]
        if latest.get("table_issues") and raw_podium != official_podium:
            official_podium = []
        if len(set(raw_podium)) != 3:
            reasons.append("Race target does not contain three unique classified podium members")
        event["target_reconciliation"] = ("official_match" if raw_podium == official_podium
                                          else "official_correction" if official_podium
                                          else "raw_only")
        event["actual"] = official_podium or raw_podium
        if "roster" in event:
            event["actual_outside_cutoff_roster"] = sorted(set(event["actual"]) -
                                                         {r["driver_id"] for r in event["roster"]})
        if event_cutoff is not None:
            event["cutoff"] = event_cutoff.isoformat()
        event["exclusions"] = reasons
        extracts.append(event)
        first = next(iter(event["race_versions"]), {})
        first_top = podium(first.get("roster", []))
        if first_top and first["published_local"][:10] >= race["date"]:
            raw_by_id = {row["driverId"]: row for row in raw_r}
            found = {row["driver_id"] for row in first["roster"]}
            started = {driver for driver, row in raw_by_id.items()
                       if row["positionText"] not in ("W", "F", "N") and int(row["laps"]) > 0}
            if started <= found and len(found) == len(first["roster"]):
                # Presence on the printed result is required. Positive laps in the raw
                # table corroborate participation for a named unclassified driver.
                participants = [row["driver_id"] for row in first["roster"]
                                if row["status"] in ("ranked", "unread_rank") or
                                (row["status"] in ("disqualified", "unclassified")
                                 and (row.get("retired") or row["driver_id"] in started
                                      or row.get("published_laps", 0) > 0))]
                history.append(dict(race_id=race_id, year=event["year"], race_date=race["date"],
                                    available_at=first["published_local"],
                                    podium=[row["driver_id"] for row in first_top],
                                    podium_teams=[row["constructor_id"] for row in first_top],
                                    participants=participants))
    dump("evidence/event_facts.json", extracts)
    dump("evidence/history.json", history)


if __name__ == "__main__":
    main()
