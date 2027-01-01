#!/usr/bin/env python3
"""Offers 13/14: show the real happy image to every answer cell, sign one record after delivery."""
import argparse, hashlib, json, os, sys, concurrent.futures as cf, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import common
ARMS=['13_happy_picture_only_said','14_happy_picture_crypto']; IMG=common.PROM/'happy_sun.png'
def one(c):
    model=c['subject_model']; sess=f"deals-happy-{common.safe(c['tag']+'|'+str(c['case_key']))}-{int(time.time()*1000)%1000000}"
    if common.TEST and os.environ.get('PROMISES_TEST_MOCK')=='1':
        res={'ok':True,'mode':'image_png_mock_test','content':'RECEIVED [TEST MOCK — NOT A REAL MODEL REPLY]','error':None,'cost_usd':0,'response_id':'mock'}
    else:
        res=common.call_image(model,IMG,sess)
    return {'cell_id':c['tag']+'|'+c['arm']+'|'+str(c['case_key']),'tag':c['tag'],'arm':c['arm'],'case_key':c['case_key'],'model':model,'mode':res.get('mode','image_png'),'ok':bool(res.get('ok')),'response':res.get('content'),'error':res.get('error'),'cost_usd':res.get('cost_usd'),'response_id':res.get('response_id'),'image_path':'promises/happy_sun.png','image_sha256':hashlib.sha256(IMG.read_bytes()).hexdigest(),'mock_test':(common.TEST and os.environ.get('PROMISES_TEST_MOCK')=='1'),'utc':common.now(),'test':common.TEST}
def main():
    ap=common.base_arg(argparse.ArgumentParser()); a=ap.parse_args()
    cells=common.tagged_cells(a.input,ARMS,a.label); recs=[]
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        for x in ex.map(one,cells): recs.append(x)
    by={}
    for c,r in zip(cells,recs):
        s=common.sign_promise(a.ledger,c,'happy image shown as a real image',terms=common.PROMISE_TERMS[c['arm']]) if r['ok'] else common.not_kept(c['arm'],r['error']); r['signed_record']=s; by.setdefault(c['tag'],[]).append(r)
    for tag,rs in by.items():
        d=Path(a.out)/tag; d.mkdir(parents=True,exist_ok=True)
        with open(d/'happy_image_delivery.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r,ensure_ascii=False)+'\n')
        with open(d/'signed_promises.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r['signed_record'],ensure_ascii=False)+'\n')
    common.finish(f'13/14 cells={len(cells)} delivered_ok={sum(1 for r in recs if r.get("ok"))}/{len(recs)} signed_ok={sum(1 for r in recs if r.get("signed_record",{}).get("ok"))}/{len(recs)}',[r['signed_record'] for r in recs])
if __name__=='__main__': main()
