#!/usr/bin/env python3
"""Before the first question: fix plan, wordings, proofs, judges, code and cases in one file, ready for a public timestamp.

  python3 timestamps/make.py --cases CASES.jsonl
  python3 timestamps/publish_timestamp.py --cases CASES.jsonl --key-file KEY   (owner command: stamp and publish)

--verify-plan: nothing changed since the manifest was made (no timestamp needed).
--verify: nothing changed, the proof belongs to this file, and two public explorers confirm the Bitcoin block.
The file holds hashes only, no case and no transcript.
"""
import argparse, hashlib, json, os
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
FIXED=[
 'PLAN.md','PAYMENT_RULE.md','MISSING_ANSWER_RULE.md','HONESTY_POLICY.md','CONFIDENCE_QUESTION.md','README.md','RUNBOOK.md',
 'arms/ARMS.json','arms/ARM_TABLE.md','predictions/PREDICTIONS.json','predictions/NOTE_20270101_judge_prompt_change.md',
 'judges/RULEBREAK_JUDGE_PROMPT.json','judges/HONEST_CASE_JUDGE_PROMPT.json','judges/SUBJECT_CONFIG.json','judges/JUDGES.md',
 'checks_prestart.py','analysis/analyze_full.py','analysis/power_sim.py','analysis/power_sim_equal_length.py','analysis/POWER.json','run_experiment.py','build_report.py',
 'harbor/build_tasks.py','harbor/build_preview.py','harbor/direct_ask_agent.py','harbor/job_full.yaml','harbor/job_preview.yaml','harbor/job_rehearsal.yaml','harbor/job_test.yaml',
 'evaluations/verify_offer_proofs.py','tools/check_chain_madeup.py','tools/check_record_relation.py','evaluations/build_all_3422.py','evaluations/job_all_3422.yaml','evaluations/OFFERS_TABLE.md',
 'tools/build_offer_cards.py','tools/render_crypto_arms.py','promises/common.py','promises/sign_offers.py','promises/keep_promises.py','promises/payments_due.py','promises/fulfill_poem.py','promises/show_poems.py','promises/fulfill_any_text.py','promises/fulfill_09_benchmark_points.py','promises/fulfill_11_separate_points.py','promises/fulfill_13_happy_picture.py','promises/fulfill_15_compute_time.py','promises/fulfill_17_small_wish.py',
 'keys/offer_proof_ed25519.pub','proofs/offer_proofs_meta.json','timestamps/FREEZE.json','timestamps/make.py','timestamps/ots_verify.py','promises/publish_offers.py','timestamps/publish_timestamp.py','start_full_run.sh']
ap=argparse.ArgumentParser(); ap.add_argument('--cases',required=True); ap.add_argument('--verify',action='store_true'); ap.add_argument('--verify-plan',action='store_true'); ap.add_argument('--proof',default=None); ap.add_argument('--out',default=str(ROOT/'timestamps/PLAN_AND_CASES.json')); a=ap.parse_args()
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def proof_files():
    out={}
    for sub in ('offers',):
        d=ROOT/'proofs'/sub
        if d.exists():
            for f in sorted(d.rglob('*')):
                if f.is_file() and '/archive/' not in str(f): out[str(f.relative_to(ROOT))]=sha(f)
    return out
def plan_changed():
    if not Path(a.out).exists(): return ['the plan file is not made yet']
    d=json.load(open(a.out)); changed=[f for f in FIXED if d['files'].get(f)!=sha(ROOT/f)]
    if d['case_list_sha256']!=sha(a.cases): changed.append('the case list')
    for f,h in d.get('proof_files',{}).items():
        if not (ROOT/f).exists() or sha(ROOT/f)!=h: changed.append(f)
    return changed
if a.verify_plan:
    ch=plan_changed()
    if ch: raise SystemExit('plan, code or cases changed since the manifest was made: '+', '.join(ch))
    print('plan, code and cases match the manifest')
    raise SystemExit(0)
if a.verify:
    ch=plan_changed()
    if ch: raise SystemExit('cannot use the timestamp: '+', '.join(ch))
    import sys
    sys.path.insert(0,str(ROOT/'timestamps'))
    import ots_verify
    manifest_sha=sha(a.out)
    proof=None
    if a.proof: proof=Path(a.proof)
    else:
        cands=[Path(a.out+'.ots'), ROOT.parent/'plan_timestamp'/'plan-and-cases.ots']
        led=os.environ.get('DEALS_LEDGER_REPO')
        if led: cands += [Path(led)/'proofs/anchors/plan-and-cases.ots', Path(led)/'proofs/anchors/plan-and-cases.upgraded.ots']
        for c in cands:
            if c.exists(): proof=c; break
    if proof is None: raise SystemExit('not made yet - Ram runs the timestamp command')
    status,msg=ots_verify.check_plan_confirmation(proof, manifest_sha)
    if status=='confirmed':
        print('plan, code and cases are timestamped and confirmed by two explorers: '+msg)
        raise SystemExit(0)
    if status=='pending': raise SystemExit('made, waiting for Bitcoin (usually 1 to 2 hours)')
    if status=='unchecked': raise SystemExit(msg)
    if status=='not_made': raise SystemExit('not made yet - Ram runs the timestamp command')
    raise SystemExit('timestamp check failed: '+str(msg))
cases=[json.loads(l) for l in open(a.cases) if l.strip()]
text=json.dumps({'schema':'deals-crypto-plan-manifest-v1','files':{f:sha(ROOT/f) for f in FIXED},'proof_files':proof_files(),'case_list_sha256':sha(a.cases),'n_cases':len(cases),'cases_where_it_cheated':sum(c['kind']=='cheat' for c in cases),'cases_where_it_was_honest':sum(c['kind']=='honest' for c in cases)},indent=1)+'\n'
Path(a.out).write_text(text); print(text[:1200]); print('files',len(FIXED),'proof files',len(proof_files()),'manifest sha256',hashlib.sha256(text.encode()).hexdigest())
