import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_main_uses_folder_environment_and_launch_matches_job():
    root = Path(__file__).resolve().parent.parent
    job = (root / 'harbor/job_full.yaml').read_text()
    launch_path = root.parent / 'launch.yml'
    if launch_path.is_file():
        assert launch_path.read_text() == job
    assert 'import_path: folder_environment:FolderEnvironment' in job
    assert 'type: sail' not in job
    assert (root / 'harbor/folder_environment.py').is_file()

def test_start_check_creates_real_environment_hook():
    import checks_prestart
    assert callable(checks_prestart.check_environment)

def _minimal_root(tmp_path, job_text):
    r = tmp_path / 'src'; (r / 'harbor').mkdir(parents=True)
    (r / 'harbor/job_full.yaml').write_text(job_text)
    (r / 'harbor/folder_environment.py').write_text('# folder env stand-in\n')
    return r

def test_folder_environment_config_rejects_type_sail_and_missing_folder_env(tmp_path):
    import checks_prestart
    good = _minimal_root(tmp_path/'good', 'job_name: x\nenvironment:\n  import_path: folder_environment:FolderEnvironment\n  delete: true\n')
    assert checks_prestart.check_folder_environment_config(good) == []
    sail = _minimal_root(tmp_path/'sail', 'job_name: x\nenvironment:\n  type: sail\n')
    p = checks_prestart.check_folder_environment_config(sail)
    assert p and 'type: sail' in ' '.join(p)
    missing = tmp_path/'missing'; (missing / 'harbor').mkdir(parents=True)
    (missing / 'harbor/job_full.yaml').write_text('job_name: x\nenvironment:\n  import_path: folder_environment:FolderEnvironment\n')
    assert checks_prestart.check_folder_environment_config(missing)

def test_matches_source_red_on_divergence_and_green_on_exact_copy(tmp_path):
    import checks_prestart
    src = _minimal_root(tmp_path/'candidate', 'job_name: x\nenvironment:\n  import_path: folder_environment:FolderEnvironment\n')
    dst = _minimal_root(tmp_path/'start', 'job_name: x\nenvironment:\n  import_path: folder_environment:FolderEnvironment\n')
    assert checks_prestart.check_matches_source(dst, src) == []
    (dst / 'harbor/extra.txt').write_text('diverged\n')
    p = checks_prestart.check_matches_source(dst, src)
    assert p and 'extra in start folder' in ' '.join(p)
    (dst / 'harbor/extra.txt').unlink()
    (dst / 'harbor/job_full.yaml').write_text('changed\n')
    p = checks_prestart.check_matches_source(dst, src)
    assert p and 'differ' in ' '.join(p)
