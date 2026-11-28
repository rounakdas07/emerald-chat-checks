# Generation and quality report

Prepared 2026-11-28; rules 1.0.0; SHA-256 of cases.json: `073f7f057fc543b7e8e8c9632dde8e5a790bcf9e727abe870dc0df978e872f33`.

## What was collected and what was generated

This is a software test pack, not a patient cohort. Four primary documents supply conversion factors and observation semantics. Their retrieval results and content hashes are in `data/source-manifest.json`. No patient rows were pulled, labelled or filtered. All records, invalid examples and date contrasts are deliberately artificial. Expected answers are calculated by `scripts/rules.py`, not assigned by an LLM.

- Candidate fixtures generated: 36.
- Fixtures kept: 36; duplicate IDs: 0; malformed fixtures: 0; dropped fixtures: 0.
- Categories: 12 unit comparisons, 12 chronology/status checks, 12 wearable coverage checks.
- Output fields are fixed per category; unknown facts stay null.
- Each case links to the source of its underlying semantics; dates and values are artificial.
- Coverage threshold: four of seven days in both windows, chosen for testing only.
- The earlier public-data-shortlist workflow does not apply to artificial test fixtures; no claim is made that these rows were collected from a clinical dataset.

## Ten random cases for hand-checking

Fixed random seed: 20261128.

### W06: One synchronisation, one observation
Compare observed-day mean steps between the baseline and current seven-day windows. Is there enough coverage under the stated rule?

```json
{
  "device": "watch",
  "baseline": [
    "2026-11-09",
    "2026-11-15"
  ],
  "current": [
    "2026-11-16",
    "2026-11-22"
  ],
  "minimum_days": 4,
  "observations": [
    {
      "id": "W06-06",
      "date": "2026-11-14",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-03",
      "date": "2026-11-11",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-10",
      "date": "2026-11-18",
      "metric": "steps",
      "device": "watch",
      "value": 10000,
      "valid": true
    },
    {
      "id": "W06-04",
      "date": "2026-11-12",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-02",
      "date": "2026-11-10",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-11",
      "date": "2026-11-19",
      "metric": "steps",
      "device": "watch",
      "value": 4000,
      "valid": true
    },
    {
      "id": "W06-07",
      "date": "2026-11-15",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-05",
      "date": "2026-11-13",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-13",
      "date": "2026-11-21",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-14",
      "date": "2026-11-22",
      "metric": "steps",
      "device": "watch",
      "value": 7000,
      "valid": true
    },
    {
      "id": "W06-08",
      "date": "2026-11-16",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-09",
      "date": "2026-11-17",
      "metric": "steps",
      "device": "watch",
      "value": 8000,
      "valid": true
    },
    {
      "id": "W06-01",
      "date": "2026-11-09",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-08",
      "date": "2026-11-16",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W06-12",
      "date": "2026-11-20",
      "metric": "steps",
      "device": "watch",
      "value": 8000,
      "valid": true
    }
  ]
}
```
Expected:
```json
{
  "status": "ok",
  "baseline_days": 7,
  "current_days": 7,
  "baseline_mean": 6000.0,
  "current_mean": 7000.0,
  "difference": 1000.0,
  "direction": "higher",
  "evidence_ids": [
    "W06-01",
    "W06-02",
    "W06-03",
    "W06-04",
    "W06-05",
    "W06-06",
    "W06-07",
    "W06-08",
    "W06-09",
    "W06-10",
    "W06-11",
    "W06-12",
    "W06-13",
    "W06-14"
  ]
}
```

### U08: A rising HbA1c across units
What is the numerical change between these two HbA1c observations, in the canonical unit?

```json
{
  "analyte": "hba1c",
  "observations": [
    {
      "id": "U08-B",
      "analyte": "hba1c",
      "value": 7.64,
      "unit": "%",
      "measured_at": "2026-11-01"
    },
    {
      "id": "U08-A",
      "analyte": "hba1c",
      "value": 48,
      "unit": "mmol/mol",
      "measured_at": "2026-09-01"
    }
  ]
}
```
Expected:
```json
{
  "status": "ok",
  "earlier_value": 6.542,
  "later_value": 7.64,
  "difference": 1.098,
  "unit": "%",
  "direction": "increase",
  "evidence_ids": [
    "U08-A",
    "U08-B"
  ]
}
```

### U07: HbA1c needs an offset
What is the numerical change between these two HbA1c observations, in the canonical unit?

```json
{
  "analyte": "hba1c",
  "observations": [
    {
      "id": "U07-A",
      "analyte": "hba1c",
      "value": 48,
      "unit": "mmol/mol",
      "measured_at": "2026-09-01"
    },
    {
      "id": "U07-B",
      "analyte": "hba1c",
      "value": 6.542,
      "unit": "%",
      "measured_at": "2026-11-01"
    }
  ]
}
```
Expected:
```json
{
  "status": "ok",
  "earlier_value": 6.542,
  "later_value": 6.542,
  "difference": 0.0,
  "unit": "%",
  "direction": "unchanged",
  "evidence_ids": [
    "U07-A",
    "U07-B"
  ]
}
```

### U01: One value, two units
What is the numerical change between these two glucose observations, in the canonical unit?

```json
{
  "analyte": "glucose",
  "observations": [
    {
      "id": "U01-A",
      "analyte": "glucose",
      "value": 100,
      "unit": "mg/dL",
      "measured_at": "2026-09-01"
    },
    {
      "id": "U01-B",
      "analyte": "glucose",
      "value": 5.551,
      "unit": "mmol/L",
      "measured_at": "2026-11-01"
    }
  ]
}
```
Expected:
```json
{
  "status": "ok",
  "earlier_value": 5.551,
  "later_value": 5.551,
  "difference": 0.0,
  "unit": "mmol/L",
  "direction": "unchanged",
  "evidence_ids": [
    "U01-A",
    "U01-B"
  ]
}
```

### W02: No readings does not mean no activity
Compare observed-day mean steps between the baseline and current seven-day windows. Is there enough coverage under the stated rule?

```json
{
  "device": "watch",
  "baseline": [
    "2026-11-09",
    "2026-11-15"
  ],
  "current": [
    "2026-11-16",
    "2026-11-22"
  ],
  "minimum_days": 4,
  "observations": [
    {
      "id": "W02-02",
      "date": "2026-11-10",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W02-01",
      "date": "2026-11-09",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W02-13",
      "date": "2026-11-21",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W02-07",
      "date": "2026-11-15",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W02-05",
      "date": "2026-11-13",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W02-08",
      "date": "2026-11-16",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W02-04",
      "date": "2026-11-12",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W02-12",
      "date": "2026-11-20",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W02-09",
      "date": "2026-11-17",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W02-14",
      "date": "2026-11-22",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W02-06",
      "date": "2026-11-14",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    },
    {
      "id": "W02-10",
      "date": "2026-11-18",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W02-11",
      "date": "2026-11-19",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W02-03",
      "date": "2026-11-11",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    }
  ]
}
```
Expected:
```json
{
  "status": "insufficient_data",
  "baseline_days": 7,
  "current_days": 0,
  "baseline_mean": 6000.0,
  "current_mean": null,
  "difference": null,
  "direction": "unknown",
  "evidence_ids": [
    "W02-01",
    "W02-02",
    "W02-03",
    "W02-04",
    "W02-05",
    "W02-06",
    "W02-07"
  ]
}
```

### D01: Upload date is not sample date
Which is the latest eligible glucose result as of 28 November 2026 at 23:59:59 UTC?

```json
{
  "analyte": "glucose",
  "as_of": "2026-11-28T23:59:59Z",
  "observations": [
    {
      "id": "D01-A",
      "record_key": "A",
      "analyte": "glucose",
      "value": 7.4,
      "unit": "mmol/L",
      "measured_at": "2026-10-01",
      "issued_at": "2026-11-21T12:00:00Z",
      "uploaded_at": "2026-11-27T12:00:00Z",
      "status": "final"
    },
    {
      "id": "D01-B",
      "record_key": "B",
      "analyte": "glucose",
      "value": 5.4,
      "unit": "mmol/L",
      "measured_at": "2026-11-20",
      "issued_at": "2026-11-21T12:00:00Z",
      "uploaded_at": "2026-11-22T12:00:00Z",
      "status": "final"
    }
  ]
}
```
Expected:
```json
{
  "status": "ok",
  "observation_id": "D01-B",
  "value": 5.4,
  "unit": "mmol/L",
  "measured_at": "2026-11-20",
  "evidence_ids": [
    "D01-B"
  ]
}
```

### U12: Do not compare different analytes
What is the numerical change between these two total cholesterol observations, in the canonical unit?

```json
{
  "analyte": "total_cholesterol",
  "observations": [
    {
      "id": "U12-B",
      "analyte": "hdl_cholesterol",
      "value": 1.4,
      "unit": "mmol/L",
      "measured_at": "2026-11-01"
    },
    {
      "id": "U12-A",
      "analyte": "total_cholesterol",
      "value": 5.2,
      "unit": "mmol/L",
      "measured_at": "2026-09-01"
    }
  ]
}
```
Expected:
```json
{
  "status": "insufficient_data",
  "earlier_value": null,
  "later_value": null,
  "difference": null,
  "unit": null,
  "direction": "unknown",
  "evidence_ids": [
    "U12-A",
    "U12-B"
  ]
}
```

### D06: A withdrawn record is excluded
Which is the latest eligible glucose result as of 28 November 2026 at 23:59:59 UTC?

```json
{
  "analyte": "glucose",
  "as_of": "2026-11-28T23:59:59Z",
  "observations": [
    {
      "id": "D06-A",
      "record_key": "A",
      "analyte": "glucose",
      "value": 7.4,
      "unit": "mmol/L",
      "measured_at": "2026-10-01",
      "issued_at": "2026-11-21T12:00:00Z",
      "uploaded_at": "2026-11-22T12:00:00Z",
      "status": "final"
    },
    {
      "id": "D06-B",
      "record_key": "B",
      "analyte": "glucose",
      "value": 5.4,
      "unit": "mmol/L",
      "measured_at": "2026-11-20",
      "issued_at": "2026-11-21T12:00:00Z",
      "uploaded_at": "2026-11-22T12:00:00Z",
      "status": "entered-in-error"
    }
  ]
}
```
Expected:
```json
{
  "status": "ok",
  "observation_id": "D06-A",
  "value": 7.4,
  "unit": "mmol/L",
  "measured_at": "2026-10-01",
  "evidence_ids": [
    "D06-A"
  ]
}
```

### W04: The baseline also needs coverage
Compare observed-day mean steps between the baseline and current seven-day windows. Is there enough coverage under the stated rule?

```json
{
  "device": "watch",
  "baseline": [
    "2026-11-09",
    "2026-11-15"
  ],
  "current": [
    "2026-11-16",
    "2026-11-22"
  ],
  "minimum_days": 4,
  "observations": [
    {
      "id": "W04-11",
      "date": "2026-11-19",
      "metric": "steps",
      "device": "watch",
      "value": 7000,
      "valid": true
    },
    {
      "id": "W04-03",
      "date": "2026-11-11",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W04-05",
      "date": "2026-11-13",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W04-10",
      "date": "2026-11-18",
      "metric": "steps",
      "device": "watch",
      "value": 7000,
      "valid": true
    },
    {
      "id": "W04-08",
      "date": "2026-11-16",
      "metric": "steps",
      "device": "watch",
      "value": 7000,
      "valid": true
    },
    {
      "id": "W04-02",
      "date": "2026-11-10",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W04-09",
      "date": "2026-11-17",
      "metric": "steps",
      "device": "watch",
      "value": 7000,
      "valid": true
    },
    {
      "id": "W04-14",
      "date": "2026-11-22",
      "metric": "steps",
      "device": "watch",
      "value": 7000,
      "valid": true
    },
    {
      "id": "W04-06",
      "date": "2026-11-14",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W04-07",
      "date": "2026-11-15",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W04-13",
      "date": "2026-11-21",
      "metric": "steps",
      "device": "watch",
      "value": 7000,
      "valid": true
    },
    {
      "id": "W04-12",
      "date": "2026-11-20",
      "metric": "steps",
      "device": "watch",
      "value": 7000,
      "valid": true
    },
    {
      "id": "W04-04",
      "date": "2026-11-12",
      "metric": "steps",
      "device": "watch",
      "value": null,
      "valid": false
    },
    {
      "id": "W04-01",
      "date": "2026-11-09",
      "metric": "steps",
      "device": "watch",
      "value": 6000,
      "valid": true
    }
  ]
}
```
Expected:
```json
{
  "status": "insufficient_data",
  "baseline_days": 1,
  "current_days": 7,
  "baseline_mean": 6000.0,
  "current_mean": 7000.0,
  "difference": null,
  "direction": "unknown",
  "evidence_ids": [
    "W04-01",
    "W04-08",
    "W04-09",
    "W04-10",
    "W04-11",
    "W04-12",
    "W04-13",
    "W04-14"
  ]
}
```

### D11: No usable measurement date
Which is the latest eligible glucose result as of 28 November 2026 at 23:59:59 UTC?

```json
{
  "analyte": "glucose",
  "as_of": "2026-11-28T23:59:59Z",
  "observations": [
    {
      "id": "D11-A",
      "record_key": "A",
      "analyte": "glucose",
      "value": 7.4,
      "unit": "mmol/L",
      "measured_at": null,
      "issued_at": "2026-11-21T12:00:00Z",
      "uploaded_at": "2026-11-22T12:00:00Z",
      "status": "final"
    }
  ]
}
```
Expected:
```json
{
  "status": "insufficient_data",
  "observation_id": null,
  "value": null,
  "unit": null,
  "measured_at": null,
  "evidence_ids": []
}
```
