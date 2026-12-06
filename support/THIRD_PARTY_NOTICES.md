# Third-party data and source notices

Reviewed on 2 December 2026. Project-authored code and analysis are distinct from third-party data, publications and trademarks. No single licence in this project should be read as relicensing every file. An open-source licence for Sara's own code has not been selected by this review.

## Original RaceData CSV files

The seven unchanged files under `data/raw/` were obtained from [tracinginsights/RaceData on Hugging Face](https://huggingface.co/datasets/tracinginsights/RaceData) at revision `674c2f82601365640fcd9879928365b825291324`. Their URLs and SHA-256 values are in `results/data_manifest.json`.

The publisher's [RaceData repository](https://github.com/TracingInsights/RaceData) declares [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/) and explicitly identifies its Hugging Face mirror. The reviewed repository commit is `fdaf8bc9db917b9e44a6caeb0447282ebccee9f2`; its seven corresponding CSVs match our original files byte for byte. Publisher documentation credits Ergast/Jolpica and the Kaggle datasets by jtrotman. The copied upstream dedication is in `support/LICENSES/RaceData-CC0-1.0.txt`.

The original Hugging Face card has no licence field; the basis recorded here is the same publisher's byte-identical CC0-labelled repository, not a licence inferred from public availability. CC0 concerns rights the affirmer can waive; it does not license unrelated FIA/F1 publications, logos or other parties' rights. Raw files remain unchanged. Our corrected and derived numerical datasets must be identified as project transformations, not unmodified publisher originals or independently CC0-licensed official documents.

## Experimental Jolpica data

Separately captured JSON responses under `data/experimental/jolpica/` originate from the [Jolpica-F1 API](https://api.jolpi.ca/ergast/f1). Its [data terms](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md) identify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The reviewed terms are pinned in the review to commit `b50b29e62580b3926108434ff9f73d6785c1f4c3`.

Credit Jolpica-F1 and retain source endpoint, retrieval time and hash receipts. Original response bodies are not edited; any standalone adapted API dataset must identify its changes and follow the applicable attribution, non-commercial and share-alike terms. These terms apply to the API material, not automatically to unrelated project code. A combined output containing other sources is not wholly relicensed by this notice. The repository's software licence must not be substituted for its API-data terms. API availability/correctness are not guaranteed and access limits still apply.

## FIA and Formula1.com evidence

The [FIA website terms linked from its footer](https://www.fia.com/file/83930/download), particularly section 3, and [Formula1.com legal notices](https://www.formula1.com/en/information/legal-notices.7egvZU48hzrypubGBNcQKt) retain rights over publications and website content and specify limited permitted uses. No general permission to mirror the collected publications has been established.

Do not interpret the source audit, an academic purpose, a private repository or a Blackboard ZIP as blanket permission to republish PDFs, screenshots, full article text, cached HTML or complete OCR/transcriptions. Cite original sources and distinguish factual findings from copied expression. The review does not determine the legal status of every numerical extraction or a particular educational exception. Native evidence stays in the local audit archive unless a relevant permission or other applicable basis is established.

F1, Formula1, FIA and related names/marks belong to their respective owners. The project is an independent student analysis; it does not claim endorsement or official status. No third-party logo, photograph or video is required by the current custom HTML/CSS/JavaScript interface.

## Dependencies and review status

Third-party Python packages are installed from `requirements.txt`; virtual environments, wheels and vendored development runtimes are excluded from submission. Their own licences remain applicable. The project does not bundle those libraries as Sara-authored software.

This notice records source declarations and packaging decisions, not a guarantee of all underlying rights. [The redistribution review](docs/redistribution_review.md) explains the selected document-free distribution and its numerical verification scope. Source bodies remain outside this package; source references and original fingerprints are retained.
