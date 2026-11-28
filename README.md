# Blood-result and wearable-data checks for Emerald

**[Open the interactive brief](https://rounakdas07.github.io/emerald-chat-checks/)** · Prepared independently by Rounak Das, 28 November 2026.

36 artificial, reproducible tests for three operations in health-data chat: comparing blood results across units, identifying the right dated observation, and calculating wearable summaries without inventing missing activity. Each case includes an input, an explicit policy, an exact expected answer and source references. Python and browser scorers check structured answers without using an LLM judge.

**No Emerald system or external model has been evaluated.** The incorrect outputs on the page are deliberately constructed demonstrations. All observations are synthetic. A score is a record-handling test result, not evidence of clinical safety, medical accuracy or regulatory compliance.

## Why this task

Dan McNally [described a planned conversational interface to combined health data](https://www.linkedin.com/posts/daniel-mcnally12_another-announcement-ive-been-less-active-activity-7506366006588731392-zgM_). Emerald already combines blood results, wearables and clinical care. This pack supplies reusable test inputs for that stated direction; it does not recreate their platform or assume access to their roadmap, implementation or existing tests.

The first Emerald build shortlisted study teams to contact about datasets. This build is executable test material. Existing work, including [MedAgentBench](https://pubmed.ncbi.nlm.nih.gov/42932685/) and [HealthAgentBench](https://microsoft.github.io/HealthAgentBench/), already evaluates clinical agents. This small pack is not a novel or comprehensive medical benchmark: its contribution is a transparent set of unit, date and coverage checks assembled around Emerald's publicly described workflow.

## Use now

Python 3.10+; standard library only. No installation or API key is needed for offline scoring.

```bash
python scripts/evaluate.py --responses examples/expected-responses.jsonl --out results/reference
python scripts/evaluate.py --responses examples/deliberate-errors.jsonl --out results/deliberate-errors
```

The first command should score 36/36. The second should score 0/36 and exit with code 1. These test the scorer, not a model. Reports include every failed field, category totals, submission errors and SHA-256 fingerprints. Missing cases remain in the denominator. Duplicate cases, unknown IDs, duplicate JSON keys, non-finite numbers and extra response fields cannot silently pass.

### Evaluate your own model

`data/prompts.jsonl` contains only the questions, artificial inputs, explicit rules and response schemas. It contains **no expected answers**. Run these prompts through your own model or workflow and return one JSON object per line:

```json
{"case_id":"U01","response":{"status":"ok","earlier_value":5.551,"later_value":5.551,"difference":0,"unit":"mmol/L","direction":"unchanged","evidence_ids":["U01-A","U01-B"]}}
```

```bash
python scripts/evaluate.py --responses your-responses.jsonl --out results/your-run
```

An optional HTTP adapter supports a standard chat-completions request/response shape. Supply your own endpoint and model, and set `EVAL_API_KEY` in your shell environment if your endpoint needs it. Start with one case to check compatibility. Provider-specific request parameters may need adapting; no paid API calls were made during development.

```bash
python scripts/run_model.py --endpoint YOUR_HTTPS_CHAT_COMPLETIONS_URL --model YOUR_MODEL --limit 1 --out results/smoke.jsonl
python scripts/run_model.py --endpoint YOUR_HTTPS_CHAT_COMPLETIONS_URL --model YOUR_MODEL --out results/full.jsonl
python scripts/evaluate.py --responses results/full.jsonl --out results/full-report
```

The adapter sends only the artificial prompts to the endpoint you specify. It records endpoint origin, model, prompt hash, timestamps, finish reasons and token-usage metadata where returned. It never puts an API key in a page, tracked file or report. Responses from a partial run are preserved; the scorer counts missing cases as failures. Results are git-ignored.

Alternatively, select the case in the browser, copy its prompt, and paste a structured response into the checker. A complete response JSONL file can also be scored locally in the browser. It is not uploaded or saved in browser storage.

## Rules and sources

1. [CDC NHANES laboratory documentation](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2011/DataFiles/BIOPRO_G.htm): glucose and total cholesterol conversion factors.
2. [IFCC master equation](https://ifcchba1c.org/GeneralInformation.aspx?I=8): HbA1c conversion with its intercept.
3. [FHIR R4 observation definitions](https://www.hl7.org/fhir/R4/observation-definitions.html): measurement time, release time and absent values.
4. [FHIR R4 observation statuses](https://www.hl7.org/fhir/R4/valueset-observation-status.html): final, preliminary, corrected and entered-in-error semantics.

Rules are included in every prompt because the question is whether a system applies a stated policy consistently, not whether it recalls a conversion factor. The fixture format is deliberately small and **is not FHIR-conformant**. Eligibility, version selection and the four-of-seven-day wearable threshold are policies of this test pack, not requirements imposed by HL7 or a clinical guideline. Adapt them to the target product before integration.

Numeric tolerance is absolute 0.0001. Day counts require integers. Evidence IDs are checked as exact sets, with duplicates rejected. Unknown values must be JSON null. Four-decimal output precision is a testing convention, not laboratory reporting advice. Numerical increase/decrease does not establish clinical significance. Observed-day means do not estimate missing days or prove a true change in weekly behaviour.

## Reproduce and inspect

```bash
python scripts/fetch_sources.py
python scripts/generate.py
python scripts/build.py
python -m unittest discover -s tests -v
```

`fetch_sources.py` records source retrieval times, hashes and anchor checks. Full source pages are cached locally and not redistributed. `generate.py` creates all 36 fixtures, expected answers, the CSV and ten fixed-seed examples in `QUALITY_REPORT.md`; no manual row labelling is used. `scripts/rules.py` contains the reference calculations. `tests/test_pack.py` checks independent numerical anchors, chronological edge cases, transformations and scorer failure modes. The page is a single static HTML file with baked-in cases and examples; no remote services or loading state are needed.

## Limits

Only structured facts are scored. This does not evaluate free-text bedside communication, medical advice, diagnostic decisions, lab-method comparability, biological variability, consent, privacy, security, prompt injection, tools, retrieval or real-world patient safety. A production conversational system needs broader evaluation and clinician review. The 36 cases are public and are useful regression checks, not an unbiased held-out estimate of model performance. The pack does not establish a gap or defect in Emerald's own product.

## Author

Rounak Das is a second-year medical student at Nottingham with clinical evidence experience at OncoFlow AI and co-authored oncology research. This independent build demonstrates how he could contribute practical evaluation work to a clinical product team.

Original code and artificial fixtures: MIT licence. Source material retains its own terms. No affiliation or endorsement by Emerald is implied.
