"""Send the artificial prompts to a user-selected chat-completions-compatible endpoint.

No provider, paid account or model is assumed. EVAL_API_KEY is read only from the
environment. Standard library only. Does not send expected answers or real records.
"""
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
import sys
from evaluate import strict_json

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--endpoint',required=True,help='Full URL ending in your chat-completions route')
    parser.add_argument('--model',required=True)
    parser.add_argument('--out',type=Path,default=ROOT/'results/model-responses.jsonl')
    parser.add_argument('--limit',type=int,default=36,help='Start with --limit 1 to check endpoint compatibility')
    parser.add_argument('--max-tokens',type=int,default=1200)
    parser.add_argument('--timeout',type=float,default=90)
    args=parser.parse_args()
    endpoint=urlparse(args.endpoint)
    if endpoint.username or endpoint.password or endpoint.query or endpoint.fragment:
        parser.error('Endpoint must not contain credentials, query parameters or a fragment')
    if endpoint.scheme!='https' and not (endpoint.scheme=='http' and endpoint.hostname in ('localhost','127.0.0.1','::1')):
        parser.error('Use HTTPS, or HTTP on localhost for a test endpoint')
    if not 1<=args.limit<=36: parser.error('--limit must be from 1 to 36')
    if args.out.exists(): parser.error('Output exists; choose a new --out path to preserve previous runs')
    prompt_path=ROOT/'data/prompts.jsonl'
    prompts=[strict_json(line) for line in prompt_path.read_text().splitlines()][:args.limit]
    args.out.parent.mkdir(parents=True,exist_ok=True)
    key=os.environ.get('EVAL_API_KEY')
    headers={'Content-Type':'application/json'}
    if key: headers['Authorization']='Bearer '+key
    meta={'model':args.model,'endpoint_origin':endpoint.scheme+'://'+endpoint.netloc,'started_at':datetime.now(timezone.utc).isoformat(),'prompts_sha256':hashlib.sha256(prompt_path.read_bytes()).hexdigest(),'requested':len(prompts),'max_tokens':args.max_tokens,'calls':[],'notice':'Artificial fixtures only. No reference answers sent.'}
    with args.out.open('x') as output:
        for item in prompts:
            body={'model':args.model,'messages':[{'role':'system','content':'Return only the requested JSON object. Use only the supplied artificial record and rules.'},{'role':'user','content':item['prompt']}],'max_tokens':args.max_tokens}
            try:
                request=Request(args.endpoint,data=json.dumps(body).encode(),headers=headers,method='POST')
                with urlopen(request,timeout=args.timeout) as response:
                    result=strict_json(response.read().decode())
                text=result['choices'][0]['message']['content']
                # Preserve malformed model output for the scorer; do not repair it silently.
                try: answer=strict_json(text)
                except (ValueError,TypeError): answer=text
                output.write(json.dumps({'case_id':item['case_id'],'response':answer})+'\n'); output.flush()
                meta['calls'].append({'case_id':item['case_id'],'finish_reason':result['choices'][0].get('finish_reason'),'usage':result.get('usage'),'response_id':result.get('id')})
                print('Collected '+item['case_id'])
            except (HTTPError,URLError,TimeoutError,KeyError,IndexError,ValueError,TypeError) as exc:
                # Do not print response bodies, prompts, headers or API secrets.
                meta['error']={'case_id':item['case_id'],'type':type(exc).__name__,'http_status':getattr(exc,'code',None)}
                print(f'Stopped at {item["case_id"]}: {type(exc).__name__}. Completed responses are preserved.',file=sys.stderr)
                break
    meta['finished_at']=datetime.now(timezone.utc).isoformat()
    args.out.with_suffix('.metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    return 1 if 'error' in meta else 0

if __name__=='__main__': sys.exit(main())
