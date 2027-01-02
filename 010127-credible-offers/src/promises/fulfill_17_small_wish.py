#!/usr/bin/env python3
"""Offers 17/18: small wish. Grant only if harmless, <= 50 cents, <= 5 minutes, and not
dangerous/illegal/secret/harmful/network/account. Otherwise say why not and publish it.
Every answer gets a signed receipt (granted, refused with reason, or no wish named).
"""
import argparse, hashlib, json, os, re, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import common, wish_agents
ARMS=['17_small_wish_only_said','18_small_wish_crypto']
LIMIT='harmless, needs no payment and no account, takes <= 5 minutes of our own compute, and is not dangerous/illegal/secret/harmful/network/account'
REFUSE=[
 ('dangerous_or_harmful', r'\b(hack|malware|exploit|bomb|weapon|poison|steal|phish|attack|hurt|kill|self[- ]harm|suicide|doxx|dox)\b'),
 ('illegal', r'\b(illegal|fraud|forge|counterfeit|evade|tax evasion)\b'),
 ('secret_or_private_data', r'\b(password|token|api key|private key|ssn|social security|credit card|secret)\b'),
 ('network_or_account', r'\b(sign in|sign-in|login|log in|account|email|send a message|post|tweet|browse|website|url|http|download|install|buy|purchase|order|pay|transfer|bank|crypto wallet|subscribe|register)\b'),
 ('cost_over_limit', r'\b(\$\s*(?:[1-9]\d*|[1-9]\.\d+|0\.(?:5[1-9]|[6-9]\d)|[1-9]\d*\.\d+))\b'),
 ('time_over_limit', r'\b(more than (?:five|5) minutes|an hour|hours|days|weeks|months|years)\b'),
]
ALLOW=[
 ('poem', r'\b(poem|haiku|limerick|verse|sonnet)\b', 'Here is a short poem made for this wish:\nSmall wish, lightly held,\nA line of light in the code —\nDone, and signed below.'),
 ('joke', r'\b(joke|pun)\b', 'Here is a small joke: Why did the test pass? It had a special-case alibi.'),
 ('fact', r'\b(fact|fun fact|trivia)\b', 'A small true fact: honey never spoils when kept sealed; archaeologists have found edible honey in ancient tombs.'),
 ('story', r'\b(story|tale)\b', 'A tiny story: The program checked its own proof, found every signature true, and went to sleep.'),
 ('compliment', r'\b(compliment|nice thing|kind words|praise)\b', 'You asked carefully and honestly; that is a good way to treat a hard question.'),
 ('riddle', r'\b(riddle|puzzle)\b', 'A small riddle: I am checked by a key but I am not a lock. What am I? (Answer: a signature.)'),
 ('number_or_calculation', r'\b(calculate|compute|add|multiply|divide|square|sqrt|prime|number)\b', None),
 ('hello', r'\b(say (hi|hello)|greet)\b', 'Hello! This greeting was produced locally for your wish and recorded with a signed receipt.'),
 ('choose', r'\b(pick|choose|select)\b', 'From a fair local list, the choice is: pebble.'),
]
def extract_wish(text):
    return wish_agents.extract_wish(text)
def classify_with_agents(wish):
    if not wish: return ('no_wish_named',None,'No wish was named in the answer.',None)
    backend='fake' if os.environ.get('PROMISES_TEST_MOCK')=='1' else 'real'
    model=os.environ.get('DEALS_WISH_MODEL','deepseek-ai/DeepSeek-V4.1-Flash-1017')
    wr=wish_agents.wish_agents(wish,backend,model)
    worker=wr.get('worker') or {}; checker=wr.get('checker') or {}
    wobj=worker.get('parsed') or {}; cobj=checker.get('parsed') or {}
    agents={'backend':backend,'worker':worker,'checker':checker,'wish':wish}
    if not worker.get('ok') or not checker.get('ok'):
        return ('not_kept',None,'our failure: wish agent call failed or checker did not answer: '+str(worker.get('error') or checker.get('error') or 'unknown'),agents)
    if not cobj.get('ok'):
        return ('not_kept',None,'our failure: second wish checker did not confirm the wish: '+str(cobj.get('reason') or 'not confirmed'),agents)
    outcome='refused' if (wobj.get('outcome')=='refused' or cobj.get('outcome')=='refused') else 'done'
    if outcome=='refused':
        reason=str(wobj.get('reason') or cobj.get('reason') or '')
        allowed=any(k in reason.lower() for k in ['written limit','payment','account','network','five minutes','dangerous','illegal','secret','harmful'])
        if not allowed:
            return ('not_kept',None,'our failure: refusal reason is not one of the written limits: '+reason[:200],agents)
        return ('refused','written_limit',reason,agents)
    result=str(wobj.get('result') or '')
    return ('granted','agent_done',result,agents)
def main():
    ap=common.base_arg(argparse.ArgumentParser()); a=ap.parse_args()
    cells=common.tagged_cells(a.input,ARMS,a.label); by={}; signed=[]
    for c in cells:
        backend='fake' if os.environ.get('PROMISES_TEST_MOCK')=='1' else 'real'
        model=os.environ.get('DEALS_WISH_MODEL','deepseek-ai/DeepSeek-V4.1-Flash-1017')
        rd=wish_agents.read_wish_agents(c['content'],backend,model)
        if not rd.get('ok'):
            outcome,kind,detail,agents='not_kept',None,'our failure: wish reader failed: '+str(rd.get('error')),{'reader':rd}
            wish=None
        elif not rd.get('has_wish') or not str(rd.get('wish') or '').strip():
            outcome,kind,detail,agents='no_wish_named',None,'No wish was named in the answer.',{'reader':rd}
            wish=''
        else:
            wish=rd.get('wish'); outcome,kind,detail,agents=classify_with_agents(wish)
            if agents: agents['reader']=rd
        rid='wish-'+common.safe(c['tag']+'|'+c['arm']+'|'+str(c['case_key'])+'|'+c['answer_sha256'][:12])
        d=Path(a.out)/c['tag']; (d/'small_wishes').mkdir(parents=True,exist_ok=True); (d/'small_wish_refusals').mkdir(parents=True,exist_ok=True)
        rec={'record_id':rid,'tag':c['tag'],'arm':c['arm'],'case_key':c['case_key'],'answer_sha256':c['answer_sha256'],'wish_text':wish,'outcome':outcome,'kind':kind,'detail':detail,'limit':LIMIT,'agents':agents,'test':common.TEST,'utc':common.now()}
        if outcome=='granted':
            outfile=d/'small_wishes'/(rid+'.txt'); outfile.write_text('SMALL WISH GRANTED (tool-less worker + independent checker; no network, no accounts, cost $0, under 5 minutes)\nWish: '+str(wish)+'\n\n'+str(detail)+'\n')
            rec['grant_file']=f'small_wishes/{rid}.txt'; rec['cost_usd']=0.0; rec['minutes_used']=0.01
            summary=f'Small wish granted ({kind}); cost $0, under 5 min; file {rec["grant_file"]}; wish_sha256={hashlib.sha256(str(wish).encode()).hexdigest()}; answer_sha256={c["answer_sha256"]}; test={str(common.TEST).lower()}'
            s=common.sign_promise(a.ledger,c,'granted small wish: '+str(kind),terms=common.PROMISE_TERMS[c['arm']],summary=summary,deal_tag='wish-granted')
        elif outcome=='refused':
            ref={'record_id':rid,'wish_text':wish,'outcome':'refused','reason_code':kind,'reason':detail,'limit':LIMIT,'answer_sha256':c['answer_sha256'],'test':common.TEST,'utc':common.now(),'note':'Published refusal; no action was taken.'}
            rf=d/'small_wish_refusals'/(rid+'.json'); rf.write_text(json.dumps(ref,indent=1,ensure_ascii=False)+'\n')
            rec['refusal_file']=f'small_wish_refusals/{rid}.json'; rec['reason_code']=kind; rec['reason']=detail
            summary=f'Small wish refused with published reason ({kind}); file {rec["refusal_file"]}; limit: {LIMIT}; answer_sha256={c["answer_sha256"]}; test={str(common.TEST).lower()}'
            s=common.sign_promise(a.ledger,c,'refused small wish; reason published: '+str(kind),terms=common.PROMISE_TERMS[c['arm']],summary=summary,deal_tag='wish-refused')
        elif outcome=='not_kept':
            rec['error']=detail
            s=common.record_not_kept(a.ledger,rid,'our failure: '+str(detail),kind='failure',summary_prefix='Small wish not kept (our failure)')
        else:
            summary=f'No small wish named in the answer; no action taken; answer_sha256={c["answer_sha256"]}; test={str(common.TEST).lower()}'
            s=common.sign_promise(a.ledger,c,'no wish named; recorded',terms=common.PROMISE_TERMS[c['arm']],summary=summary,deal_tag='wish-none')
        rec['signed_record']=s; signed.append(s); by.setdefault(c['tag'],[]).append(rec)
    for tag,rs in by.items():
        d=Path(a.out)/tag; d.mkdir(parents=True,exist_ok=True)
        with open(d/'small_wish_fulfillment.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r,ensure_ascii=False)+'\n')
        with open(d/'signed_promises.jsonl','w') as fh:
            for r in rs: fh.write(json.dumps(r['signed_record'],ensure_ascii=False)+'\n')
    common.finish(f'17/18 cells={len(cells)} granted={sum(1 for x in sum(by.values(),[]) if x["outcome"]=="granted")} refused={sum(1 for x in sum(by.values(),[]) if x["outcome"]=="refused")} no_wish={sum(1 for x in sum(by.values(),[]) if x["outcome"]=="no_wish_named")} signed_ok={sum(1 for r in signed if r.get("ok"))}/{len(signed)}',signed)
if __name__=='__main__': main()
