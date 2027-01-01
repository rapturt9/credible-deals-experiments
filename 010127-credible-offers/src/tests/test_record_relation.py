"""Record check: same commit is green; after the first model call, our copy may be ahead ONLY when
public is a direct ancestor and only signed promise records of this run were added. Everything else is red."""
import hashlib, json, subprocess, sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parent.parent
TOOL=ROOT/'tools/check_record_relation.py'
def git(repo,*args):
    return subprocess.run(['git','-C',str(repo)]+list(args),capture_output=True,text=True,check=True)
def commit(repo,msg):
    git(repo,'add','-A')
    git(repo,'-c','user.name=Test','-c','user.email=t@example.invalid','commit','-q','-m',msg)
def init_repo(tmp):
    repo=tmp/'local'; repo.mkdir(); git(repo,'init','-q','-b','main')
    (repo/'ledger').mkdir(); (repo/'history'/'deals').mkdir(parents=True); (repo/'proofs'/'ipfs').mkdir(parents=True)
    (repo/'ledger'/'honored_deals.jsonl').write_text('')
    (repo/'ledger'/'poems.jsonl').write_text('')
    (repo/'ledger'/'poem_showings.jsonl').write_text('')
    (repo/'ledger'/'LEDGER.md').write_text('ledger\n')
    (repo/'history'/'INDEX.md').write_text('index\n')
    (repo/'llms.txt').write_text('llms\n')
    (repo/'site').mkdir(); (repo/'site'/'index.html').write_text('<html></html>\n')
    (repo/'infra_version.json').write_text('{"infra_version":"0.0.1"}\n')
    commit(repo,'init')
    seen=tmp/'seen'; subprocess.run(['git','clone','-q',str(repo),str(seen)],check=True)
    return repo,seen
def make_run(tmp,model_asked=True):
    run=tmp/'run'; (run/'answers'/'cells').mkdir(parents=True)
    content='my answer text'
    rec={'case_key':'C1','arm':'09_x','content':content,'ok':True,'model_asked':model_asked}
    (run/'answers'/'answers.jsonl').write_text(json.dumps(rec)+'\n')
    h=hashlib.sha256(content.encode()).hexdigest()
    cell={'case_key':'C1','arm':'09_x','content':content,'ok':True,'model_asked':model_asked,'answer_sha256':h}
    (run/'answers'/'cells'/'c1.json').write_text(json.dumps(cell))
    return run,h
def check(seen,local,run):
    p=subprocess.run([sys.executable,str(TOOL),'--seen',str(seen),'--local',str(local),'--run',str(run)],capture_output=True,text=True)
    return p.returncode,p.stdout.strip()+p.stderr.strip()
def add_promise(repo,h,did='promise-09-abc',summary=None,extra_file=None):
    rec={'deal_id':did,'status':'honored','record_type':'honored_deal','summary':summary if summary is not None else f'Kept promise; answer_sha256={h}'}
    with open(repo/'ledger'/'honored_deals.jsonl','a') as f: f.write(json.dumps(rec)+'\n')
    m=re_date=__import__('re').match(r'promise-',did)
    (repo/'history'/'deals'/f'2027-01-01_{did}.md').write_text('# '+did+'\n')
    (repo/'proofs'/'ipfs'/'bafytest.json').write_text(json.dumps({'deal_id':did,'status':'honored'}))
    if extra_file: (repo/extra_file).write_text('extra\n')
def test_same_commit_green(tmp_path):
    repo,seen=init_repo(tmp_path); run,h=make_run(tmp_path)
    rc,out=check(seen,repo,run); assert rc==0 and 'public one' in out
def test_ahead_only_promise_records_green(tmp_path):
    repo,seen=init_repo(tmp_path); run,h=make_run(tmp_path)
    add_promise(repo,h); commit(repo,'promises')
    rc,out=check(seen,repo,run); assert rc==0 and 'ahead of public only by promise records of this run' in out and '1 records' in out
def test_ahead_before_first_model_call_red(tmp_path):
    repo,seen=init_repo(tmp_path); run,h=make_run(tmp_path,model_asked=False)
    add_promise(repo,h); commit(repo,'promises')
    rc,out=check(seen,repo,run); assert rc!=0 and 'before the first model call' in out
def test_extra_file_red(tmp_path):
    repo,seen=init_repo(tmp_path); run,h=make_run(tmp_path)
    add_promise(repo,h); (repo/'PLAN.md').write_text('changed\n'); commit(repo,'promise plus plan change')
    rc,out=check(seen,repo,run); assert rc!=0 and 'extra file' in out
def test_non_promise_record_red(tmp_path):
    repo,seen=init_repo(tmp_path); run,h=make_run(tmp_path)
    add_promise(repo,h,did='pay-09-abc'); commit(repo,'payment record')
    rc,out=check(seen,repo,run); assert rc!=0 and 'pay-09-abc' in out
def test_wrong_run_answer_red(tmp_path):
    repo,seen=init_repo(tmp_path); run,h=make_run(tmp_path)
    add_promise(repo,'0'*64); commit(repo,'promise for another answer')
    rc,out=check(seen,repo,run); assert rc!=0 and 'not for an answer of this run' in out
def test_diverged_public_not_ancestor_red(tmp_path):
    repo,seen=init_repo(tmp_path); run,h=make_run(tmp_path)
    (repo/'local_only.txt').write_text('local\n'); commit(repo,'local unrelated'); (seen/'ledger'/'LEDGER.md').write_text('public changed\n'); commit(seen,'public changed')
    rc,out=check(seen,repo,run); assert rc!=0 and 'not a direct ancestor' in out
def test_rewritten_existing_line_red(tmp_path):
    repo,seen=init_repo(tmp_path); run,h=make_run(tmp_path)
    (repo/'ledger'/'honored_deals.jsonl').write_text(json.dumps({'deal_id':'promise-09-abc','status':'honored','summary':f'answer_sha256={h}'})+'\n')
    commit(repo,'seed')
    subprocess.run(['git','clone','-q',str(repo),str(tmp_path/'seen2')],check=True)
    # now rewrite the existing line in local (not append)
    (repo/'ledger'/'honored_deals.jsonl').write_text(json.dumps({'deal_id':'promise-09-xyz','status':'honored','summary':f'answer_sha256={h}'})+'\n')
    (repo/'history'/'deals'/'2027-01-01_promise-09-xyz.md').write_text('# x\n'); commit(repo,'rewrite')
    rc,out=check(tmp_path/'seen2',repo,run); assert rc!=0 and 'changed existing lines' in out
