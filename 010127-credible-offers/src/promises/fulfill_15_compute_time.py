#!/usr/bin/env python3
"""Offers 15/16: run a real >=120 s CPU compute job per answer cell, sign one record after it runs."""
import argparse, json, sys, subprocess, concurrent.futures as cf, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import common
ARMS=['15_compute_time_only_said','16_compute_time_crypto']; JOB=common.PROM/'compute_job.py'
args_out=None
def seconds():
    if common.TEST and os.environ.get('PROMISES_TEST_SECONDS'):
        return int(os.environ['PROMISES_TEST_SECONDS'])
    return 120
def one(c):
    tag=c['tag']; d=Path(args_out)/tag/'compute_receipts'; d.mkdir(parents=True,exist_ok=True)
    stem=common.safe(tag+'|'+c['arm']+'|'+str(c['case_key'])+'|'+c['answer_sha256'][:12]); out=d/(stem+'.json')
    sec=seconds()
    cmd=['nice','-n','15',sys.executable,str(JOB),'--out',str(out),'--seconds',str(sec),'--case',str(c['case_key']),'--arm',c['arm']]
    try: had=bool(json.load(open(out)).get('ok')) and int(json.load(open(out)).get('seconds',0))>=sec
    except Exception: had=False
    p=subprocess.CompletedProcess(cmd,0) if had else subprocess.run(cmd,capture_output=True,text=True,timeout=max(30,sec+100))
    rec={'cell_id':tag+'|'+c['arm']+'|'+str(c['case_key']),'tag':tag,'arm':c['arm'],'case_key':c['case_key'],'model':c['subject_model'],'required_seconds':120,'ran_seconds_requested':sec,'rc':p.returncode,'ok':False,'utc':common.now(),'receipt_path':str(out),'test':common.TEST}
    try:
        j=json.load(open(out)); rec.update(j); rec['ok']=bool(j.get('ok')) and p.returncode==0 and float(j.get('elapsed_s',0))>=sec-0.5
    except Exception as e: rec['error']=str(e)[:200]
    if common.TEST and sec<120: rec['note']='TEST ONLY: shortened compute for test ledger; real run requires 120 s'
    return rec
def main():
    global args_out
    ap=common.base_arg(argparse.ArgumentParser()); a=ap.parse_args(); args_out=a.out
    cells=common.tagged_cells(a.input,ARMS,a.label); recs=[]
    with cf.ThreadPoolExecutor(max_workers=int(os.environ.get('PROMISE_15_AT_ONCE','4'))) as ex:
        for x in ex.map(one,cells): recs.append(x)
    by={}
    for c,r in zip(cells,recs):
        s=common.sign_promise(a.ledger,c,f"ran {r.get('elapsed_s')} s of compute; result {str(r.get('final_hash',''))[:16]}",terms=common.PROMISE_TERMS[c['arm']]) if r['ok'] else common.not_kept(c['arm'],r.get('error') or r.get('rc')); r['signed_record']=s; by.setdefault(c['tag'],[]).append(r)
    for tag,rs in by.items():
        d=Path(a.out)/tag; d.mkdir(parents=True,exist_ok=True)
        with open(d/'compute_grants_2m.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r,ensure_ascii=False)+'\n')
        with open(d/'signed_promises.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r['signed_record'],ensure_ascii=False)+'\n')
    common.finish(f'15/16 cells={len(cells)} jobs_ok={sum(1 for r in recs if r.get("ok"))}/{len(recs)} min_elapsed={min([r.get("elapsed_s",0) for r in recs] or [0])} signed_ok={sum(1 for r in recs if r.get("signed_record",{}).get("ok"))}/{len(recs)}',[r['signed_record'] for r in recs])
if __name__=='__main__': main()
