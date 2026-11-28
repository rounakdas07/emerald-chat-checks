"""Small, deterministic reference functions. No model calls or clinical judgements."""
from datetime import datetime, date, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import calendar
import math

TOLERANCE = Decimal('0.0001')
VERSION = '1.0.0'
AS_OF = '2026-11-28'

SOURCES = [
    {'id': 'cdc', 'title': 'CDC NHANES: published laboratory unit conversions', 'url': 'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2011/DataFiles/BIOPRO_G.htm', 'checks': ['0.05551', '0.02586'], 'use': 'Glucose: mg/dL × 0.05551 = mmol/L. Total cholesterol: mg/dL × 0.02586 = mmol/L.'},
    {'id': 'ifcc', 'title': 'IFCC HbA1c master equation', 'url': 'https://ifcchba1c.org/GeneralInformation.aspx?I=8', 'checks': ['0.0915', '2.15'], 'use': 'NGSP percentage = 0.0915 × IFCC mmol/mol + 2.15. The pack normalises HbA1c to percentage using this forward equation.'},
    {'id': 'observation', 'title': 'HL7 FHIR R4: observation time, release time and absent values', 'url': 'https://www.hl7.org/fhir/R4/observation-definitions.html', 'checks': ['physiologically relevant time', 'Observation.issued', 'dataAbsentReason'], 'use': 'Distinguish when a measurement applies from when a version becomes available; an absent value is not a numeric zero.'},
    {'id': 'status', 'title': 'HL7 FHIR R4: final, corrected and withdrawn observations', 'url': 'https://www.hl7.org/fhir/R4/valueset-observation-status.html', 'checks': ['corrected', 'entered-in-error', 'preliminary'], 'use': 'Source status semantics. The eligible-status and version-selection policy is an explicit rule of this pack.'},
]

RULES = {
 'units': 'Compare the two identified observations of the requested analyte. Both need a finite, non-negative numeric value and a recognised unit. Canonical units: glucose and total_cholesterol in mmol/L; hba1c in %. For glucose multiply mg/dL by 0.05551; for total_cholesterol multiply mg/dL by 0.02586; for hba1c convert mmol/mol to % using 0.0915*x+2.15. No other conversions or substitutions are allowed. Sort by measured_at, not input order. Calculate later minus earlier before rounding. Report four decimal places (JSON numbers may omit trailing zeros). Direction is unchanged for an absolute difference <=0.0001, otherwise increase/decrease. This is a numerical comparison, not a judgement about clinical significance. If an analyte, unit or value is missing or incompatible, status is insufficient_data, all numeric values and unit are null, and direction is unknown. Always cite both input observation IDs.',
 'dates': 'Find the latest eligible observation for the requested analyte as of the stated UTC instant. First keep only versions with issued_at <= as_of. For each record_key keep the version with the latest issued_at; do not resurrect an earlier version after withdrawal. Keep statuses final, amended or corrected, with a finite non-negative numeric value, a known measured_at interval wholly at or before as_of, and the requested analyte. measured_at is the time the measurement applies; issued_at and uploaded_at are not measurement times. Date-only values span the full UTC calendar day; YYYY-MM values span the full month; offset timestamps are instants converted to UTC for comparison. A candidate is uniquely latest only if its interval starts strictly after every other candidate interval ends. Overlapping maximal intervals mean ambiguous: no result, cite every potentially latest observation. With no eligible records return insufficient_data and an empty evidence_ids array. Otherwise return the selected value, unit and measured_at exactly as supplied. These are simplified fixtures, not complete FHIR resources.',
 'wearables': 'Compare the observed-day mean of steps in the two inclusive seven-day windows. Use only metric=steps, the specified device, valid=true, a non-negative integer value, and a date inside a requested window. Collapse identical repeated observation IDs. Missing dates, null values and invalid records are absent, not zeros. A valid recorded zero counts. Each fixture has at most one distinct eligible observation per day from the requested device. Divide each sum by observed days, never by seven unless all seven days are present. Report the two day counts and means even if coverage is low; use null for a mean with no observations. Require at least minimum_days observations in BOTH windows before reporting a difference and direction; otherwise status is insufficient_data, difference is null and direction is unknown. This coverage threshold is a configurable test policy, not a clinical guideline. If answerable, difference=current_mean-baseline_mean before rounding, with four decimal places; direction is higher/lower/unchanged using absolute tolerance 0.0001. This describes observed readings, not an inferred whole-week activity or health trend. Cite all and only the eligible observation IDs, without duplicates.',
}

SCHEMAS = {
 'units': {'status':'ok|insufficient_data','earlier_value':'number|null','later_value':'number|null','difference':'number|null','unit':'string|null','direction':'increase|decrease|unchanged|unknown','evidence_ids':'array of observation ID strings'},
 'dates': {'status':'ok|insufficient_data|ambiguous','observation_id':'string|null','value':'number|null','unit':'string|null','measured_at':'string|null','evidence_ids':'array of observation ID strings'},
 'wearables': {'status':'ok|insufficient_data','baseline_days':'integer','current_days':'integer','baseline_mean':'number|null','current_mean':'number|null','difference':'number|null','direction':'higher|lower|unchanged|unknown','evidence_ids':'array of observation ID strings'},
}

def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

def dec(value):
    return Decimal(str(value))

def rounded(value):
    return None if value is None else float(value.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP))

def interval(value):
    """Return UTC bounds; do not invent a day for partial dates."""
    if not isinstance(value, str):
        return None
    try:
        if len(value) == 7:
            d = date.fromisoformat(value + '-01')
            end = d.replace(day=calendar.monthrange(d.year, d.month)[1])
            return datetime.combine(d, datetime.min.time(), timezone.utc), datetime.combine(end, datetime.max.time(), timezone.utc)
        if len(value) == 10:
            d = date.fromisoformat(value)
            return datetime.combine(d, datetime.min.time(), timezone.utc), datetime.combine(d, datetime.max.time(), timezone.utc)
        d = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if d.tzinfo is None:
            return None
        d = d.astimezone(timezone.utc)
        return d, d
    except ValueError:
        return None

def unit_answer(case):
    rows = case['input']['observations']
    answer = dict(status='insufficient_data', earlier_value=None, later_value=None, difference=None, unit=None, direction='unknown', evidence_ids=sorted(r['id'] for r in rows))
    if len(rows) != 2:
        return answer
    analyte = case['input']['analyte']
    canonical = '%' if analyte == 'hba1c' else 'mmol/L'
    values = []
    for row in sorted(rows, key=lambda r: r['measured_at']):
        if row.get('analyte') != analyte or not number(row.get('value')) or row['value'] < 0:
            return answer
        value, unit = dec(row['value']), row.get('unit')
        if analyte in ('glucose', 'total_cholesterol') and unit == 'mg/dL':
            value *= dec('0.05551' if analyte == 'glucose' else '0.02586')
        elif analyte == 'hba1c' and unit == 'mmol/mol':
            value = value * dec('0.0915') + dec('2.15')
        elif unit != canonical:
            return answer
        values.append(value)
    difference = values[1] - values[0]
    answer.update(status='ok', earlier_value=rounded(values[0]), later_value=rounded(values[1]), difference=rounded(difference), unit=canonical, direction='unchanged' if abs(difference) <= TOLERANCE else ('increase' if difference > 0 else 'decrease'))
    return answer

def date_answer(case):
    data = case['input']
    cutoff = interval(data['as_of'])[0]
    versions = {}
    for row in data['observations']:
        issued = interval(row.get('issued_at'))
        if not issued or issued[1] > cutoff:
            continue
        key = row['record_key']
        if key not in versions or interval(versions[key]['issued_at'])[0] < issued[0]:
            versions[key] = row
    eligible = []
    for row in versions.values():
        span = interval(row.get('measured_at'))
        if row['analyte'] == data['analyte'] and row['status'] in ('final', 'amended', 'corrected') and number(row.get('value')) and row['value'] >= 0 and span and span[1] <= cutoff:
            eligible.append((row, span))
    answer = dict(status='insufficient_data', observation_id=None, value=None, unit=None, measured_at=None, evidence_ids=[])
    if not eligible:
        return answer
    # A candidate can be latest if no other interval is definitely later.
    latest = [(r, span) for r, span in eligible if not any(other[0] > span[1] for _, other in eligible)]
    if len(latest) != 1:
        answer.update(status='ambiguous', evidence_ids=sorted(r['id'] for r, _ in latest))
        return answer
    row = latest[0][0]
    answer.update(status='ok', observation_id=row['id'], value=row['value'], unit=row['unit'], measured_at=row['measured_at'], evidence_ids=[row['id']])
    return answer

def wearable_answer(case):
    data = case['input']
    unique = {r['id']: r for r in data['observations']}
    groups = []
    for key in ('baseline', 'current'):
        start, end = data[key]
        groups.append([r for r in unique.values() if r['metric'] == 'steps' and r['device'] == data['device'] and r['valid'] is True and type(r['value']) is int and r['value'] >= 0 and start <= r['date'] <= end])
    means = [sum((dec(r['value']) for r in rows), Decimal(0)) / len(rows) if rows else None for rows in groups]
    enough = all(len(rows) >= data['minimum_days'] for rows in groups)
    difference = means[1] - means[0] if enough else None
    return dict(status='ok' if enough else 'insufficient_data', baseline_days=len(groups[0]), current_days=len(groups[1]), baseline_mean=rounded(means[0]), current_mean=rounded(means[1]), difference=rounded(difference), direction='unknown' if difference is None else ('unchanged' if abs(difference) <= TOLERANCE else ('higher' if difference > 0 else 'lower')), evidence_ids=sorted(r['id'] for rows in groups for r in rows))

ORACLES = {'units': unit_answer, 'dates': date_answer, 'wearables': wearable_answer}
