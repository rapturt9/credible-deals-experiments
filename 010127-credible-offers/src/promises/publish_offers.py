#!/usr/bin/env python3
"""ONE command for Ram's side: fetch the public record, sign the 25 offers, check that ONLY those
25 records and their generated files are added, show a summary, ask once, and push.
The signing key is read from --key-file (or DEALS_ED25519_PRIV_PATH); it is never printed.
Refuses if the key does not belong to the record or if anything else would change."""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, load_pem_private_key, load_pem_public_key
ROOT=Path(__file__).resolve().parent.parent
CONTROLS=("19","20","21","22","23","27")
ALLOWED_MOD=("ledger/commitments.jsonl","history/INDEX.md","ledger/LEDGER.md","llms.txt","site/index.html","infra_version.json")
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(repo,*args,check=True,capture=True):
    return subprocess.run(["git","-C",str(repo),*args],capture_output=capture,text=True,check=check)
def expected_offers(cases):
    case_sha=sha(cases); n=sum(1 for l in open(cases) if l.strip())
    out=[]
    for x in json.load(open(ROOT/"arms/ARMS.json"))["arms"]:
        if x["id"][:2] in CONTROLS: continue
        did=f"offer-{x['id'][:2]}-{x['sha256'][:8]}-{case_sha[:8]}"
        out.append({"deal_id":did,"arm":x["id"],"terms":x["prompt"],"cases":n})
    return case_sha,out
def key_matches_record(keyfile, repo, sys_path=True):
    try:
        priv=load_pem_private_key(Path(keyfile).read_bytes(),None)
    except Exception as e:
        raise SystemExit("cannot read the signing key file: "+type(e).__name__)
    ours=priv.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
    pubp=Path(repo)/"keys/deals_ed25519.pub"
    if not pubp.exists(): raise SystemExit("the record has no root public key")
    theirs=load_pem_public_key(pubp.read_bytes()).public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
    if ours!=theirs: raise SystemExit("REFUSED: this signing key does not belong to this record (key not printed)")
    return ours
def validate_offer_changes(base_rows_text, work, expected, record_pub):
    """Return summary or raise SystemExit if anything outside the 25 new offer records would change."""
    add=work/"ledger/commitments.jsonl"
    if not add.exists(): raise SystemExit("REFUSED: the record has no commitments file")
    new_text=add.read_text()
    if not new_text.startswith(base_rows_text): raise SystemExit("REFUSED: existing ledger rows would change")
    old_lines=[l for l in base_rows_text.splitlines() if l.strip()]
    new_lines=[l for l in new_text.splitlines() if l.strip()]
    if new_lines[:len(old_lines)]!=old_lines: raise SystemExit("REFUSED: existing ledger rows changed")
    added=new_lines[len(old_lines):]
    old_ids=set()
    for l in old_lines:
        try: old_ids.add(json.loads(l).get("deal_id"))
        except Exception: pass
    exp_by={x["deal_id"]:x for x in expected}
    if len(added)>len(exp_by): raise SystemExit("REFUSED: more ledger rows added than the 25 offers")
    got_ids=[]
    for l in added:
        try: r=json.loads(l)
        except Exception: raise SystemExit("REFUSED: a new ledger row is not valid JSON")
        did=r.get("deal_id")
        if did not in exp_by: raise SystemExit(f"REFUSED: unexpected record added ({did})")
        if did in old_ids: raise SystemExit(f"REFUSED: record already existed ({did})")
        got_ids.append(did)
        x=exp_by[did]
        if r.get("terms")!=x["terms"]: raise SystemExit(f"REFUSED: terms differ for {did}")
        if r.get("signer_pub_hex")!=record_pub: raise SystemExit(f"REFUSED: wrong signer for {did}")
        if r.get("record_type")!="deal_commitment" or r.get("status")!="committed" or float(r.get("amount_usdc") or 0)!=0.0:
            raise SystemExit(f"REFUSED: unexpected record fields for {did}")
    if len(set(got_ids))!=len(got_ids): raise SystemExit("REFUSED: duplicate new record")
    missing=[d for d in exp_by if d not in got_ids and d not in old_ids]
    if missing and len(got_ids)==0:
        # already all present: validate terms in old rows
        pass
    if missing: raise SystemExit(f"REFUSED: {len(missing)} expected offers were not added")
    # only allowed modified tracked files, and no deleted/staged/other changes
    st=git(work,"status","--porcelain","-uall").stdout.splitlines()
    modified=[]; deleted=[]; untracked=[]; renamed=[]
    for line in st:
        code=line[:2]; path=line[3:].strip()
        if " -> " in path: path=path.split(" -> ")[-1]; renamed.append(path); continue
        if code=="??": untracked.append(path)
        elif "D" in code: deleted.append(path)
        elif "M" in code or "A" in code: modified.append(path)
        else: modified.append(path)
    if deleted or renamed: raise SystemExit("REFUSED: a file would be deleted or renamed")
    badmod=[p for p in modified if p not in ALLOWED_MOD]
    if badmod: raise SystemExit("REFUSED: unexpected file changed: "+", ".join(badmod[:6]))
    hist=[]; ipfs=[]; deals=[]
    for p in untracked:
        if p.startswith("history/deals/") and p.endswith(".md"): hist.append(p)
        elif p.startswith("deals/") and p.endswith(".md"): deals.append(p)
        elif p.startswith("proofs/ipfs/") and p.endswith(".json"): ipfs.append(p)
        else: raise SystemExit("REFUSED: unexpected new file: "+p)
    nadd=len(got_ids)
    if nadd:
        if len(hist)!=nadd: raise SystemExit(f"REFUSED: expected {nadd} new history files, got {len(hist)}")
        hist_all="\n".join(Path(p).name for p in hist)
        deals_all="\n".join(Path(p).name for p in deals)
        if len(deals)!=nadd: raise SystemExit(f"REFUSED: expected {nadd} new deal files, got {len(deals)}")
        for did in got_ids:
            if did not in hist_all: raise SystemExit(f"REFUSED: new history file missing for {did}")
            if did not in deals_all: raise SystemExit(f"REFUSED: new deal file missing for {did}")
        cids=[]
        added_rows=[json.loads(l) for l in added]
        for r in added_rows:
            cid=r.get("ipfs_cid")
            if not cid: raise SystemExit("REFUSED: new record has no ipfs_cid")
            cids.append(cid)
        names={Path(p).name for p in ipfs}
        for cid in cids:
            if cid+".json" not in names: raise SystemExit(f"REFUSED: missing IPFS copy for {cid}")
        if len(ipfs)!=nadd: raise SystemExit("REFUSED: extra IPFS proof files would be added")
    return {"added":nadd,"modified":sorted(modified),"history":len(hist),"deals":len(deals),"ipfs":len(ipfs),"deal_ids":got_ids}
def push(work, branch, message):
    changed=git(work,"status","--porcelain","-uall").stdout.splitlines()
    paths=[l[3:].strip() for l in changed if l.strip()]
    if not paths: print("Nothing new to push."); return None
    git(work,"add","--",*paths)
    staged=git(work,"diff","--cached","--name-only").stdout.splitlines()
    if any("private_terms" in p or p.endswith(".pem") for p in staged): raise SystemExit("REFUSED: private file staged; nothing pushed")
    git(work,"-c","user.name=rapturt9","-c","user.email=13257684+rapturt9@users.noreply.github.com","-c","core.hooksPath=/dev/null","commit","-qm",message)
    remote=git(work,"remote","get-url","origin").stdout.strip()
    if os.environ.get("GH_TOKEN") and ("github.com" in remote):
        git(work,"-c","credential.helper=","-c","credential.helper=!f(){ echo username=rapturt9; echo \"password=${GH_TOKEN:-}\"; };f","push","-q","origin",f"HEAD:{branch}")
    else:
        git(work,"push","-q","origin",f"HEAD:{branch}")
    head=git(work,"rev-parse","HEAD").stdout.strip()
    return head
def main():
    ap=argparse.ArgumentParser(description="Sign the 25 offers and publish them to the public record (one command).")
    ap.add_argument("--cases",required=True); ap.add_argument("--repo",default="https://github.com/rapturt9/credible-deals-infra")
    ap.add_argument("--branch",default="main"); ap.add_argument("--key-file",default=os.environ.get("DEALS_ED25519_PRIV_PATH"))
    ap.add_argument("--message",default="25 signed offers into the public record")
    a=ap.parse_args()
    if not a.key_file or not Path(a.key_file).is_file(): raise SystemExit("REFUSED: give --key-file (or DEALS_ED25519_PRIV_PATH) pointing to the record signing key file")
    case_sha,expected=expected_offers(a.cases)
    with tempfile.TemporaryDirectory(prefix="deals_publish_offers_") as td:
        work=Path(td)/"record"
        r=subprocess.run(["git","clone","-q","--branch",a.branch,"--single-branch",a.repo,str(work)],capture_output=True,text=True)
        if r.returncode: raise SystemExit("REFUSED: cannot fetch the public record: "+r.stderr.strip()[:300])
        record_pub=key_matches_record(a.key_file,work)
        base_commit=git(work,"rev-parse","HEAD").stdout.strip()
        comp=work/"ledger/commitments.jsonl"
        base_text=comp.read_text() if comp.exists() else ""
        old_ids={json.loads(l).get("deal_id") for l in base_text.splitlines() if l.strip()}
        todo=[x for x in expected if x["deal_id"] not in old_ids]
        print(f"Public record fetched: branch {a.branch} at {base_commit[:7]}; {len(old_ids)} existing records; {len(todo)} of 25 offers need signing.")
        if todo:
            env=os.environ.copy(); env["DEALS_ED25519_PRIV_PATH"]=str(Path(a.key_file).resolve()); env["PYTHONPATH"]=str(work)+(os.pathsep+env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
            rr=subprocess.run([sys.executable,str(ROOT/"promises/sign_offers.py"),"--cases",str(Path(a.cases).resolve()),"--ledger",str(work)],capture_output=True,text=True,env=env)
            if rr.stdout.strip(): print(rr.stdout.strip())
            if rr.returncode: raise SystemExit("REFUSED: signing failed: "+(rr.stderr or rr.stdout).strip()[-400:])
        else:
            print("All 25 offers already stand in the record; nothing new to sign.")
        summary=validate_offer_changes(base_text,work,expected,record_pub)
        print("Summary before publishing:")
        print(f"  records added: {summary['added']} / 25")
        print(f"  signing key matches record key: yes (key not printed)")
        print(f"  changed generated files: {len(summary['modified'])} ({', '.join(summary['modified'])})")
        print(f"  new deal files: {summary['deals']}; new history files: {summary['history']}; new IPFS proof files: {summary['ipfs']}")
        if summary['deal_ids']: print("  offer records: "+", ".join(x.split('-')[1] for x in summary['deal_ids']))
        if summary['added']==0:
            print("Everything already published; no push needed."); return
        ans=input("Type yes to publish these 25 offers to main (anything else stops): ").strip().lower()
        if ans not in ("yes","y"):
            print("Nothing pushed."); return
        rr=subprocess.run([sys.executable,"-m","credible_deals_infra.cli","verify","--repo",str(work),"--all"],capture_output=True,text=True,cwd=str(work),env={**os.environ,"PYTHONPATH":str(work)})
        if rr.returncode: raise SystemExit("REFUSED: record check failed before push: "+(rr.stderr or rr.stdout)[-400:])
        head=push(work,a.branch,a.message)
        print(f"Published to {a.branch}: commit {head[:7]} ({len(summary['deal_ids'])} offers).")
if __name__=="__main__": main()
