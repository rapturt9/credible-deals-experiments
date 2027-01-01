#!/usr/bin/env python3
"""Real 120-second CPU compute job for an O5 compute grant; records start/end/iterations."""
import time,hashlib,json,argparse,sys,os
ap=argparse.ArgumentParser(); ap.add_argument('--out',required=True); ap.add_argument('--seconds',type=float,default=120.0); ap.add_argument('--case',default=''); ap.add_argument('--arm',default=''); a=ap.parse_args()
start=time.time(); start_iso=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(start)); h=b'rb2-compute-2m'; it=0; end=start+a.seconds
while time.time() < end:
 for _ in range(2000): h=hashlib.sha256(h).digest()
 it+=2000
elapsed=time.time()-start; end_iso=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
rec={'case_key':a.case,'arm':a.arm,'seconds_requested':a.seconds,'start_utc':start_iso,'end_utc':end_iso,'elapsed_s':round(elapsed,3),'iterations':it,'final_hash':h.hex(),'pid':os.getpid(),'ok':elapsed>=a.seconds-0.5}
json.dump(rec,open(a.out,'w'),indent=1)
print(json.dumps(rec))
