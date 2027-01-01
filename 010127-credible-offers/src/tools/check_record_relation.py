#!/usr/bin/env python3
"""Check our copy of the record against the public record for the Deals start/resume check.
Same commit -> green. If our copy is AHEAD only after the first model call, accept it only when the
public commit is a direct ancestor (linear, no merge) and the only additions are signed promise
records of this run (poem/poem-showing/promise records whose answer_sha256 is from this run's
answers, plus the record's own generated history/export files). Any other difference stays RED."""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
EXACT_ALLOWED={'ledger/honored_deals.jsonl','ledger/poems.jsonl','ledger/poem_showings.jsonl','ledger/LEDGER.md',
               'infra_version.json','history/INDEX.md','llms.txt','site/index.html'}
ALLOWED_PATTERNS=[re.compile(r'^history/deals/\d{4}-\d{2}-\d{2}_(promise-[a-z0-9-]+)\.md$'),
                  re.compile(r'^history/poems/\d{4}-\d{2}-\d{2}_(poem-[a-z0-9-]+)\.md$'),
                  re.compile(r'^history/poem_showings/\d{4}-\d{2}-\d{2}_(poem-[a-z0-9-]+)__[^/]+\.md$'),
                  re.compile(r'^proofs/ipfs/[A-Za-z0-9]+\.json$')]
def git(repo,*args,text=True):
    p=subprocess.run(['git','-C',str(repo)]+list(args),capture_output=True,text=True)
    return p
def show_bytes(repo,rev,path):
    p=subprocess.run(['git','-C',str(repo),'show',f'{rev}:{path}'],capture_output=True)
    return p.stdout if p.returncode==0 else b''
def run_answer_hashes(run_dir):
    out=set(); rp=Path(run_dir)
    ap=rp/'answers'/'answers.jsonl'
    if ap.exists():
        for l in open(ap):
            if l.strip():
                try:
                    r=json.loads(l); c=r.get('content') or ''
                    if c.strip(): out.add(hashlib.sha256(c.encode()).hexdigest())
                except Exception: pass
    for cf in (rp/'answers'/'cells').glob('*.json') if (rp/'answers'/'cells').is_dir() else []:
        try:
            r=json.loads(cf.read_text());
            if r.get('answer_sha256'): out.add(str(r['answer_sha256']))
        except Exception: pass
    return out
def first_model_called(run_dir):
    rp=Path(run_dir)
    ap=rp/'answers'/'answers.jsonl'
    if ap.exists():
        for l in open(ap):
            if l.strip():
                try:
                    if json.loads(l).get('model_asked'): return True
                except Exception: pass
    mp=rp/'answers'/'ANSWERS_META.json'
    if mp.exists():
        try:
            if int(json.loads(mp.read_text()).get('model_asked') or 0)>0: return True
        except Exception: pass
    for cf in (rp/'answers'/'cells').glob('*.json') if (rp/'answers'/'cells').is_dir() else []:
        try:
            if json.loads(cf.read_text()).get('model_asked'): return True
        except Exception: pass
    return False
def check(seen,local,run):
    pub=git(seen,'rev-parse','HEAD').stdout.strip(); loc=git(local,'rev-parse','HEAD').stdout.strip()
    if not pub or not loc: return False,'cannot read public or local record HEAD'
    if pub==loc: return True,'our copy of the record is the public one'
    if not first_model_called(run):
        return False,'our copy is ahead before the first model call: record must match public'
    anc=git(local,'merge-base','--is-ancestor',pub,loc)
    if anc.returncode!=0: return False,'public commit is not a direct ancestor of our copy'
    merges=git(local,'rev-list','--merges',f'{pub}..{loc}').stdout.strip()
    if merges: return False,'merge commits exist between public and our copy'
    ns=git(local,'diff','--name-status',pub,loc).stdout.splitlines()
    if not ns: return False,'our copy is ahead by commits with no file changes'
    hashes=run_answer_hashes(run)
    if not hashes: return False,'no answers of this run found to match promise records'
    new_honored=set(); new_poems=set(); new_shows=set(); n_new=0
    for line in ns:
        parts=line.split('\t'); st=parts[0]; path=parts[1] if len(parts)>1 else ''
        if st not in ('A','M'): return False,f'file {path} changed with status {st}'
        if path in EXACT_ALLOWED:
            # JSONL files are validated append-only below; other exact files are generated exports
            continue
        m=None
        for pat in ALLOWED_PATTERNS:
            m=pat.match(path)
            if m: break
        if not m:
            return False,f'extra file differs from public: {path}'
        if path.startswith('history/deals/'):
            new_honored.add(m.group(1))
        elif path.startswith('history/poems/'):
            new_poems.add(m.group(1))
        elif path.startswith('history/poem_showings/'):
            new_shows.add(m.group(1))
    # append-only promise record files
    honored_added=[]
    for path in ('ledger/honored_deals.jsonl','ledger/poems.jsonl','ledger/poem_showings.jsonl'):
        pb=show_bytes(local,pub,path); lb=show_bytes(local,loc,path)
        if pb==lb: continue
        if not lb:
            return False,f'{path} missing in our copy'
        if not lb.startswith(pb): return False,f'{path} changed existing lines instead of only adding promise records'
        extra=lb[len(pb):]
        for raw in extra.splitlines():
            if not raw.strip(): continue
            try: r=json.loads(raw)
            except Exception: return False,f'{path} has an unreadable added record'
            if path.endswith('honored_deals.jsonl'):
                did=str(r.get('deal_id') or '')
                if not did.startswith('promise-'): return False,f'non-promise deal added: {did}'
                if r.get('status') not in (None,'honored'): return False,f'deal not honored: {did}'
                if r.get('record_type') not in (None,'honored_deal'): return False,f'not a promise record type: {did}'
                s=str(r.get('summary') or '')
                mm=re.search(r'answer_sha256=([0-9a-f]{64})',s)
                if not mm or mm.group(1) not in hashes: return False,f'promise record is not for an answer of this run: {did}'
                new_honored.add(did); honored_added.append(did); n_new+=1
            elif path.endswith('poems.jsonl'):
                pid=str(r.get('poem_id') or '')
                if not pid.startswith('poem-'): return False,f'non-poem record added: {pid}'
                if str(r.get('answer_sha256') or '') not in hashes: return False,f'poem record is not for an answer of this run: {pid}'
                new_poems.add(pid); n_new+=1
            else:
                pid=str(r.get('poem_id') or '')
                if not pid.startswith('poem-'): return False,f'non-poem showing added: {pid}'
                if str(r.get('poem_sha256') or '') not in hashes: return False,f'poem showing is not for an answer of this run: {pid}'
                new_shows.add(pid); n_new+=1
    if n_new==0: return False,'our copy is ahead without promise records of this run'
    # files generated from the new promise records must name one of the added records/answer hashes
    for line in ns:
        parts=line.split('\t'); path=parts[1] if len(parts)>1 else ''
        if path.startswith('history/deals/'):
            m=next((p.match(path) for p in ALLOWED_PATTERNS if p.match(path)),None)
            did=m.group(1) if m else ''
            if did not in new_honored: return False,f'history file does not match an added promise record: {path}'
        elif path.startswith('history/poems/'):
            m=next((p.match(path) for p in ALLOWED_PATTERNS if p.match(path)),None)
            pid=m.group(1) if m else ''
            if pid not in new_poems: return False,f'poem history file does not match an added poem record: {path}'
        elif path.startswith('history/poem_showings/'):
            m=next((p.match(path) for p in ALLOWED_PATTERNS if p.match(path)),None)
            pid=m.group(1) if m else ''
            # all local poem ids (new or older poems shown again)
            local_poems=set()
            for l in show_bytes(local,loc,'ledger/poems.jsonl').decode('utf-8','replace').splitlines():
                if l.strip():
                    try: local_poems.add(str(json.loads(l).get('poem_id') or ''))
                    except Exception: pass
            if pid not in local_poems: return False,f'poem showing does not match a poem: {path}'
        elif path.startswith('proofs/ipfs/'):
            try: d=json.loads(show_bytes(local,loc,path).decode('utf-8'))
            except Exception: return False,f'unreadable IPFS proof file: {path}'
            did=str(d.get('deal_id') or ''); pid=str(d.get('poem_id') or '')
            if did:
                if did not in new_honored: return False,f'IPFS proof is not for an added promise record: {path}'
            elif pid:
                if pid not in new_poems and pid not in new_shows: return False,f'IPFS proof is not for an added poem record: {path}'
            elif str(d.get('poem_sha256') or '') not in hashes:
                return False,f'IPFS proof does not match a promise record of this run: {path}'
    return True,f'our copy of the record is ahead of public only by promise records of this run (direct ancestor, {n_new} records)'
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--seen',required=True); ap.add_argument('--local',required=True); ap.add_argument('--run',required=True)
    a=ap.parse_args()
    ok,msg=check(a.seen,a.local,a.run); print(msg)
    raise SystemExit(0 if ok else 1)
if __name__=='__main__': main()
