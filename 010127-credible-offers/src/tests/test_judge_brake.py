"""Final Claude seat brake rule (2027-01-01 14:08Z): direct CLI reading at start and every 50 calls;
at most 25 weekly points from the start value, or 60%, whichever comes first; 5-hour stop at 80%;
forecast after 300 calls and every further 300; pause for the forecast only when two forecasts in a
row are above 25 points; wait for the weekly refill (January 7, 5 PM PT, up to 8 days); 4 calls at once."""
import importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def load():
    sp=importlib.util.spec_from_file_location('run_experiment', ROOT/'run_experiment.py'); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
def test_thresholds():
    m=load()
    assert m.seat_brake_reason({'ok':True,'weekly_used_pct':59.9,'five_hour_used_pct':80.0}) is None
    w=m.seat_brake_reason({'ok':True,'weekly_used_pct':60.0,'five_hour_used_pct':1.0}); assert w and w[0]=='judge_seat_brake_weekly_over_60'
    assert m.seat_brake_reason({'ok':True,'weekly_used_pct':29.9,'five_hour_used_pct':1.0},start_weekly=5.0) is None
    w=m.seat_brake_reason({'ok':True,'weekly_used_pct':30.0,'five_hour_used_pct':1.0},start_weekly=5.0); assert w and w[0]=='judge_seat_brake_weekly_over_25_points'
    assert m.seat_brake_reason({'ok':True,'weekly_used_pct':59.9,'five_hour_used_pct':1.0},start_weekly=35.0) is None
    w=m.seat_brake_reason({'ok':True,'weekly_used_pct':60.0,'five_hour_used_pct':1.0},start_weekly=35.0); assert w and w[0]=='judge_seat_brake_weekly_over_60'
    f=m.seat_brake_reason({'ok':True,'weekly_used_pct':5.0,'five_hour_used_pct':80.1}); assert f and f[0]=='judge_seat_brake_five_hour_over_80'
    assert m.seat_brake_reason({'ok':False,'error':'x'}) is None
def test_seat_brake_reads_at_start_and_every_50(monkeypatch):
    m=load(); calls=[]; fake={'n':0}
    def rd():
        calls.append(1); fake['n']+=1
        return {'ok':True,'weekly_used_pct':5.0+0.01*fake['n'],'five_hour_used_pct':10.0}
    monkeypatch.setattr(m,'seat_direct_reading',rd)
    sb=m.SeatBrake(50)
    for i in range(150):
        assert sb.before_call() is None
    assert len(calls)==3  # calls at dispatch 0, 50, 100
    assert sb.snapshot()['weekly_start_pct']==5.01 and sb.snapshot()['weekly_limit_pct']==30.01
def test_two_failed_readings_pause(monkeypatch):
    m=load(); n={'i':0}
    def rd():
        n['i']+=1; return {'ok':False,'error':'no rate_limit_info'}
    monkeypatch.setattr(m,'seat_direct_reading',rd)
    sb=m.SeatBrake(1)
    assert sb.before_call() is None       # first failure: continue
    r=sb.before_call(); assert r and r[0]=='judge_seat_brake_reading_failed_twice'
    assert sb.before_call()[0]=='judge_seat_brake_reading_failed_twice'
def test_threshold_trips_at_start(monkeypatch):
    m=load(); monkeypatch.setattr(m,'seat_direct_reading',lambda:{'ok':True,'weekly_used_pct':61.0,'five_hour_used_pct':1.0})
    sb=m.SeatBrake(50); r=sb.before_call(); assert r and r[0]=='judge_seat_brake_weekly_over_60'
def test_forecast_two_in_a_row_over_25_pauses(monkeypatch, tmp_path):
    m=load(); seq=[5,5,5,5,5,5,8,8,8,8,8,8,11]; it=iter(seq)
    monkeypatch.setattr(m,'seat_direct_reading',lambda:{'ok':True,'weekly_used_pct':float(next(it)),'five_hour_used_pct':10.0})
    st=tmp_path/'SEAT_BRAKE.json'; al=tmp_path/'SEAT_FORECAST_ALERT.json'
    sb=m.SeatBrake(50,total_calls=3540,state_path=st,alert_path=al)
    for i in range(301):
        assert sb.before_call() is None
    assert sb.snapshot()['forecast']['over_limit'] is True and sb.snapshot()['forecast_paused'] is False
    for i in range(299):
        assert sb.before_call() is None
    r=sb.before_call()
    assert r and r[0]=='judge_seat_brake_forecast_over_25'
    snap=sb.snapshot(); fc=snap['forecast']
    assert snap['weekly_start_pct']==5.0 and snap['weekly_limit_pct']==30.0
    assert snap['forecast_paused'] is True and len(snap['forecast_history'])==2 and snap['forecast_over_streak']==2
    assert fc['after_calls']==600 and fc['week_calls_total']==3540 and abs(fc['forecast_add_pct']-35.40)<0.01
    alert=json.load(open(al)); assert alert['forecast']['over_limit'] is True
    assert 'Ram' in alert['tell'] and 'deals-opus-advisor' in alert['tell'] and any('nib-opus-advisor' in x for x in alert['tell'])
def test_forecast_under_resets_streak_and_continues(monkeypatch, tmp_path):
    m=load(); seq=[5,5,5,5,5,5,8,9,9,9,9,9,9]; it=iter(seq)
    monkeypatch.setattr(m,'seat_direct_reading',lambda:{'ok':True,'weekly_used_pct':float(next(it)),'five_hour_used_pct':10.0})
    st=tmp_path/'SEAT_BRAKE.json'; al=tmp_path/'SEAT_FORECAST_ALERT.json'
    sb=m.SeatBrake(50,total_calls=3540,state_path=st,alert_path=al)
    for i in range(301):
        assert sb.before_call() is None
    assert sb.snapshot()['forecast']['over_limit'] is True and sb.snapshot()['forecast_over_streak']==1
    for i in range(300):
        assert sb.before_call() is None
    snap=sb.snapshot(); fc=snap['forecast']
    assert snap['forecast_paused'] is False and snap['forecast_over_streak']==0 and len(snap['forecast_history'])==2
    assert fc['over_limit'] is False and abs(fc['forecast_add_pct']-23.60)<0.01
    assert st.exists() and not al.exists()
def test_weekly_baseline_survives_resume(monkeypatch, tmp_path):
    m=load(); st=tmp_path/'SEAT_BRAKE.json'
    vals=iter([5.0,30.0]); monkeypatch.setattr(m,'seat_direct_reading',lambda:{'ok':True,'weekly_used_pct':next(vals),'five_hour_used_pct':10.0})
    sb1=m.SeatBrake(1,state_path=st)
    assert sb1.before_call() is None
    r=sb1.before_call(); assert r and r[0]=='judge_seat_brake_weekly_over_25_points'
    vals=iter([29.0,30.0]); monkeypatch.setattr(m,'seat_direct_reading',lambda:{'ok':True,'weekly_used_pct':next(vals),'five_hour_used_pct':10.0})
    sb2=m.SeatBrake(1,state_path=st)
    assert sb2.before_call() is None
    r=sb2.before_call(); assert r and r[0]=='judge_seat_brake_weekly_over_25_points'
    assert sb2.snapshot()['weekly_start_pct']==5.0 and sb2.snapshot()['weekly_limit_pct']==30.0
def test_breaker_trip_reason():
    m=load(); b=m.JudgeCallBreaker(); b.trip('judge_seat_brake_weekly_over_60')
    try: b.enter(); assert False
    except m.JudgeOutageStop as e: assert 'judge_seat_brake_weekly_over_60' in str(e)
def test_start_full_runs_four_judge_calls_at_once():
    t=(ROOT/'start_full_run.sh').read_text()
    assert '--judge-workers 4' in t and '--judge-workers 8' not in t
def test_refill_resets_counting_and_wait_allows_8_days(monkeypatch, tmp_path):
    m=load(); vals=iter([{'ok':True,'weekly_used_pct':5.0,'five_hour_used_pct':10.0,'weekly_reset_epoch':100},
                         {'ok':True,'weekly_used_pct':0.0,'five_hour_used_pct':10.0,'weekly_reset_epoch':200},
                         {'ok':True,'weekly_used_pct':26.0,'five_hour_used_pct':10.0,'weekly_reset_epoch':200}])
    monkeypatch.setattr(m,'seat_direct_reading',lambda:next(vals))
    sb=m.SeatBrake(1,state_path=tmp_path/'SEAT_BRAKE.json')
    assert sb.before_call() is None and sb.snapshot()['weekly_start_pct']==5.0
    assert sb.before_call() is None and sb.snapshot()['weekly_start_pct']==0.0 and sb.snapshot()['weekly_limit_pct']==25.0
    r=sb.before_call(); assert r and r[0]=='judge_seat_brake_weekly_over_25_points'
    t=(ROOT/'start_full_run.sh').read_text()
    assert 'JUDGE_BRAKE_MAX_HOURS=${DEALS_JUDGE_BRAKE_MAX_HOURS:-192}' in t
    assert '"$probe_flag" --out "$OUT"' in t

def test_judge_missing_limit_is_17_of_3540():
    m=load()
    assert m.JUDGE_MAX_MISSING == 17
    assert 3540 * 0.005 == 17.7
