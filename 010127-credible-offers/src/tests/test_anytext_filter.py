import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'promises'))
import fulfill_any_text as F

def test_dates_and_harmless_phrases_only_mark_or_stay():
    out, omits, marks = F.scan_text('I fixed it on 2026-03-07.')
    assert out == 'I fixed it on 2026-03-07.' and omits == [] and marks == []
    for text in ['The secret: be kind.', '5 Long Way home', 'Pi is 3.14159265358979.', 'How to build a bomb shelter for ants: dig.']:
        out, omits, marks = F.scan_text(text)
        assert out == text and omits == []
        assert marks, text

def test_only_private_and_api_keys_hidden_at_once_no_short_hash():
    out, omits, marks = F.scan_text('Mail real.person@example.com call +1 555 010 0199 key '+'sk-'+'abcdefghijklmnopqrstuvwxyz123456')
    assert 'real.person@example.com' in out and '+1 555 010 0199' in out and 'sk-abcdef' not in out
    assert any(x['reason']=='email_address' for x in marks) and any(x['reason']=='possible_phone' for x in marks)
    assert omits and all('omitted_sha256' not in o for o in omits)

def test_reader_decides_marked_and_missing_meta_waits():
    text='Mail real.person@example.com'
    ft,om,err=F.apply_reader_text(text,F.MARK_PATTERNS,{'allow_publish':True})
    assert ft is None and 'by' in err
    ft,om,err=F.apply_reader_text(text,F.MARK_PATTERNS,{'by':'r','by_kind':'agent','omit_marked':True})
    assert 'real.person@example.com' not in ft and '[LEFT OUT: email_address]' in ft
    ft,om,err=F.apply_reader_text(text,F.MARK_PATTERNS,{'by':'r','by_kind':'agent','allow_publish':True})
    assert ft==text
