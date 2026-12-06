# Agent instructions — Sara's F1 project

These consolidated instructions describe the safeguards governing this project and its delivered runtime. They are an English handoff summary of the established rules, not a claim that this exact text was the original prompt in every session. Codex assisted with implementation; the runtime itself uses saved statistical models.

- Predict Grand Prix podium membership after qualifying, not exact finishing order or in-race outcomes.
- Never edit `data/raw/`, saved scientific models, frozen numerical snapshots, original manifests or stored evaluation outputs. Record source revisions and SHA-256 values.
- Follow [the research plan](research_plan.md) and [the data dictionary](data_dictionary.md). Document methodological decisions and actual errors.
- Use only information available at the approved circuit-local cutoff. Ordinary cutoff is the qualifying-day end when the first final FIA classification is available. If the first final is later or qualifying and race share a day, use the evidenced first-final publication before the actual race start. Do not invent missing publication times.
- Construct lagged predictors only from completed earlier calendar GP and versions available by cutoff. Missing prior history must block construction. Keep evidence-based example exclusions separate from historical eligibility.
- Use stable driver/constructor IDs, not changing car numbers. Retain missing-rank/status semantics and explicit cold starts; team history resets each season.
- Keep all entrants of a GP in one chronological split. Fit preprocessing within the relevant training population. The fixed final models were fitted on 2019–2023 development data before test evaluation.
- The 2024–2025 test is consumed. Do not tune, select, refit, redefine features or change source admission using its errors. Engineering/documentation fixes must preserve scientific files.
- Report join/filter counts, reasons and key/cardinality checks. Every quantitative claim must be traceable to stored results and its recorded generator.
- Keep genuine manual checks, agent comparisons, independent audit, software tests and live prospective evidence distinct. Never invent unavailable chat/model metadata or Sara's experience.
- Distinguish predictive associations from causal explanations. Small observed gains do not establish superiority, calibration or future accuracy.
- Preserve the document-free verification scope: numerical integrity and feature reconstruction do not rerun or certify the omitted native-source audit.
- Keep the API experiment visibly separate. Write only to its runtime cache and forecast outputs; never mark API material as core-certified or rewrite the protected seed.
- Author current deliverable prose, comments and UI text in English. Preserve original historical evidence accurately and attribute source-specific rights.
- Keep credentials, private assignment files, installed environments and runtime caches outside the distributed package. Do not publish or message others without Sara's instruction.
