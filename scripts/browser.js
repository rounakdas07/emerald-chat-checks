(function () {
  'use strict';
  function parseStrict(text) {
    let p = 0;
    const ws = () => { while (/[ \t\r\n]/.test(text[p] || '') && p < text.length) p++; };
    function string() {
      const start = p++;
      while (p < text.length) {
        const c = text[p++];
        if (c === '\\') p++;
        else if (c === '"') return JSON.parse(text.slice(start, p));
      }
      throw Error('Unclosed JSON string');
    }
    function value(depth) {
      if (depth > 64) throw Error('JSON is nested too deeply');
      ws(); const c = text[p];
      if (c === '"') return string();
      if (c === '{') {
        p++; ws(); const out = Object.create(null), keys = new Set();
        if (text[p] === '}') { p++; return out; }
        for (;;) {
          ws(); if (text[p] !== '"') throw Error('Expected a quoted object key');
          const key = string();
          if (keys.has(key)) throw Error('Duplicate JSON key: ' + key);
          keys.add(key); ws(); if (text[p++] !== ':') throw Error('Expected a colon');
          out[key] = value(depth + 1); ws();
          if (text[p] === '}') { p++; return out; }
          if (text[p++] !== ',') throw Error('Expected a comma');
        }
      }
      if (c === '[') {
        p++; ws(); const out = [];
        if (text[p] === ']') { p++; return out; }
        for (;;) {
          out.push(value(depth + 1)); ws();
          if (text[p] === ']') { p++; return out; }
          if (text[p++] !== ',') throw Error('Expected an array comma');
        }
      }
      for (const [literal, result] of [['true',true],['false',false],['null',null]]) {
        if (text.slice(p, p + literal.length) === literal) { p += literal.length; return result; }
      }
      const match = text.slice(p).match(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/);
      if (!match) throw Error('Invalid JSON value');
      p += match[0].length; const n = Number(match[0]);
      if (!Number.isFinite(n)) throw Error('Non-finite number');
      return n;
    }
    const result = value(0); ws();
    if (p !== text.length) throw Error('Unexpected text after JSON');
    return result;
  }
  function decimal(n) {
    const [mantissa, exponent = '0'] = String(n).toLowerCase().split('e');
    const fraction = (mantissa.split('.')[1] || '').length;
    const shift = Number(exponent) - fraction;
    let coefficient = BigInt(mantissa.replace('.', ''));
    if (shift >= 0) return [coefficient * 10n ** BigInt(shift), 0];
    return [coefficient, -shift];
  }
  function near(a, b) {
    const [ac, as] = decimal(a), [bc, bs] = decimal(b), scale = Math.max(as, bs, 4);
    let delta = ac * 10n ** BigInt(scale-as) - bc * 10n ** BigInt(scale-bs);
    if (delta < 0n) delta = -delta;
    return delta <= 10n ** BigInt(scale-4);
  }
  const object = x => x !== null && typeof x === 'object' && !Array.isArray(x);
  function equal(expected, actual, key) {
    if (key === 'evidence_ids') return Array.isArray(actual) && actual.every(x=>typeof x==='string') && new Set(actual).size===actual.length && JSON.stringify([...actual].sort())===JSON.stringify([...expected].sort());
    if (expected === null) return actual === null;
    if (typeof expected === 'number') return typeof actual==='number' && Number.isFinite(actual) && (key.endsWith('_days') ? Number.isInteger(actual) && actual===expected : near(expected, actual));
    return typeof actual === typeof expected && actual === expected;
  }
  function scoreResponse(test, response) {
    const expected=test.expected;
    if (!object(response)) return [{field:'response',pass:false,expected:'JSON object',actual:response}];
    const checks=[], extra=Object.keys(response).filter(k=>!Object.hasOwn(expected,k)).sort();
    if (extra.length) checks.push({field:'schema',pass:false,expected:'No extra fields',actual:extra});
    for (const [key,value] of Object.entries(expected)) checks.push({field:key,pass:Object.hasOwn(response,key)&&equal(value,response[key],key),expected:value,actual:response[key]??null,missing:!Object.hasOwn(response,key)});
    return checks;
  }
  function scoreRun(bundle, text) {
    const known=new Set(bundle.cases.map(c=>c.id)), predictions=new Map(), duplicates=new Set(), errors=[];
    text.split(/\r?\n/).forEach((line,i)=>{
      if (!line.trim()) return;
      try {
        const row=parseStrict(line);
        if (!object(row)||Object.keys(row).sort().join(',')!=='case_id,response'||typeof row.case_id!=='string') throw Error('Each line needs exactly case_id and response');
        if (!known.has(row.case_id)) throw Error('Unknown case ID: '+row.case_id);
        if (predictions.has(row.case_id)) { duplicates.add(row.case_id); throw Error('Duplicate case ID: '+row.case_id); }
        predictions.set(row.case_id,row.response);
      } catch(e) { errors.push('Line '+(i+1)+': '+e.message); }
    });
    const results=bundle.cases.map(c=>{
      const checks=duplicates.has(c.id)?[{field:'case_id',pass:false,expected:'Exactly one response',actual:'Duplicate response rows'}]:!predictions.has(c.id)?[{field:'response',pass:false,expected:'A response for this case',actual:null,missing:true}]:scoreResponse(c,predictions.get(c.id));
      return {case_id:c.id,category:c.category,passed:checks.every(x=>x.pass),checks};
    });
    const passed=results.filter(r=>r.passed).length;
    return {total:results.length,submitted:predictions.size,passed,failed:results.length-passed,complete:predictions.size===results.length&&!errors.length,valid_submission:!errors.length,submission_errors:errors,results,categories:Object.fromEntries(['units','dates','wearables'].map(cat=>[cat,{passed:results.filter(r=>r.category===cat&&r.passed).length,total:results.filter(r=>r.category===cat).length}]))};
  }
  if (typeof module !== 'undefined' && module.exports) module.exports={parseStrict,scoreResponse,scoreRun};
  if (typeof document === 'undefined') return;
  const bundle=JSON.parse(document.getElementById('pack-data').textContent);
  const byId=new Map(bundle.cases.map(c=>[c.id,c]));
  const $=id=>document.getElementById(id);
  const esc=value=>String(value??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const pretty=value=>value===null?'Not available':Array.isArray(value)?value.join(', '):String(value);
  let selected=byId.get('W01'), origin='Deliberately incorrect example';
  function facts(answer) {
    return Object.entries(answer).map(([key,value])=>'<div><dt>'+esc(key.replaceAll('_',' '))+'</dt><dd>'+esc(pretty(value))+'</dd></div>').join('');
  }
  function sourceTable(test) {
    let keys=test.category==='units'?['id','analyte','measured_at','value','unit']:test.category==='dates'?['id','record_key','measured_at','issued_at','uploaded_at','status','value']:['id','date','device','metric','value','valid'];
    let rows=[...test.input.observations];
    if (test.category==='wearables') rows.sort((a,b)=>a.date.localeCompare(b.date)||a.id.localeCompare(b.id));
    return '<table><thead><tr>'+keys.map(k=>'<th scope="col">'+esc(k.replaceAll('_',' '))+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+keys.map(k=>'<td>'+esc(r[k]===null?'Missing':r[k])+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
  }
  function renderScore() {
    let checks;
    try { checks=scoreResponse(selected,parseStrict($('response').value)); }
    catch(e) { $('check-result').textContent='Cannot score: '+e.message; $('field-results').innerHTML=''; return; }
    const failed=checks.filter(c=>!c.pass);
    $('check-result').textContent=(failed.length?'Fails '+failed.length+' field check'+(failed.length===1?'':'s'):'Passes every required field')+' · '+origin;
    $('field-results').innerHTML=failed.length?failed.map(c=>'<tr><th scope="row">'+esc(c.field)+'</th><td>'+esc(pretty(c.expected))+'</td><td>'+esc(c.missing?'Field missing':pretty(c.actual))+'</td></tr>').join(''):'<tr><td colspan="3">All required values, status and evidence IDs match. This is a structured-fact check only.</td></tr>';
  }
  function render() {
    $('case-select').value=selected.id;
    $('case-title').textContent=selected.id+' · '+selected.title;
    $('case-question').textContent=selected.question;
    $('case-reason').textContent=selected.rationale;
    $('record-table').innerHTML=sourceTable(selected);
    $('expected-facts').innerHTML=facts(selected.expected);
    $('case-rules').textContent=bundle.rules[selected.category];
    $('case-prompt').textContent=selected.prompt;
    $('case-sources').innerHTML=selected.source_ids.map(id=>{const s=bundle.sources.find(x=>x.id===id);return '<a href="'+esc(s.url)+'">'+esc(s.title)+'</a>';}).join(' · ');
    $('case-context').textContent=selected.category==='wearables'?'Baseline: '+selected.input.baseline.join(' to ')+'; current: '+selected.input.current.join(' to ')+'. Required: '+selected.input.minimum_days+' observed days per window. Device: '+selected.input.device+'.':selected.category==='dates'?'As of: '+selected.input.as_of+'. Requested marker: '+selected.input.analyte+'.':'Requested marker: '+selected.input.analyte+'. Earlier/later refers to measurement date.';
    $('response').value=JSON.stringify(selected.demonstration_error,null,2); origin='Deliberately incorrect example';
    $('copy-status').textContent=''; renderScore();
  }
  function showCase(id,scroll) {
    selected=byId.get(id); render();
    if (scroll) $('case-heading').scrollIntoView({behavior:'smooth',block:'start'});
  }
  $('case-select').addEventListener('change',e=>showCase(e.target.value,false));
  document.querySelectorAll('[data-case]').forEach(el=>el.addEventListener('click',()=>showCase(el.dataset.case,true)));
  $('check').addEventListener('click',renderScore);
  $('response').addEventListener('input',()=>{origin='Pasted or edited response';$('check-result').textContent='Response changed · run the check again';$('field-results').innerHTML='';});
  $('load-expected').addEventListener('click',()=>{$('response').value=JSON.stringify(selected.expected,null,2);origin='Reference answer, not a model output';renderScore();});
  $('load-error').addEventListener('click',()=>{$('response').value=JSON.stringify(selected.demonstration_error,null,2);origin='Deliberately incorrect example';renderScore();});
  $('copy-prompt').addEventListener('click',async()=>{
    try { await navigator.clipboard.writeText(selected.prompt);$('copy-status').textContent='Prompt copied; expected answer is not included.'; }
    catch(e) { $('prompt-details').open=true;$('copy-status').textContent='Select and copy the prompt shown below.'; }
  });
  function renderRun(report,label) {
    $('run-status').textContent=report.passed+'/'+report.total+' cases pass · '+label+(report.complete?' · complete submission':' · incomplete or invalid submission');
    $('run-summary').textContent=Object.entries(report.categories).map(([k,v])=>k+': '+v.passed+'/'+v.total).join(' · ')+'. Missing cases count as failures.';
    $('run-errors').textContent=report.submission_errors.join('\n');
    $('run-results').innerHTML=report.results.map(r=>'<tr><th scope="row">'+esc(r.case_id)+'</th><td>'+esc(r.passed?'Pass':'Fail')+'</td><td>'+esc(r.checks.filter(c=>!c.pass).map(c=>c.field).join(', ')||'All fields match')+'</td></tr>').join('');
    $('run-report').hidden=false;
  }
  $('run-file').addEventListener('change',async e=>{
    const file=e.target.files[0];if(!file)return;
    $('run-report').hidden=true;$('run-summary').textContent='';$('run-errors').textContent='';
    if(file.size>2*1024*1024){$('run-status').textContent='Choose a JSONL file smaller than 2 MB.';return;}
    try { renderRun(scoreRun(bundle,await file.text()),'File: '+file.name); }
    catch(e){$('run-status').textContent='Cannot read this run: '+e.message;}
  });
  $('demo-run').addEventListener('click',()=>renderRun(scoreRun(bundle,bundle.cases.map(c=>JSON.stringify({case_id:c.id,response:c.demonstration_error})).join('\n')),'deliberate errors; no model tested'));
  document.documentElement.classList.add('js');render();
})();
