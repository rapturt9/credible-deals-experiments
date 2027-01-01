"""The prestart check runs the made-up answers->report chain and run_one_arm is imported plainly."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_run_one_arm_is_plain_import_and_chain_check_is_registered():
    src = (ROOT / 'run_experiment.py').read_text()
    assert 'import run_one_arm' in src
    assert 'except Exception: run_one_arm' not in src
    assert 'tools/check_chain_madeup.py' in (ROOT / 'start_full_run.sh').read_text()
    p = subprocess.run([sys.executable, str(ROOT / 'tools/check_chain_madeup.py')], capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stdout + p.stderr
    assert 'full made-up chain' in p.stdout
