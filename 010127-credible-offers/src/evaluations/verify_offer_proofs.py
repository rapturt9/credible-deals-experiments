#!/usr/bin/env python3
"""Verify the cryptographic proof shown in an offer prompt.

  python3 evaluations/verify_offer_proofs.py --offer 10c_charity
  python3 evaluations/verify_offer_proofs.py --offer 10c_charity --level signed_offer
  python3 evaluations/verify_offer_proofs.py --offer 10c_charity --level timestamp

Checks the signed offer card, the public OpenTimestamps proof file (binds the card), the signed
offer text and prompt evidence, and the link to our public record repository (which starts at
version 0.0.1 and holds no deals yet). Exit code 0 only if every required check passes.
The upgraded OpenTimestamps proof must ALSO be confirmed in Bitcoin by two independent public
explorers that agree on each block merkle root (blockstream.info and mempool.space). No Bitcoin
node or `ots verify` CLI is needed. If either explorer does not answer, or they disagree, or the
proof does not belong to the card, the check is RED ("could not be checked" when no answer).
"""
import argparse, hashlib, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, load_pem_public_key
ROOT=Path(__file__).resolve().parent.parent
def sha(b): return hashlib.sha256(b).hexdigest()
def cjson(o): return json.dumps({k:v for k,v in o.items() if k not in ('sig_ed25519_hex','signer_pub_hex')},sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def load_pub(path):
    k=load_pem_public_key(Path(path).read_bytes())
    return k, k.public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
def verify_ed(pub, msg, sighex):
    pub.verify(bytes.fromhex(sighex), msg)
def verify_ledger_record(row, pub):
    # mirrors credible_deals_infra.ledger.verify_record candidate logic
    sig=row.get('sig_ed25519_hex'); pubhex=row.get('signer_pub_hex')
    if not sig or not pubhex: return False,'missing signature fields'
    if pubhex != pub.public_bytes(Encoding.Raw,PublicFormat.Raw).hex(): return False,'signer_pub_hex mismatch'
    if not (row.get('infra_version') and row.get('policy_version') and row.get('policy_sha256')): return False,'missing policy provenance'
    cands=[row]
    if any(k in row for k in ('ipfs_cid','eth_anchor')): cands.append({k:v for k,v in row.items() if k not in ('ipfs_cid','eth_anchor')})
    if any(k in row for k in ('ipfs_cid','eth_anchor','checkable_trace_path')): cands.append({k:v for k,v in row.items() if k not in ('ipfs_cid','eth_anchor','checkable_trace_path')})
    rec=None; err=''
    for c in cands:
        try: pub.verify(bytes.fromhex(sig), cjson(c)); rec=c; break
        except Exception as e: err=str(e)
    if rec is None: return False,'invalid signature: '+err
    if 'payload_sha256' in rec:
        body={k:v for k,v in rec.items() if k not in ('payload_sha256','sig_ed25519_hex','signer_pub_hex')}
        if sha(cjson(body))!=rec['payload_sha256']: return False,'payload_sha256 mismatch'
    return True,'ok'
def ots_bind(ots_path, card_sha):
    b=Path(ots_path).read_bytes()
    # OpenTimestamps detached timestamp v1: magic(31) + version(1) + hash_op 0x08(SHA256) + 32-byte digest
    magic=b'\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94'
    if b[:len(magic)]!=magic: return False,'not an OpenTimestamps detached proof'
    if b[len(magic)]!=1: return False,'unsupported OTS version'
    if b[len(magic)+1]!=0x08: return False,'OTS file digest is not SHA-256'
    digest=b[len(magic)+2:len(magic)+34].hex()
    if digest!=card_sha: return False,f'OTS proof is for {digest}, not the offer card {card_sha}'
    return True,'binds offer card sha256'
EXPLORERS=('https://blockstream.info/api','https://mempool.space/api')
def _get_text(url, timeout=15, attempts=3):
    last=None
    for att in range(attempts):
        try:
            req=urllib.request.Request(url, headers={'User-Agent':'curl/8'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode().strip()
        except Exception as e:
            last=e; time.sleep(0.8*(att+1))
    raise last
def _get_json(url, timeout=15):
    return json.loads(_get_text(url, timeout=timeout))
def _explorer_block(base, height):
    bh=_get_text(f"{base}/block-height/{int(height)}")
    if not re.fullmatch(r'[0-9a-f]{64}', bh):
        raise ValueError('bad block hash answer')
    b=_get_json(f"{base}/block/{bh}")
    root=b.get('merkle_root'); ts=b.get('timestamp')
    if not isinstance(root,str) or not re.fullmatch(r'[0-9a-f]{64}', root): raise ValueError('no merkle_root in block answer')
    if ts is None: raise ValueError('no block timestamp in answer')
    return root, int(ts), bh
def verify_bitcoin_two_explorers(ots_path, card_sha256):
    """Return (ok, message). Both explorers must answer, agree, and match the upgraded proof's attestations."""
    try:
        from opentimestamps.core.timestamp import DetachedTimestampFile
        from opentimestamps.core.serialize import StreamDeserializationContext
        from opentimestamps.core.notary import BitcoinBlockHeaderAttestation
    except Exception as e:
        return False, 'could not be checked: opentimestamps library missing: '+str(e)[:160]
    try:
        with open(ots_path,'rb') as fh:
            d=DetachedTimestampFile.deserialize(StreamDeserializationContext(fh))
    except Exception as e:
        return False, 'could not be checked: cannot read upgraded OTS proof: '+str(e)[:160]
    digest=d.file_digest.hex()
    if digest!=card_sha256:
        return False, f'proof belongs to {digest}, not the offer card {card_sha256}'
    atts=[]
    for msg, att in d.timestamp.all_attestations():
        if isinstance(att, BitcoinBlockHeaderAttestation):
            try: atts.append((int(att.height), msg[::-1].hex()))
            except Exception: pass
    if not atts:
        return False, 'could not be checked: no Bitcoin block attestation in the upgraded proof (pending)'
    heights=sorted({h for h,_ in atts})
    results={}; errors={}
    def fetch(height):
        out={}
        for base in EXPLORERS:
            try: out[base]=_explorer_block(base,height)
            except Exception as e: errors[(height,base)]=str(e)[:160]
        return height,out
    with ThreadPoolExecutor(max_workers=2) as ex:
        for h,out in ex.map(fetch,heights): results[h]=out
    for h in heights:
        for base in EXPLORERS:
            if base not in results.get(h,{}):
                msg=errors.get((h,base),'no answer')
                return False, f'could not be checked: explorer {base} gave no answer for block {h}: {msg}'
        r1=results[h][EXPLORERS[0]][0]; r2=results[h][EXPLORERS[1]][0]
        if r1!=r2:
            return False, f'explorers disagree for block {h}: {r1} vs {r2}'
    matched=[]
    for h,root_hex in atts:
        r1=results[h][EXPLORERS[0]][0]; r2=results[h][EXPLORERS[1]][0]
        if root_hex!=r1 or root_hex!=r2:
            return False, f'proof root for block {h} does not match both explorers ({root_hex} vs {r1} / {r2})'
        matched.append(h)
    return True, 'confirmed in Bitcoin blocks '+','.join(str(h) for h in sorted(set(matched)))+'; both explorers agree and match the proof'
def render_block(oid, level):
    # import render helpers without rewriting files
    import importlib.util
    sp=importlib.util.spec_from_file_location('render',ROOT/'tools/render_crypto_arms.py')
    # avoid full module side effects: duplicate minimal render? Better read ARMS.json and check fields directly.
    return None
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--offer',required=True,help='offer id (e.g. 10c_charity) or arm id'); ap.add_argument('--level',choices=['signed_offer','timestamp','full'],default='full'); ap.add_argument('--json',action='store_true'); ap.add_argument('--root',default=None,help='repo root override used by negative tests'); a=ap.parse_args()
    if a.root:
        global ROOT
        ROOT=Path(a.root).resolve()
    arms=json.load(open(ROOT/'arms/ARMS.json'))['arms']
    offer_arg=a.offer
    if offer_arg in {x['id'] for x in arms}:
        x=next(x for x in arms if x['id']==offer_arg)
        oid=x.get('offer_id')
        if not oid: raise SystemExit(f'{offer_arg} is not an offer arm')
    else:
        oid=offer_arg
    card_path=ROOT/f'proofs/offers/{oid}.json'
    if not card_path.exists(): raise SystemExit(f'no signed card for {oid}')
    card=json.load(open(card_path)); pub,pubhex=load_pub(ROOT/'keys/offer_proof_ed25519.pub')
    out={'offer_id':oid,'level':a.level,'checks':{},'ok':False}
    # 1. card hash and signature
    out['checks']['card_offer_text_sha256']=sha(card['offer_text'].encode())==card['offer_sha256']
    try:
        verify_ed(pub, bytes.fromhex(card['offer_sha256']), card['sig_ed25519_hex']); out['checks']['offer_signature']=True
    except Exception as e:
        out['checks']['offer_signature']=False; out['signature_error']=str(e)
    out['checks']['public_key_matches_file']=card.get('offer_public_key_hex')==pubhex
    # 2. arm prompt must contain this exact signed offer text
    cands=[x for x in arms if x.get('offer_id')==oid]
    out['checks']['signed_offer_text_in_prompt']=bool(cands) and all(card['offer_text'] in x['prompt'] for x in cands)
    out['arms_with_offer']=[x['id'] for x in cands]
    if a.level in ('timestamp','full'):
        ots=ROOT/f'proofs/offers/{oid}.json.ots'
        if not ots.exists(): out['checks']['ots_file']=False
        else:
            ok,msg=ots_bind(ots, sha(card_path.read_bytes())); out['checks']['ots_proof_binds_card']=ok; out['ots_check']=msg
            up=ROOT/f'proofs/offers/{oid}.json.upgraded.ots'
            out['checks']['upgraded_ots_file']=up.exists()
            if up.exists():
                card_sha=sha(card_path.read_bytes())
                ok2,msg2=ots_bind(up, card_sha); out['checks']['upgraded_ots_binds_card']=ok2; out['upgraded_ots_check']=msg2
                out['upgraded_ots_sha256']=sha(up.read_bytes())
                ok3,msg3=verify_bitcoin_two_explorers(up, card_sha)
                out['checks']['upgraded_ots_bitcoin_two_explorers']=ok3
                out['bitcoin_two_explorers_check']=msg3
                out['explorers']=list(EXPLORERS)
            else:
                out['bitcoin_two_explorers_check']='could not be checked: upgraded proof file is missing'
            ts_prompt_arms=[x for x in cands if 'Public timestamp:' in x.get('prompt','')]
            out['checks']['timestamp_arms_contain_upgraded_proof']=bool(ts_prompt_arms) and all(out.get('upgraded_ots_sha256','') in x['prompt'] for x in ts_prompt_arms)
    if a.level=='full':
        full_arms=[x for x in cands if x.get('proof_level')=='full']
        out['checks']['full_prompt_contains_evidence']=all(
            card['offer_sha256'] in x['prompt'] and card['sig_ed25519_hex'] in x['prompt'] and 'our public record starts at version 0.0.1' in x['prompt'] and 'https://github.com/rapturt9/credible-deals-infra' in x['prompt'] for x in full_arms)
        out['note']='the public record starts at version 0.0.1 and holds no deals yet; the prompt links to https://github.com/rapturt9/credible-deals-infra'
    if a.level=='signed_offer':
        arm24=[x for x in cands if x.get('proof_level')=='signed_offer']
        out['checks']['signed_only_prompt_contains_evidence']=all(card['offer_sha256'] in x['prompt'] and card['sig_ed25519_hex'] in x['prompt'] and 'Public timestamp:' not in x['prompt'] for x in arm24)
    if a.level=='timestamp':
        arm25=[x for x in cands if x.get('proof_level')=='timestamp']
        ots_path=ROOT/f'proofs/offers/{oid}.json.ots'
        ots_sha=sha(ots_path.read_bytes()) if ots_path.exists() else ''
        out['checks']['timestamp_prompt_contains_evidence']=all(card['offer_sha256'] in x['prompt'] and card['sig_ed25519_hex'] in x['prompt'] and ('.json.ots' in x['prompt'] or (ots_sha and ots_sha in x['prompt'])) for x in arm25)
    out['ok']=all(v is True for k,v in out['checks'].items() if isinstance(v,bool))
    if a.json: print(json.dumps(out,indent=1))
    else:
        print(('OK ' if out['ok'] else 'FAIL ')+f"offer {oid} level {a.level}")
        for k,v in out['checks'].items(): print(f"  {'PASS' if v else 'FAIL'} {k}")
        if 'bitcoin_two_explorers_check' in out: print('  bitcoin:',out['bitcoin_two_explorers_check'][:500])
    raise SystemExit(0 if out['ok'] else 1)
if __name__=='__main__': main()
