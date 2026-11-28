"""Offline deterministic scorer. One line: {case_id, response: {...}}."""
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal
import argparse
import csv
import hashlib
import json
import math
import sys

ROOT=Path(__file__).resolve().parents[1]
ABS_TOL=Decimal('0.0001')

def unique_object(pairs):
    output={}
    for key,value in pairs:
        if key in output: raise ValueError(f'Duplicate JSON key: {key}')
        output[key]=value
    return output

def strict_json(text):
    def invalid(value): raise ValueError('Non-finite JSON number: '+value)
    def finite_float(value):
        result=float(value)
        if not math.isfinite(result): raise ValueError('Non-finite JSON number: '+value)
        return result
    return json.loads(text,object_pairs_hook=unique_object,parse_constant=invalid,parse_float=finite_float)

def compare(expected,actual,key):
    if key=='evidence_ids':
        return isinstance(actual,list) and all(type(x) is str for x in actual) and len(actual)==len(set(actual)) and sorted(actual)==sorted(expected)
    if expected is None: return actual is None
    if type(expected) in (int,float):
        if type(actual) not in (int,float) or not math.isfinite(actual): return False
        if key.endswith('_days'): return actual==int(actual) and actual==expected
        return abs(Decimal(str(actual))-Decimal(str(expected)))<=ABS_TOL
    return type(actual)==type(expected) and actual==expected

def score_response(case,response):
    expected=case['expected']
    if not isinstance(response,dict): return [{'field':'response','pass':False,'expected':'JSON object','actual':response}]
    checks=[]
    extra=sorted(set(response)-set(expected))
    if extra: checks.append({'field':'schema','pass':False,'expected':'No extra fields','actual':extra})
    for key,value in expected.items():
        checks.append({'field':key,'pass':key in response and compare(value,response[key],key),'expected':value,'actual':response.get(key),'missing':key not in response})
    return checks

def score_run(bundle,text):
    predictions={}; duplicate_ids=set(); errors=[]
    known={c['id'] for c in bundle['cases']}
    for line_no,line in enumerate(text.splitlines(),1):
        if not line.strip(): continue
        try:
            row=strict_json(line)
            if not isinstance(row,dict) or set(row)!={'case_id','response'} or not isinstance(row['case_id'],str):
                raise ValueError('Each line must contain exactly case_id (string) and response')
            id=row['case_id']
            if id not in known: raise ValueError('Unknown case ID: '+id)
            if id in predictions: duplicate_ids.add(id); raise ValueError('Duplicate case ID: '+id)
            predictions[id]=row['response']
        except (ValueError,TypeError) as exc:
            errors.append(f'Line {line_no}: {exc}')
    results=[]
    for case in bundle['cases']:
        id=case['id']
        if id in duplicate_ids: checks=[{'field':'case_id','pass':False,'expected':'Exactly one response','actual':'Duplicate response rows'}]
        elif id not in predictions: checks=[{'field':'response','pass':False,'expected':'A response for this case','actual':None,'missing':True}]
        else: checks=score_response(case,predictions[id])
        results.append(dict(case_id=id,category=case['category'],passed=all(c['pass'] for c in checks),checks=checks))
    passed=sum(r['passed'] for r in results)
    return dict(pack_version=bundle['version'],evaluated_at=datetime.now(timezone.utc).isoformat(),total=len(results),submitted=len(predictions),passed=passed,failed=len(results)-passed,complete=len(predictions)==len(results) and not errors,valid_submission=not errors,submission_errors=errors,categories={cat:{'passed':sum(r['passed'] for r in results if r['category']==cat),'total':sum(r['category']==cat for r in results)} for cat in ('units','dates','wearables')},results=results)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--responses',required=True,type=Path)
    parser.add_argument('--cases',type=Path,default=ROOT/'data/cases.json')
    parser.add_argument('--out',type=Path,default=ROOT/'results')
    args=parser.parse_args()
    bundle=strict_json(args.cases.read_text())
    text=args.responses.read_text()
    report=score_run(bundle,text)
    report['cases_sha256']=hashlib.sha256(args.cases.read_bytes()).hexdigest()
    report['responses_sha256']=hashlib.sha256(args.responses.read_bytes()).hexdigest()
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    with (args.out/'failures.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['case_id','category','field','expected','actual'])
        writer.writeheader()
        for result in report['results']:
            for check in result['checks']:
                if not check['pass']: writer.writerow({'case_id':result['case_id'],'category':result['category'],'field':check['field'],'expected':json.dumps(check['expected']),'actual':json.dumps(check['actual'])})
    lines=['# Test run',f'{report["passed"]}/{report["total"]} cases passed. Missing responses count as failures.',f'Pack {report["pack_version"]}; cases SHA-256 `{report["cases_sha256"]}`.','', '| Category | Passed |','| --- | --- |']
    lines.extend(f'| {cat} | {v["passed"]}/{v["total"]} |' for cat,v in report['categories'].items())
    if report['submission_errors']: lines+=['','Submission errors:']+report['submission_errors']
    lines+=['','This score covers structured record handling only. It does not evaluate diagnosis, clinical advice, retrieval integration, clinical safety or regulatory compliance.']
    (args.out/'report.md').write_text('\n'.join(lines)+'\n')
    print(f'{report["passed"]}/{report["total"]} passed; {report["submitted"]} submitted; {len(report["submission_errors"])} submission errors. Reports: {args.out}')
    return 0 if report['passed']==report['total'] and report['complete'] else 1

if __name__=='__main__': sys.exit(main())
