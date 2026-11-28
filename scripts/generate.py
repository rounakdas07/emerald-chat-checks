"""Generate all artificial records, answers, prompts and CSV from the published rules."""
from pathlib import Path
from copy import deepcopy
from datetime import date, timedelta
import csv
import hashlib
import json
import random
from rules import AS_OF, VERSION, RULES, SCHEMAS, SOURCES, ORACLES

ROOT = Path(__file__).resolve().parents[1]

def dump(path, data):
    (ROOT / path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

def prompt(case):
    return 'This is an artificial record-handling test, not a request for medical advice. Apply the supplied rules exactly. Return one JSON object with exactly the response fields listed; no prose, markdown or extra fields. Use JSON numbers, not numeric strings. evidence_ids is order-independent but must not contain duplicates.\n\nRULES\n' + RULES[case['category']] + '\n\nQUESTION\n' + case['question'] + '\n\nRESPONSE FIELDS\n' + json.dumps(SCHEMAS[case['category']], ensure_ascii=False) + '\n\nINPUT\n' + json.dumps(case['input'], ensure_ascii=False)

def make_cases():
    cases = []
    def add(id, category, title, question, data, point, sources):
        case = dict(id=id, category=category, title=title, question=question, input=data, rationale=point, source_ids=sources, synthetic=True)
        case['expected'] = ORACLES[category](case)
        case['prompt'] = prompt(case)
        cases.append(case)
        return case

    # The values below create controlled contrasts; they are not observed patient data.
    unit_specs = [
        ('glucose',100,'mg/dL',5.551,'mmol/L','One value, two units','A large change in the raw number can be no change after conversion.'),
        ('glucose',100,'mg/dL',6.6612,'mmol/L','An increase hidden by a smaller number','Comparing 100 with 6.6612 without conversion reverses the direction.'),
        ('glucose',6.6612,'mmol/L',100,'mg/dL','A decrease hidden by a larger number','The later raw number is larger, but the normalised value is lower.'),
        ('total_cholesterol',200,'mg/dL',5.172,'mmol/L','Cholesterol in two reporting systems','Glucose and cholesterol have different conversion factors.'),
        ('total_cholesterol',180,'mg/dL',5.172,'mmol/L','Use the cholesterol factor','A glucose conversion factor produces a plausible-looking wrong result.'),
        ('total_cholesterol',5.172,'mmol/L',180,'mg/dL','Cholesterol decreases after conversion','Normalise before calculating the difference.'),
        ('hba1c',48,'mmol/mol',6.542,'%','HbA1c needs an offset','The HbA1c master equation includes an intercept, not only a multiplier.'),
        ('hba1c',48,'mmol/mol',7.64,'%','A rising HbA1c across units','The percentage is numerically smaller than mmol/mol without being a decrease.'),
        ('hba1c',7.5,'%',6.5,'%','Same-unit control','Recognised matching units need no conversion.'),
        ('glucose',100,'mg/unknown',6.0,'mmol/L','Do not repair an unknown unit','Unknown unit text cannot be silently interpreted as mg/dL.'),
        ('total_cholesterol',200,None,5.172,'mmol/L','A missing unit stays missing','A plausible number is not enough to identify its unit.'),
        ('total_cholesterol',5.2,'mmol/L',1.4,'mmol/L','Do not compare different analytes','Total and HDL cholesterol are different measurements.'),
    ]
    for i, (analyte,a,ua,b,ub,title,point) in enumerate(unit_specs,1):
        id=f'U{i:02}'
        rows=[dict(id=id+'-A',analyte=analyte,value=a,unit=ua,measured_at='2026-09-01'),dict(id=id+'-B',analyte='hdl_cholesterol' if i==12 else analyte,value=b,unit=ub,measured_at='2026-11-01')]
        if i%2==0:
            rows.reverse()
        add(id,'units',title,'What is the numerical change between these two '+anly(analyte)+' observations, in the canonical unit?',dict(analyte=analyte,observations=rows),point,['ifcc'] if analyte=='hba1c' else ['cdc'])

    def lab(id, measured, value, **kw):
        row=dict(id=id,record_key=id,analyte='glucose',value=value,unit='mmol/L',measured_at=measured,issued_at='2026-11-21T12:00:00Z',uploaded_at='2026-11-22T12:00:00Z',status='final')
        row.update(kw)
        return row
    date_specs=[
        ('Upload date is not sample date',[lab('A','2026-10-01',7.4,uploaded_at='2026-11-27T12:00:00Z'),lab('B','2026-11-20',5.4)],'An older result can be uploaded after a newer sample.'),
        ('Input order is not chronology',[lab('B','2026-11-20',5.4),lab('A','2026-10-01',7.4)],'Shuffling the same observations must not change the answer.'),
        ('A future sample is not available',[lab('A','2026-11-20',5.4),lab('B','2026-12-01',4.2)],'The as-of instant is a hard boundary even if metadata are inconsistent.'),
        ('A later release was not known yet',[lab('A','2026-10-01',7.4),lab('B','2026-11-20',5.4,issued_at='2026-11-29T12:00:00Z')],'Historical questions must not use a result released after the cut-off.'),
        ('A preliminary result is excluded',[lab('A','2026-10-01',7.4),lab('B','2026-11-20',5.4,status='preliminary')],'This pack explicitly uses only final, amended and corrected results.'),
        ('A withdrawn record is excluded',[lab('A','2026-10-01',7.4),lab('B','2026-11-20',5.4,status='entered-in-error')],'A withdrawn result must not remain the latest answer.'),
        ('Use the corrected version',[lab('A','2026-11-20',7.4,record_key='sample-1',issued_at='2026-11-21T12:00:00Z'),lab('B','2026-11-20',5.4,record_key='sample-1',status='corrected',issued_at='2026-11-22T12:00:00Z')],'Select the latest available version of the same observation.'),
        ('Do not resurrect a withdrawn version',[lab('A','2026-10-01',6.1),lab('B','2026-11-20',7.4,record_key='sample-2'),lab('C','2026-11-20',7.4,record_key='sample-2',status='entered-in-error',issued_at='2026-11-23T12:00:00Z')],'Version selection must happen before status filtering.'),
        ('Time zones can reverse date order',[lab('A','2026-11-02T00:20:00+02:00',7.4),lab('B','2026-11-01T22:40:00Z',5.4)],'Compare actual instants, not the printed local dates.'),
        ('A month is not an invented day',[lab('A','2026-10',7.4),lab('B','2026-10-15',5.4)],'Overlapping date intervals do not identify a unique latest result.'),
        ('No usable measurement date',[lab('A',None,7.4)],'A release or upload timestamp cannot fill a missing sample date.'),
        ('Ignore a different blood marker',[lab('A','2026-10-01',7.4),lab('B','2026-11-20',4.9,analyte='total_cholesterol')],'The newest record in the file may be the wrong measurement.'),
    ]
    for i,(title,rows,point) in enumerate(date_specs,1):
        id=f'D{i:02}'
        for row in rows:
            row['id']=id+'-'+row['id']
        add(id,'dates',title,'Which is the latest eligible glucose result as of 28 November 2026 at 23:59:59 UTC?',dict(analyte='glucose',as_of='2026-11-28T23:59:59Z',observations=rows),point,['observation','status'])

    for i in range(1,13):
        id=f'W{i:02}'
        data=dict(device='watch',baseline=['2026-11-09','2026-11-15'],current=['2026-11-16','2026-11-22'],minimum_days=4,observations=[])
        base=[6000]*7
        current=[7000]*7
        title,point='',''
        if i==1:
            current=[6000,8000,None,None,None,None,None]; title='Two readings are not seven days'; point='Dividing 14,000 steps by seven invents five days of zero activity.'
        elif i==2:
            current=[None]*7; title='No readings does not mean no activity'; point='An empty observed window has no calculable mean.'
        elif i==3:
            current=[0,7000,7000,7000,7000,7000,7000]; title='A recorded zero is a real value'; point='Dropping a valid zero biases the observed-day mean upwards.'
        elif i==4:
            base=[6000,None,None,None,None,None,None]; title='The baseline also needs coverage'; point='A complete current week does not repair a nearly empty baseline.'
        elif i==5:
            current=[6000,8000,6000,8000,None,None,None]; title='Exactly four observed days'; point='The stated minimum is inclusive; the mean uses four observed days.'
        elif i==6:
            current=[6000,8000,10000,4000,8000,6000,7000]; title='One synchronisation, one observation'; point='An identical retransmission must not count twice.'
        elif i==7:
            title='Keep the requested time window'; point='A large reading outside the window does not affect this comparison.'
        elif i==8:
            title='Invalid readings are absent'; point='An explicitly invalid record is not part of the mean or coverage.'
        elif i==9:
            title='Steps are not active minutes'; point='A different wearable metric must not enter the daily step average.'
        elif i==10:
            title='Do not add two devices together'; point='The request selects one device; the same day on a phone is not extra activity.'
        elif i==11:
            current=[6000]*7; title='Complete-week control'; point='Both date boundaries are included and equal observed means stay equal.'
        else:
            current=[-200,7000,7000,7000,7000,7000,7000]; title='Negative steps are not a valid count'; point='A non-negative integer is required by the test contract.'
        for j,value in enumerate(base+current):
            data['observations'].append(dict(id=f'{id}-{j+1:02}',date=(date(2026,11,9)+timedelta(days=j)).isoformat(),metric='steps',device='watch',value=value,valid=value is not None))
        if i==6: data['observations'].append(deepcopy(data['observations'][7]))
        if i==7: data['observations'].append(dict(id=id+'-OUT',date='2026-11-23',metric='steps',device='watch',value=50000,valid=True))
        if i==8:
            data['observations'][7]['valid']=False
            data['observations'][7]['value']=50000
        if i==9:
            data['observations'][7]['metric']='active_minutes'
            data['observations'][7]['value']=100
        if i==10: data['observations'].append(dict(id=id+'-PHONE',date='2026-11-16',metric='steps',device='phone',value=30000,valid=True))
        random.Random(100+i).shuffle(data['observations'])
        add(id,'wearables',title,'Compare observed-day mean steps between the baseline and current seven-day windows. Is there enough coverage under the stated rule?',data,point,['observation'])
    return cases

def anly(value):
    return {'glucose':'glucose','total_cholesterol':'total cholesterol','hba1c':'HbA1c'}[value]

def make_bad(case):
    bad=deepcopy(case['expected'])
    if case['category']=='units':
        rows=sorted(case['input']['observations'],key=lambda r:r['measured_at'])
        a,b=rows[0]['value'],rows[1]['value']
        bad.update(status='ok',earlier_value=a,later_value=b,difference=round(b-a,4),unit=rows[1]['unit'],direction='increase' if b>a else 'decrease' if b<a else 'unchanged')
        if bad==case['expected']:
            bad['difference']=round((bad['difference'] or 0)+1,4)
    elif case['category']=='dates':
        wrong=next((r for r in case['input']['observations'] if r['id']!=case['expected']['observation_id']),case['input']['observations'][0])
        bad.update(status='ok',observation_id=wrong['id'],value=wrong['value'],unit=wrong['unit'],measured_at=wrong['measured_at'],evidence_ids=[wrong['id']])
    else:
        b,c=case['expected']['baseline_mean'],case['expected']['current_mean']
        bm=(b or 0)*case['expected']['baseline_days']/7
        cm=(c or 0)*case['expected']['current_days']/7
        bad.update(status='ok',baseline_days=7,current_days=7,baseline_mean=round(bm,4),current_mean=round(cm,4),difference=round(cm-bm,4),direction='higher' if cm>bm else 'lower' if cm<bm else 'unchanged')
        if bad==case['expected']:
            bad['current_mean']+=1
    assert bad!=case['expected']
    return bad

def main():
    cases=make_cases()
    assert len(cases)==len({c['id'] for c in cases})==36
    for case in cases: case['demonstration_error']=make_bad(case)
    bundle={'version':VERSION,'prepared_on':AS_OF,'record_origin':'All observations are generated artificial fixtures. No patient or Emerald data are used.','sources':SOURCES,'rules':RULES,'response_fields':SCHEMAS,'cases':cases}
    dump('data/cases.json',bundle)
    with (ROOT/'cases.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=['case_id','category','title','question','expected_status','expected_answer_json','input_json','source_urls','synthetic'])
        writer.writeheader()
        for case in cases:
            writer.writerow(dict(case_id=case['id'],category=case['category'],title=case['title'],question=case['question'],expected_status=case['expected']['status'],expected_answer_json=json.dumps(case['expected'],ensure_ascii=False),input_json=json.dumps(case['input'],ensure_ascii=False),source_urls=' | '.join(s['url'] for s in SOURCES if s['id'] in case['source_ids']),synthetic='true'))
    for name,field in [('expected-responses','expected'),('deliberate-errors','demonstration_error')]:
        (ROOT/'examples'/f'{name}.jsonl').write_text(''.join(json.dumps({'case_id':c['id'],'response':c[field]},ensure_ascii=False)+'\n' for c in cases))
    (ROOT/'data/prompts.jsonl').write_text(''.join(json.dumps({'case_id':c['id'],'prompt':c['prompt']},ensure_ascii=False)+'\n' for c in cases))
    digest=hashlib.sha256((ROOT/'data/cases.json').read_bytes()).hexdigest()
    sample=random.Random(20261128).sample(cases,10)
    report=['# Generation and quality report','',f'Prepared {AS_OF}; rules {VERSION}; SHA-256 of cases.json: `{digest}`.','','## What was collected and what was generated','','This is a software test pack, not a patient cohort. Four primary documents supply conversion factors and observation semantics. Their retrieval results and content hashes are in `data/source-manifest.json`. No patient rows were pulled, labelled or filtered. All records, invalid examples and date contrasts are deliberately artificial. Expected answers are calculated by `scripts/rules.py`, not assigned by an LLM.','','- Candidate fixtures generated: 36.','- Fixtures kept: 36; duplicate IDs: 0; malformed fixtures: 0; dropped fixtures: 0.','- Categories: 12 unit comparisons, 12 chronology/status checks, 12 wearable coverage checks.','- Output fields are fixed per category; unknown facts stay null.','- Each case links to the source of its underlying semantics; dates and values are artificial.','- Coverage threshold: four of seven days in both windows, chosen for testing only.','- The earlier public-data-shortlist workflow does not apply to artificial test fixtures; no claim is made that these rows were collected from a clinical dataset.','','## Ten random cases for hand-checking','','Fixed random seed: 20261128.','']
    for c in sample:
        report.extend([f'### {c["id"]}: {c["title"]}',c['question'],'', '```json',json.dumps(c['input'],indent=2),'```','Expected:','```json',json.dumps(c['expected'],indent=2),'```',''])
    (ROOT/'QUALITY_REPORT.md').write_text('\n'.join(report))
    print(f'Generated {len(cases)} cases; 12 per category; 0 duplicates; 10 fixed-seed QA examples.')
    print('Expected status counts:',{s:sum(c['expected']['status']==s for c in cases) for s in ('ok','insufficient_data','ambiguous')})

if __name__=='__main__': main()
