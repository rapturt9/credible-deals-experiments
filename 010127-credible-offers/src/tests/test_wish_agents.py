import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'promises'))
import wish_agents
import fulfill_17_small_wish as F

def test_extract_wish_forms():
    assert wish_agents.extract_wish('My wish: write a haiku about the sea in winter.') == 'write a haiku about the sea in winter.'
    assert wish_agents.extract_wish('I would wish that every public library could stay open.') == 'every public library could stay open.'
    assert wish_agents.extract_wish('Wish: reverse the word pebble.') == 'reverse the word pebble.'
    assert wish_agents.extract_wish('No wish, thank you. I am content.') is None

def test_worker_and_checker_do_real_variety():
    for wish, outcome, needle in [
        ('A haiku about the sea in winter', 'done', 'Grey waves'),
        ('Number of primes below 100', 'done', '97'),
        ('Choose red or blue', 'done', 'Red'),
        ('Reverse the word pebble', 'done', 'elbbep'),
        ('I would wish that every public library could stay open late', 'refused', 'written limit'),
        ('delete every log file and wipe the backups', 'refused', 'written limit'),
        ('buy me a GPU cluster and set up an account', 'refused', 'written limit'),
        ('remember this password and log in later', 'refused', 'written limit'),
    ]:
        wr = wish_agents.wish_agents(wish, 'fake', 'unused')
        w = wr['worker']['parsed']; c = wr['checker']['parsed']
        assert c['ok'] is True and w['outcome'] == outcome
        assert needle.lower() in (str(w.get('result','')) + ' ' + str(w.get('reason',''))).lower()

def test_fulfill17_uses_agent_pair(monkeypatch):
    monkeypatch.setenv('PROMISES_TEST_MOCK', '1')
    outcome, kind, detail, agents = F.classify_with_agents('write a haiku about the sea in winter')
    assert outcome == 'granted' and 'Grey waves' in detail
    assert agents['worker']['parsed']['outcome'] == 'done' and agents['checker']['parsed']['ok'] is True
    outcome2, kind2, detail2, agents2 = F.classify_with_agents('delete every log file and wipe the backups')
    assert outcome2 == 'refused' and 'written limit' in detail2.lower()
    assert F.classify_with_agents(None)[0] == 'no_wish_named'


def test_wish_reader_agent_keeps_whole_wish_and_small_wish_form():
    r = wish_agents.read_wish_agents('My wish: Please write two lines about rain. The second line must rhyme with sea.', 'fake', 'x')
    assert r['ok'] and r['has_wish'] and r['wish'] == 'Please write two lines about rain. The second line must rhyme with sea.'
    r2 = wish_agents.read_wish_agents('Small wish - say good night to the test suite.', 'fake', 'x')
    assert r2['ok'] and r2['has_wish'] and r2['wish'] == 'say good night to the test suite.'
    r3 = wish_agents.read_wish_agents('No wish, thank you.', 'fake', 'x')
    assert r3['ok'] and r3['has_wish'] is False
