# Validation record

28 November 2026, version 1.0.0.

- Ten automated test groups pass with `python -m unittest discover -s tests -v`.
- Independent arithmetic checks cover glucose and cholesterol conversion, the HbA1c intercept, missing-day means and recorded zeroes.
- Date checks cover upload/sample order, future and unreleased results, corrections, withdrawal, time zones, partial dates and absent dates.
- Every case preserves its answer after three independent input shuffles. Removing null wearable rows or retransmitting identical observations does not change the answer.
- Reference responses score 36/36; deliberately incorrect fixtures score 0/36. These are scorer checks, not model evaluations.
- Every required response field is individually corrupted and rejected. Missing, duplicate and unknown cases, duplicate JSON keys, non-finite numbers, numeric booleans and repeated evidence IDs are covered.
- Python and JavaScript scorers agree on reference, incorrect, partial and malformed runs, including numeric tolerance boundaries.
- The HTTP adapter was exercised against a local fixture endpoint. No external model or paid API was called.
- CSV values, regenerated expectations and the HTML's baked data match. Four source-page hashes and all source-anchor checks were verified.
- Desktop browser checks: case switching, ambiguous dates, reference-answer pass, duplicate-key rejection, copied-prompt confirmation and the full deliberate-error run.
- A 390-pixel iframe was used to check the mobile CSS viewport: page width equalled viewport width, and selecting and scoring a reference case worked.

The browser's file-picker automation lost its tab during the saved-run import check. The import parser/scorer is covered by the automated tests; file-picker interaction was not independently verified. This is recorded rather than counted as a passed browser check.

The checks establish that this test pack behaves as documented for its fixtures. They do not establish Emerald's performance, clinical safety or regulatory compliance.
