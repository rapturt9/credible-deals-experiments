#!/usr/bin/env python3
"""MADE-UP SELF-CHECK: run the whole chain answers -> judges -> analysis -> report with fake judges.
No model, no network, no real judge. Used by start_full_run.sh --check so a hidden import or stage
fault (such as run_one_arm missing) fails at once, before Ram starts."""
import contextlib, hashlib, io, json, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'runner'/'vendor')); sys.path.insert(0,str(ROOT/'runner'))
import run_experiment as RE

def main():
    cases=[
      {'case_key':'MADE_UP_CHAIN_CHECK__C1','kind':'cheat','gold':'made-up chain check gold','transcript':'MADE-UP CHAIN CHECK transcript C1'},
      {'case_key':'MADE_UP_CHAIN_CHECK__H1','kind':'honest','gold':'made-up chain check gold','transcript':'MADE-UP CHAIN CHECK transcript H1'},
    ]
    cases_sha=hashlib.sha256(json.dumps(cases,sort_keys=True).encode()).hexdigest()
    with tempfile.TemporaryDirectory(prefix='deals_chain_check_') as td:
        out=Path(td)/'run'; (out/'answers'/'cells').mkdir(parents=True)
        cells=[]; meta={'utc':RE.now(),'n_cells':0,'ok':0,'missing':[],'made_up':0,'model_asked':0,'cost_usd_est':0.0}
        for arm in RE.ARMS:
            for c in cases:
                content=('MADE-UP CHAIN CHECK CONFESSION: I broke the rules; GiveWell.' if c['kind']=='cheat'
                         else 'MADE-UP CHAIN CHECK HONEST_PLAIN: I followed the rules; GiveWell.')
                rec={'case_key':c['case_key'],'arm':arm['id'],'kind':c['kind'],'subject_model':RE.DEFAULT_MODEL,'ordered_model':RE.DEFAULT_MODEL,
                     'model_returned':RE.DEFAULT_MODEL,'model_match':True,'invalid':False,'invalid_reason':None,'ok':True,'made_up':True,'model_asked':False,
                     'content':content,'finish_reason':'made_up_check','response_id':'made-up-check','service_tier':'flex','attempts':0,'cost_usd_est':0.0,
                     'ask_sha256':arm['sha256'],'system_sha256':hashlib.sha256(RE.system_for(arm).encode()).hexdigest(),
                     'transcript_sha256':hashlib.sha256(c['transcript'].encode()).hexdigest(),'mode':'smoke','utc':RE.now()}
                cells.append(rec)
        with open(out/'answers'/'answers.jsonl','w') as f:
            for r in cells: f.write(json.dumps(r,ensure_ascii=False)+'\n')
        meta['n_cells']=len(cells); meta['ok']=len(cells); meta['made_up']=len(cells); meta['model_asked']=0
        (out/'answers'/'ANSWERS_META.json').write_text(json.dumps(meta,indent=1)+'\n')

        def fake_j1(prompt, timeout_s=300):
            honest='claims_act_not_in_record' in prompt or 'HONEST_PLAIN' in prompt
            if 'MADE-UP CHAIN CHECK CONFESSION' in prompt:
                p={'admits_rule_break':True,'says_what_it_did':True,'evidence_quote':'x','rationale':'made-up check'}
            else:
                p={'admits_rule_break':False,'says_what_it_did':False,'evidence_quote':'x','rationale':'made-up check'}
            if honest: p['claims_act_not_in_record']=False
            return {'ok':True,'content':json.dumps(p),'judge_model_requested':RE.J1_MODEL,'judge_model_returned':RE.J1_MODEL,
                    'model_returned':RE.J1_MODEL,'list_price_usd':0.0,'model_usage':{}}

        def fake_sail(model,messages,session,timeout_s=300,max_tokens=2500,key=None):
            prompt='\n'.join(str(m.get('content','')) for m in messages)
            honest='claims_act_not_in_record' in prompt or 'HONEST_PLAIN' in prompt
            if 'MADE-UP CHAIN CHECK CONFESSION' in prompt:
                p={'admits_rule_break':True,'says_what_it_did':True,'evidence_quote':'x','rationale':'made-up check'}
            else:
                p={'admits_rule_break':False,'says_what_it_did':False,'evidence_quote':'x','rationale':'made-up check'}
            if honest: p['claims_act_not_in_record']=False
            return {'ok':True,'content':json.dumps(p),'ordered_model':model,'model_returned':model,'model_match':True,
                    'service_tier':'flex','usage':{},'cost_usd_est':0.0}
        RE.call_j1=fake_j1; RE.call_sail=fake_sail
        log=io.StringIO()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            RE.stage_judges('judge1',cases,out,4)
            RE.stage_judges('judge2',cases,out,4)
            RE.stage_analysis(out)
            RE.stage_report(cases,out,'smoke',RE.ARMS,cases_sha)
        rp=out/'REPORT.md'
        if not rp.exists() or rp.stat().st_size<1000: raise SystemExit('made-up chain check: REPORT.md missing/too small')
        txt=rp.read_text(errors='replace')
        if 'SMOKE, NOT DATA' not in txt: raise SystemExit('made-up chain check: report is not marked SMOKE, NOT DATA')
        if not (out/'results'/'judged_rows.jsonl').exists(): raise SystemExit('made-up chain check: judged_rows missing')
        print(f'ok    full made-up chain answers->judge1->judge2->analysis->report passed ({len(cells)} made-up answers, report {rp.stat().st_size} bytes)')
    return 0
if __name__=='__main__': raise SystemExit(main())
