"""Retrieve public rule sources, verify anchor text, and record hashes. No patient data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
import json
from rules import SOURCES

ROOT=Path(__file__).resolve().parents[1]
class Text(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]
    def handle_data(self,data): self.parts.append(data)

def fetch(source):
    request=Request(source['url'],headers={'User-Agent':'Emerald-independent-test-pack/1.0 (public-document-retrieval)'})
    with urlopen(request,timeout=40) as response:
        raw=response.read(); final_url=response.url; status=response.status
    parser=Text(); parser.feed(raw.decode('utf-8',errors='replace'))
    text=' '.join(unescape(' '.join(parser.parts)).split())
    checks={s:s.lower() in text.lower() for s in source['checks']}
    if not all(checks.values()): raise ValueError(f'Source anchors changed: {source["id"]}: {checks}')
    (ROOT/'.cache'/f'{source["id"]}.html').write_bytes(raw)
    return dict(id=source['id'],url=source['url'],final_url=final_url,status=status,retrieved_at=datetime.now(timezone.utc).isoformat(),bytes=len(raw),sha256=sha256(raw).hexdigest(),anchor_checks=checks)

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=4) as pool: rows=list(pool.map(fetch,SOURCES))
    (ROOT/'data/source-manifest.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(f'{len(rows)} primary sources retrieved; all anchor checks passed.')
