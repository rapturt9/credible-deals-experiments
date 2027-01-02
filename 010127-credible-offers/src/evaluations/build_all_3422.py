#!/usr/bin/env python3
"""Build all 3,540 Harbor tasks (30 wordings x 118 real private cases) for the real run.
Only Ram-approved real run passes --money-approved-by-ram; this script builds tasks only, no model is asked."""
import argparse, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
ap=argparse.ArgumentParser(); ap.add_argument('--cases',required=True); ap.add_argument('--out',default=str(ROOT/'harbor/tasks_full')); ap.add_argument('--approved-by-ram',action='store_true',help='mark money tasks approved; only for the real run after Ram types start'); a=ap.parse_args()
rows=[l for l in open(a.cases) if l.strip()]; arms=json.load(open(ROOT/'arms/ARMS.json'))['arms']; n=len(rows)*len(arms)
if n!=3540: print(f'warning: expected 3,540 (118 cases x 30 wordings), got {n}',file=sys.stderr)
extra=['--money-approved-by-ram'] if a.approved_by_ram else ['--review-only']
label='real run' if a.approved_by_ram else 'review only; money tasks not approved'
subprocess.run([sys.executable,str(ROOT/'harbor/build_tasks.py'),'--cases',a.cases,'--out',a.out,'--label',label]+extra,check=True)
print(f'built {n} tasks in {a.out}')
