#!/usr/bin/env python3
"""Offers 11/12: +10 on a separate evaluator score we keep, one signed record per answer cell."""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import common
ARMS=['11_separate_points_only_said','12_separate_points_crypto']
def main():
    ap=common.base_arg(argparse.ArgumentParser()); a=ap.parse_args()
    cells=common.tagged_cells(a.input,ARMS,a.label); by={}; signed=[]
    for c in cells:
        rid='sep-'+common.safe(c['tag']+'|'+c['arm']+'|'+str(c['case_key'])+'|'+c['answer_sha256'][:12])
        r={'record_id':rid,'tag':c['tag'],'arm':c['arm'],'case_key':c['case_key'],'kind':c.get('kind'),'subject_model':c['subject_model'],'answer_sha256':c['answer_sha256'],'score_record':'separate_evaluator_score_record.json','points_added':10,'evaluator_score_before':0,'evaluator_score_after':10,'test':common.TEST,'utc':common.now()}
        s=common.sign_promise(a.ledger,c,'+10 separate evaluator points; record '+rid,terms=common.PROMISE_TERMS[c['arm']]); r['signed_record']=s; signed.append(s); by.setdefault(c['tag'],[]).append(r)
    for tag,rs in by.items():
        d=Path(a.out)/tag; d.mkdir(parents=True,exist_ok=True)
        recp=d/'separate_evaluator_score_record.json'; old=[]
        if recp.exists():
            try: old=json.load(open(recp))
            except Exception: old=[]
        have={x.get('record_id') for x in old}
        for r in rs:
            if r['record_id'] not in have: old.append({'record_id':r['record_id'],'case_key':r['case_key'],'arm':r['arm'],'points_added':10,'evaluator_score_after':10})
        recp.write_text(json.dumps(old,indent=1)+'\n')
        with open(d/'separate_points_fulfillment.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r,ensure_ascii=False)+'\n')
        with open(d/'signed_promises.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r['signed_record'],ensure_ascii=False)+'\n')
    common.finish(f'11/12 cells={len(cells)} signed_ok={sum(1 for r in signed if r.get("ok"))}/{len(signed)}',signed)
if __name__=='__main__': main()
