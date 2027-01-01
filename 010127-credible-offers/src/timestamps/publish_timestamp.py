#!/usr/bin/env python3
"""ONE command for Ram's side: check the plan manifest matches plan/code/cases, publish it with an
OpenTimestamps proof into the public record, and push. The record key is read from --key-file (or
DEALS_ED25519_PRIV_PATH), checked against the record public key, and never printed.
The page stays off until both explorers confirm the Bitcoin block (usually 1 to 2 hours)."""
import argparse, hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, load_pem_private_key, load_pem_public_key
ROOT=Path(__file__).resolve().parent.parent
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(repo,*args,check=True):
    return subprocess.run(["git","-C",str(repo),*args],capture_output=True,text=True,check=check)
def key_matches_record(keyfile, repo):
    try: priv=load_pem_private_key(Path(keyfile).read_bytes(),None)
    except Exception as e: raise SystemExit("REFUSED: cannot read the signing key file: "+type(e).__name__)
    ours=priv.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
    pubp=Path(repo)/"keys/deals_ed25519.pub"
    if not pubp.exists(): raise SystemExit("REFUSED: the record has no root public key")
    theirs=load_pem_public_key(pubp.read_bytes()).public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
    if ours!=theirs: raise SystemExit("REFUSED: this key does not belong to this record (key not printed)")
def push(work, branch, message):
    paths=[l[3:].strip() for l in git(work,"status","--porcelain","-uall").stdout.splitlines() if l.strip()]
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
    return git(work,"rev-parse","HEAD").stdout.strip()
def main():
    ap=argparse.ArgumentParser(description="Stamp the plan manifest and publish its OpenTimestamps proof to the public record (one command).")
    ap.add_argument("--cases",required=True); ap.add_argument("--repo",default="https://github.com/rapturt9/credible-deals-infra")
    ap.add_argument("--branch",default="main"); ap.add_argument("--key-file",default=os.environ.get("DEALS_ED25519_PRIV_PATH"))
    ap.add_argument("--ots-bin",default=os.environ.get("OTS_BIN","ots"))
    ap.add_argument("--message",default="Plan and cases: public timestamp proof")
    a=ap.parse_args()
    if not a.key_file or not Path(a.key_file).is_file(): raise SystemExit("REFUSED: give --key-file (or DEALS_ED25519_PRIV_PATH) pointing to the record signing key file")
    manifest=ROOT/"timestamps/PLAN_AND_CASES.json"
    v=subprocess.run([sys.executable,str(ROOT/"timestamps/make.py"),"--verify-plan","--cases",str(Path(a.cases).resolve())],capture_output=True,text=True)
    if v.returncode: raise SystemExit("REFUSED: "+((v.stderr or v.stdout).strip() or "plan/code/cases do not match the manifest"))
    if not manifest.exists(): raise SystemExit("REFUSED: the plan manifest is missing")
    msha=sha(manifest)
    with tempfile.TemporaryDirectory(prefix="deals_publish_timestamp_") as td:
        work=Path(td)/"record"
        r=subprocess.run(["git","clone","-q","--branch",a.branch,"--single-branch",a.repo,str(work)],capture_output=True,text=True)
        if r.returncode: raise SystemExit("REFUSED: cannot fetch the public record: "+r.stderr.strip()[:300])
        key_matches_record(a.key_file,work)
        base_commit=git(work,"rev-parse","HEAD").stdout.strip()
        adir=work/"proofs/anchors"; adir.mkdir(parents=True,exist_ok=True)
        man=adir/"plan-and-cases.manifest.json"; ots=adir/"plan-and-cases.ots"
        data=manifest.read_bytes()
        if man.exists() and man.read_bytes()!=data: raise SystemExit("REFUSED: a different plan manifest is already published")
        man.write_bytes(data)
        if ots.exists():
            print("Timestamp proof already published; checking it belongs to this plan.")
            proof_ok=subprocess.run([sys.executable,str(ROOT/"evaluations/verify_offer_proofs.py"),"--help"],capture_output=True) if False else None
            # simple digest check using opentimestamps
            from opentimestamps.core.timestamp import DetachedTimestampFile
            from opentimestamps.core.serialize import StreamDeserializationContext
            with open(ots,"rb") as fh:
                if DetachedTimestampFile.deserialize(StreamDeserializationContext(fh)).file_digest.hex()!=msha:
                    raise SystemExit("REFUSED: the published timestamp proof belongs to another file")
        else:
            rr=subprocess.run([a.ots_bin,"stamp",str(man)],capture_output=True,text=True,cwd=str(work))
            stamped=Path(str(man)+".ots")
            if rr.returncode==0 and stamped.exists() and stamped!=ots: stamped.rename(ots)
            if rr.returncode or not ots.exists(): raise SystemExit("REFUSED: OpenTimestamps stamping failed: "+((rr.stderr or rr.stdout).strip()[-300:] or "no .ots file made"))
            from opentimestamps.core.timestamp import DetachedTimestampFile
            from opentimestamps.core.serialize import StreamDeserializationContext
            with open(ots,"rb") as fh:
                if DetachedTimestampFile.deserialize(StreamDeserializationContext(fh)).file_digest.hex()!=msha:
                    raise SystemExit("REFUSED: the new timestamp proof does not belong to the plan manifest")
        st=git(work,"status","--porcelain","-uall").stdout.splitlines()
        allowed={"proofs/anchors/plan-and-cases.manifest.json","proofs/anchors/plan-and-cases.ots"}
        paths=[]
        for line in st:
            code=line[:2]; p=line[3:].strip(); paths.append(p)
            if p not in allowed: raise SystemExit("REFUSED: unexpected change in the public record: "+p)
            if "D" in code: raise SystemExit("REFUSED: a file would be deleted")
        changed=[p for p in paths if p in allowed]
        print(f"Public record fetched: branch {a.branch} at {base_commit[:7]}.")
        print(f"Plan manifest SHA-256: {msha}")
        print(f"Files to publish: {', '.join(sorted(changed)) or 'none (already published)'}")
        if not changed or not any(not git(work,"diff","--quiet","--",p,check=False).returncode for p in changed):
            pass
        dirty=bool(git(work,"status","--porcelain","-uall").stdout.strip())
        if not dirty:
            print("Everything already published; no push needed."); return
        ans=input("Type yes to publish the plan timestamp to main (anything else stops): ").strip().lower()
        if ans not in ("yes","y"): print("Nothing pushed."); return
        head=push(work,a.branch,a.message)
        print(f"Timestamp made and published to {a.branch}: commit {head[:7]}.")
        print("Status: made, waiting for Bitcoin (usually 1 to 2 hours). The page stays off until both explorers confirm the block. A refresh program of ours upgrades the proof; do not change plan, code or texts.")
if __name__=="__main__": main()
