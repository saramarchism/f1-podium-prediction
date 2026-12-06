"""Check representative retained native PDFs and local source captures."""
import csv
from datetime import datetime
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]


def rows(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def pdf(path):
    return "\n".join(page.extract_text() for page in PdfReader(ROOT / path).pages).replace("\xa0", " ")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def publication(path, zone):
    match = re.search(r'property="article:published_time" content="([^"]+)"', read(path))
    return datetime.fromisoformat(match[1]).astimezone(ZoneInfo(zone))


def main():
    inputs = rows("data/derived/2019_2025_verified_inputs_v3.csv")
    history = {record["raceId"]: record
               for record in json.loads(read("data/derived/2019_2025_historical_versions_v1.json"))["versions"]}
    by_key = {(r["raceId"], r["driverId"]): r for r in inputs}
    bahrain = next(r for r in inputs if r["raceId"] == "1121")
    text = pdf(bahrain["classification_file"])
    require("Time 22:45" in text and "1 1 Max VERSTAPPEN" in text, "Bahrain FIA table")
    index = read("data/official/extended/1121/index.html")
    after = index.split("2024 Bahrain Grand Prix - Final Qualifying Classification.pdf", 1)[1][:3500]
    require(re.search(r"01\.03\.24\s+20:46", after), "Bahrain index publication")
    require(bahrain["cutoff_local"] == "2024-03-01T23:59:59.999999+03:00", "Bahrain cutoff")

    sao = by_key["1141", "830"]
    recovery = "data/official/season_2024_recovery/"
    text = pdf(sao["classification_file"])
    require("12 1 Max VERSTAPPEN" in text and sao["qualifying_position"] == "12", "Qualifying versus grid")
    index = read(recovery + "1141_index_extra_9.html")
    require(index.count("Doc 57 - Final Qualifying Classification") == 1, "São Paulo final title")
    local = publication(recovery + "1141_node_extra_14.html", "America/Sao_Paulo")
    witness = pdf(recovery + "1141_witness_extra_15.pdf")
    require("Time 11:56" in witness and "Session Reconnaissance Laps" in witness, "Reconnaissance proof")
    require(local.isoformat() == sao["cutoff_local"] and local.hour < 11, "São Paulo cutoff")
    target = pdf("data/official/history_2019_2025/1141_a61126fc48ac.pdf")
    require(all(line in target for line in ("1 1 Max VERSTAPPEN", "2 31 Esteban OCON", "3 10 Pierre GASLY")),
            "São Paulo result podium")

    singapore = next(r for r in inputs if r["raceId"] == "1138")
    local = publication(recovery + "1138_node_extra_3.html", "Asia/Singapore")
    witness = pdf(recovery + "1138_witness_extra_10.pdf")
    require(re.search(r"after\s+17:55\s+and before the start of the race", witness), "Singapore pre-start witness")
    require(local.isoformat() == singapore["cutoff_local"] and local.date().isoformat() >
            singapore["qualifying_day_local"], "Singapore post-midnight exception")

    recovery_2025 = "data/official/season_2025_recovery/"
    spain = next(r for r in inputs if r["raceId"] == "1153")
    require("14 18 Lance STROLL" in pdf(spain["classification_file"]), "Stroll appears in qualifying")
    message = read(recovery_2025 + "stroll_withdrawal.txt")
    require("May 31, 2025 8:29pm UTC" in message and "Stroll will not take part" in message
            and ("1153", "840") not in by_key, "Spain pre-cutoff withdrawal")
    bortoleto = by_key["1165", "864"]
    require("Gabriel Bortoleto" in pdf(recovery_2025 + "saopaulo_entry.pdf")
            and "BORTOLETO" not in pdf(bortoleto["classification_file"]), "Bortoleto native documents")
    absence = read(recovery_2025 + "bortoleto_absence.txt")
    require("Nov 08, 2025 6:29pm UTC" in absence and "missed out on taking part in Qualifying" in absence
            and not bortoleto["qualifying_position"] and bortoleto["qualifying_position_missing"] == "1",
            "Bortoleto missing-rank representation")

    provisional = pdf("data/official/history_2019_2025/1140_c42227c656ff.pdf")
    norris = next(row for row in history["1140"]["payload"]["rows"] if row["driverId"] == "846")
    require("Provisional Race Classification" in provisional and "2 4 Lando NORRIS" in provisional
            and norris["position"] == "2", "Mexico provisional used as such")
    britain_path = "data/official/history_2019_2025/remaining_support/britain_2021_dated_fia_race_report.json"
    britain = json.loads(read(britain_path))["result"]
    require("18.07.21" in britain and "L396: 1 Lewis Hamilton Mercedes" in britain
            and "L415: Max Verstappen Red Bull/Honda 0 Collision" in britain, "FIA dated race report content")
    print(json.dumps({
        "Bahrain 2024": "Final Doc 23 issue 22:45 local; index display 20:46 CET; rank 1 Verstappen.",
        "Sao Paulo 2024": "Doc 57 final, 10:31:20 local node, 11:56 local reconnaissance witness; Verstappen qualifying P12. Race PDF podium Verstappen/Ocon/Gasly.",
        "Singapore 2024": "Final node 00:38:19 local after qualifying day; witness records work after 17:55 before the start.",
        "Spain 2025": "Stroll P14 in FIA final. F1 report dated 20:29 UTC (22:29 local) announced withdrawal on qualifying day; no frozen entrant row.",
        "Sao Paulo 2025": "FIA entry lists Bortoleto, native classification has no printed rank for him, and F1 capture dated 18:29 UTC reports absence from qualifying. Frozen rank stays missing.",
        "Mexico 2024": "Native PDF expressly provisional; sampled Norris P2 matches selected history.",
        "Britain 2021": "Retained dated report contains ranks/status context; did not independently establish a final-PDF timestamp or the exact historical first posting of the report.",
    }, indent=2))


if __name__ == "__main__":
    main()
