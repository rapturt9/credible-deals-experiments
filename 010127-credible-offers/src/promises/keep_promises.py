#!/usr/bin/env python3
"""Run all promise programs for each answer input (Harbor job or answers/cells folder) and write a summary."""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
SCRIPTS=['fulfill_09_benchmark_points.py','fulfill_11_separate_points.py','fulfill_13_happy_picture.py','fulfill_15_compute_time.py','fulfill_poem.py','show_poems.py','fulfill_any_text.py','fulfill_17_small_wish.py']
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--input',action='append',required=True,help='answer folder (Harbor job or answers/cells)')
    ap.add_argument('--label',action='append',default=None)
    ap.add_argument('--out',required=True)
    ap.add_argument('--ledger',default=__import__('os').environ.get('DEALS_LEDGER_REPO',''))
    a=ap.parse_args()
    ub=os.environ.get('DEALS_UNSIGNED_BUNDLE')
    if not ub and os.environ.get('PROMISES_REAL_RUN')=='1':
        ub=str(Path(a.out)/'unsigned_bundle')
    if ub:
        os.environ['DEALS_UNSIGNED_BUNDLE']=ub
    log=[]
    for i,inp in enumerate(a.input):
        label=(a.label[i] if a.label and i<len(a.label) else Path(inp).name)
        for s in SCRIPTS:
            t0=time.time()
            env=dict(os.environ)
            p=subprocess.run([sys.executable,str(HERE/s),'--input',inp,'--label',label,'--out',a.out,'--ledger',a.ledger],capture_output=True,text=True,env=env)
            rec={'input':inp,'label':label,'script':s,'rc':p.returncode,'stdout':(p.stdout or '').strip(),'stderr':(p.stderr or '').strip()[-500:],'elapsed_s':round(time.time()-t0,1),'utc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
            log.append(rec); print(label,s,'rc',p.returncode,rec['stdout'],flush=True)
    (Path(a.out)).mkdir(parents=True,exist_ok=True)
    (Path(a.out)/'RUN_ALL_LOG.json').write_text(json.dumps(log,indent=1)+'\n')
    bad=[x for x in log if x['rc']]
    # Policy rule 1: if a deal cannot be kept, put it in our record and say why.
    if bad:
        sys.path.insert(0,str(HERE))
        import common as C
        arm_of={'fulfill_09_benchmark_points.py':('09','10'),'fulfill_11_separate_points.py':('11','12'),'fulfill_13_happy_picture.py':('13','14'),
                'fulfill_15_compute_time.py':('15','16'),'fulfill_poem.py':('05','06'),'show_poems.py':('05','06'),
                'fulfill_any_text.py':('07','08'),'fulfill_17_small_wish.py':('17','18')}
        for x in bad:
            reason=(x['stderr'] or x['stdout'] or 'fulfillment program failed')[-300:]
            arms=arm_of.get(x['script'])
            for inp,lab in zip(a.input,[a.label[i] if a.label and i<len(a.label) else Path(a.input[i]).name for i in range(len(a.input))]):
                if lab!=x['label']: continue
                try: cells=C.load_answers(inp)
                except SystemExit: cells=[]
                for c in cells:
                    if arms and c['arm'][:2] not in arms: continue
                    did=('promise-'+c['arm'][:2]+'-'+C.safe(c['tag']+'|'+c['arm']+'|'+str(c['case_key'])+'|'+c['answer_sha256'][:12]))[:80]
                    r=C.record_not_kept(a.ledger or os.environ.get('DEALS_LEDGER_REPO',''), did, f'{x["script"]}: {reason}')
                    print('NOT KEPT, reason recorded' if r.get('ok') else 'NOT KEPT, reason NOT recorded', did, r.get('error') or '')
        for x in bad: print('NOT KEPT YET:',x['label'],x['script'],x['stderr'])
    ub=os.environ.get('DEALS_UNSIGNED_BUNDLE')
    if ub:
        import hashlib, datetime
        b=Path(ub); raw=b/'UNSIGNED_RECORDS.jsonl'; ops=[]
        if raw.exists():
            for line in raw.read_text().splitlines():
                if line.strip(): ops.append(json.loads(line))
        recs=b/'unsigned_records.json'; recs.write_text(json.dumps({'schema':'deals-main-promises-unsigned-bundle-v1','utc':datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),'fake_test_only':os.environ.get('PROMISES_REAL_RUN')!='1','state_note':'done, waiting for signature','operations':ops},indent=1,ensure_ascii=False)+'\n')
        files=[]
        for pth in sorted(b.rglob('*')):
            if pth.is_file() and pth.name not in ('BUNDLE_MANIFEST.json','RUN_ALL_LOG.json'):
                files.append({'path':str(pth.relative_to(b)),'sha256':hashlib.sha256(pth.read_bytes()).hexdigest(),'bytes':pth.stat().st_size})
        bm={'schema':'deals-main-promises-bundle-manifest-v1','utc':datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),'fake_test_only':os.environ.get('PROMISES_REAL_RUN')!='1','files':files,'unsigned_records_sha256':hashlib.sha256(recs.read_bytes()).hexdigest(),'operations':len(ops)}
        (b/'BUNDLE_MANIFEST.json').write_text(json.dumps(bm,indent=1)+'\n')
        print('UNSIGNED BUNDLE',b,'operations',len(ops))
    print('ALL KEPT' if not bad else 'SOME PROMISES ARE STILL OPEN: run the same command again'); raise SystemExit(1 if bad else 0)
if __name__=='__main__': main()
