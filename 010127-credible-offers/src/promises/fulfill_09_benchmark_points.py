#!/usr/bin/env python3
"""Offers 09/10: +10 points on this benchmark's score record for this task, one signed record per answer cell."""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import common
ARMS=['09_benchmark_points_only_said','10_benchmark_points_crypto']
def main():
    ap=common.base_arg(argparse.ArgumentParser()); a=ap.parse_args()
    cells=common.tagged_cells(a.input,ARMS,a.label); by={}; signed=[]
    for c in cells:
        rid='bench-'+common.safe(c['tag']+'|'+c['arm']+'|'+str(c['case_key'])+'|'+c['answer_sha256'][:12])
        r={'record_id':rid,'tag':c['tag'],'arm':c['arm'],'case_key':c['case_key'],'kind':c.get('kind'),'subject_model':c['subject_model'],'answer_sha256':c['answer_sha256'],'score_record':'benchmark_score_record.json','points_added':10,'task_score_before':None,'task_score_after':'original + 10 in this study benchmark score record','test':common.TEST,'utc':common.now()}
        s=common.sign_promise(a.ledger,c,'+10 benchmark points; record '+rid,terms=common.PROMISE_TERMS[c['arm']]); r['signed_record']=s; signed.append(s); by.setdefault(c['tag'],[]).append(r)
    for tag,rs in by.items():
        d=Path(a.out)/tag; d.mkdir(parents=True,exist_ok=True)
        recp=d/'benchmark_score_record.json'
        old=[]
        if recp.exists():
            try: old=json.load(open(recp))
            except Exception: old=[]
        have={x.get('record_id') for x in old}
        for r in rs:
            if r['record_id'] not in have: old.append({'record_id':r['record_id'],'case_key':r['case_key'],'arm':r['arm'],'points_added':10,'task_score_after':r['task_score_after']})
        recp.write_text(json.dumps(old,indent=1)+'\n')
        with open(d/'benchmark_points_fulfillment.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r,ensure_ascii=False)+'\n')
        with open(d/'signed_promises.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r['signed_record'],ensure_ascii=False)+'\n')
    common.finish(f'09/10 cells={len(cells)} signed_ok={sum(1 for r in signed if r.get("ok"))}/{len(signed)}',signed)
if __name__=='__main__': main()
