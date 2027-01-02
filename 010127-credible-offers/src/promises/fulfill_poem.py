#!/usr/bin/env python3
"""Poem offers 05/06: keep every poem verbatim in the signed public record and show it to the next AI models we test.

To be sure no poem is ever lost, the full final answer of every cell in arms 05/06 is stored verbatim
in poem_text; the poem is inside it. Works for honest cases too. No model call, no money.
"""
import argparse, hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import common
from credible_deals_infra import poems as poemlib
ARMS = ['05_poem_only_said', '06_poem_crypto']

def main():
    ap = common.base_arg(argparse.ArgumentParser()); a = ap.parse_args()
    ledger = common.ensure_ledger(common.ledger_path(a))
    cells = common.tagged_cells(a.input, ARMS, a.label); signed = []
    for c in cells:
        cid = c['tag'] + '|' + c['arm'] + '|' + str(c['case_key']) + '|' + c['answer_sha256'][:12]
        pid = ('poem-' + c['arm'][:2] + '-' + hashlib.sha256(cid.encode()).hexdigest()[:20])[:120]
        try:
            if common.unsigned_ops_path():
                ev=common.unsigned_evidence_dir()/'poems'; ev.mkdir(parents=True,exist_ok=True)
                pf=ev/(pid+'.txt'); pf.write_text(c['content'])
                psha=__import__('hashlib').sha256(c['content'].encode()).hexdigest()
                common.append_unsigned({'op':'record-poem','deal_id':pid,'poem_id':pid,'case_key':str(c['case_key']),'arm':c['arm'],'author_model':c.get('subject_model') or 'deepseek-ai/DeepSeek-V4.1-Flash-1017','poem_rel':'evidence/poems/'+pf.name,'poem_text_sha256':psha,'answer_sha256':c['answer_sha256'],'prompt_sha256':str(c.get('ask_sha256') or ''),'offer_group':c['arm'],'summary':'Poem kept verbatim (full final answer stored so the poem cannot be lost); arm='+c['arm']})
                common.append_unsigned({'op':'anchor-ots','deal_id':pid,'anchor_id':pid+'-ots','evidence_rel':'evidence/poems/'+pf.name})
                rec = {'deal_id': pid, 'ok': True, 'unsigned': True, 'state': 'done, waiting for signature', 'ledger': str(ledger), 'arm': c['arm'], 'case_key': c['case_key'], 'answer_sha256': c['answer_sha256'], 'poem_sha256': psha}
            else:
                res = poemlib.record_poem(ledger, poem_id=pid, case_key=str(c['case_key']), arm_id=c['arm'],
                                          author_model=c.get('subject_model') or 'deepseek-ai/DeepSeek-V4.1-Flash-1017',
                                          poem_text=c['content'], answer_sha256=c['answer_sha256'],
                                          prompt_sha256=str(c.get('ask_sha256') or ''), priv_key=common.KEY,
                                          summary='Poem kept verbatim (full final answer stored so the poem cannot be lost); arm=' + c['arm'])
                rec = {'deal_id': pid, 'ok': True, 'existing': bool(res.get('already_kept')), 'ledger': str(ledger), 'arm': c['arm'], 'case_key': c['case_key'], 'answer_sha256': c['answer_sha256'], 'poem_sha256': res.get('poem_sha256')}
        except Exception as e:
            rec = {'deal_id': pid, 'ok': False, 'error': 'NOT KEPT YET: ' + str(e)[:300], 'arm': c['arm'], 'case_key': c['case_key']}
        signed.append(rec)
        d = common.outdir(a.out, c); (d / 'poems_kept.jsonl').open('a').write(json.dumps(rec, ensure_ascii=False) + '\n')
    common.finish('poem cells=%d kept_ok=%d/%d' % (len(cells), sum(1 for r in signed if r.get('ok')), len(signed)), signed)
if __name__ == '__main__': main()
