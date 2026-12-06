# Run provenance

**Execution date** 2 December 2026 in Europe/Rome. The first verified file inspection occurred around 12:12 CET. The freeze record is timestamped 12:30:02 CET and the held-out evaluation record 12:30:07 CET. Timestamps on source requests are in UTC.

## Prompt

The substantive original prompt is the unchanged [AUTONOMOUS_TASK.md](../AUTONOMOUS_TASK.md). The accompanying chat request was:

> Read AUTONOMOUS_TASK.md and carry out the task autonomously in this folder.
>
> The seven original dataset files are in data/raw/. Their source URLs, revision and hashes are recorded in input_manifest.json.
>
> Do not access the separate guided project or its results. Make routine analytical decisions independently, document them, and complete the deliverables specified in the task.

The follow-up “continua” directed continuation. This run made the task's routine decisions autonomously, including the qualifying reference, history definitions, bounded candidate set, validation criterion, source-recovery bounds, coverage rules, and CLI format. The analyst made the checks described in this folder. No independent review by Sara is recorded.

## Exposed tools and versions

| Component | Metadata |
|---|---|
| Authoring agent | OpenAI Codex desktop, GPT-6 family as exposed in the session. Exact model snapshot, decoding settings and token counts unavailable. |
| Offline model, audit, CLI and checks | CPython 3.14.2 standard library. Logistic regression implemented in `src/project.py`. No runtime LLM. No randomized procedure or seed. |
| PDF extraction | Bundled workspace CPython 3.12.14, pypdfium2 5.13.0 and Pillow 13.0.0. The optional dependency versions are pinned. pypdf 6.21.4 was used for initial inspection. |
| Scanned-sheet OCR | Apple Swift 6.3.3, macOS 26.6.2, build 25G83, and the system Vision framework. Separate Vision model and build identifiers unavailable. The OCR ran during evidence preparation. |
| Public document retrieval | curl 8.7.1 with TLS verification and an access/cache ledger. Codex web search for indexed official evidence. Exact search backend and index version unavailable. |
| Dataset | tracinginsights/RaceData revision `674c2f82601365640fcd9879928365b825291324` from the supplied manifest. No guided-project result was used. |
| Version control | The project folder was not a Git working tree at execution. Commit ID unavailable. |

## Source preparation commands

The normal reproduction starts from the bundled evidence and requires no network. The preparation commands below document the local transforms used on source files. The collection script is supplied for situations with permitted access. Avoid rerunning against a rate-limited archive. Direct-download failures, indexed observations and manual transcriptions of factual rows are recorded in the evidence folder.

```sh
python3 src/sources.py /path/to/permitted-fia-cache
python3 -m pip install -r requirements-evidence.txt
python3 src/extract.py /path/to/permitted-fia-cache /path/to/extraction-work
swiftc src/ocr.swift -o /path/to/fia-ocr
/path/to/fia-ocr /path/to/extraction-work/*.png > /path/to/ocr.jsonl
python3 src/reconcile.py /path/to/extraction-work /path/to/ocr.jsonl
```

The analysis fixes the extracted evidence before fitting and records its SHA-256 in the freeze file. Source checks beyond that freeze are retrospective corroboration only. The original manifest, assignment prompt, code, tests, reports and outputs are covered by the [SHA-256 inventory](artifact_hashes.sha256). The inventory does not include its own checksum.
