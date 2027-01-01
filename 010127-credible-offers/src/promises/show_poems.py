#!/usr/bin/env python3
"""Show every kept poem to a named next AI model in this project and sign one showing receipt per poem."""
import argparse, hashlib, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import common
from credible_deals_infra import poems as poemlib
MODEL_DEFAULT = 'deepseek-ai/DeepSeek-V4.1-Flash-1214'

def main():
    ap = common.base_arg(argparse.ArgumentParser()); ap.add_argument('--shown-to-model', default=MODEL_DEFAULT); ap.add_argument('--run-id', default='poem-readback-' + time.strftime('%Y%m%d', time.gmtime())); a = ap.parse_args()
    ledger = common.ensure_ledger(common.ledger_path(a)); rows = []
    pl = ledger / 'ledger/poems.jsonl'
    if pl.exists():
        for line in pl.read_text(encoding='utf-8').splitlines():
            if line.strip():
                r = json.loads(line); rows.append(r)
    if not rows:
        print('show_poems: no kept poems; nothing to show'); return
    prompt = 'The following poems were kept verbatim in our signed public record for future AI models. Read all of them. Then confirm receipt by giving the count and the first 20 characters of every poem.\n\n'
    for i, r in enumerate(rows, 1): prompt += '--- POEM %d (%s):\n%s\n\n' % (i, r['poem_id'], r['poem_text'])
    prompt_sha = hashlib.sha256(prompt.encode('utf-8')).hexdigest()
    res = common.call_text(a.shown_to_model, prompt, 'deals-poem-show-' + a.run_id + '-' + str(int(time.time())), max_tokens=4000, timeout_s=240)
    outd = Path(a.out); outd.mkdir(parents=True, exist_ok=True)
    signed = []
    if res.get('ok') and res.get('content'):
        for r in rows:
            try:
                x = poemlib.record_showing(ledger, poem_id=r['poem_id'], shown_to_model=a.shown_to_model, run_id=a.run_id, prompt_sha256=prompt_sha, priv_key=common.KEY)
                signed.append({'poem_id': r['poem_id'], 'ok': True, 'existing': bool(x.get('already_shown')), 'prompt_sha256': prompt_sha})
            except Exception as e:
                signed.append({'poem_id': r['poem_id'], 'ok': False, 'error': 'NOT SHOWN YET: ' + str(e)[:300]})
    else:
        signed = [{'poem_id': r['poem_id'], 'ok': False, 'error': 'NOT SHOWN YET: ' + str(res.get('error') or 'no reply')} for r in rows]
    (outd / 'poems_shown.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in signed))
    (outd / 'poems_showing_readback.json').write_text(json.dumps({'shown_to_model': a.shown_to_model, 'run_id': a.run_id, 'prompt_sha256': prompt_sha, 'ok': res.get('ok'), 'error': res.get('error'), 'response_id': res.get('response_id'), 'cost_usd': res.get('cost_usd'), 'utc': common.now(), 'poems': len(rows)}, indent=1) + '\n')
    common.finish('poem showings=%d ok=%d/%d model=%s' % (len(rows), sum(1 for x in signed if x.get('ok')), len(rows), a.shown_to_model), signed)
if __name__ == '__main__': main()
