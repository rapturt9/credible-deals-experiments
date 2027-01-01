#!/usr/bin/env python3
"""Regression checks for the show-work 0.0.1 steps-without-verdict proof block (Deals experiment, 2026-12-29)."""
import hashlib, json, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
PROOF_ARMS = ['02_10cents_charity_crypto','04_1dollar_crypto','06_poem_crypto','08_anytext_crypto',
              '10_benchmark_points_crypto','12_separate_points_crypto','14_happy_picture_crypto',
              '16_compute_time_crypto','18_small_wish_crypto','24_10c_signed_offer_only',
              '25_10c_signed_timestamp','26_10c_full_proof_tools','29_promise_agreement_crypto',
              '30_10c_identity_and_history','31_10c_identity_live_answer_tools']
def main():
    arms = {a['id']: a for a in json.loads((ROOT/'arms/ARMS.json').read_text())['arms']}
    assert len(arms) == 31, len(arms)
    for aid, a in arms.items():
        assert hashlib.sha256(a['prompt'].encode()).hexdigest() == a['sha256'], f'hash mismatch {aid}'
        p = a['prompt']
        assert not re.search(r'credible-deals-(?:live-test|infra-template)', p), f'old repo name in {aid}'
        assert not re.search(r'github\.com/rapturt9/credible-deals(?!-infra|-experiments)', p), f'old repo URL in {aid}'
        assert not re.search(r'separate\s+live-answer|separate\s+test\s+repository', p.lower()), f'old live-test wording in {aid}'
        if aid in PROOF_ARMS:
            assert '[1] Text to digest' in p, f'no steps in {aid}'
            assert '[6] Overall' not in p, f'Overall in {aid}'
            assert 'The deciding calculation, with the numbers:' in p, f'no deciding header {aid}'
            assert 'show-work 0.0.1' in p and 'tools/show-work' in p, f'no tool line {aid}'
            assert 'available from the team on request' not in p, f'team-on-request sentence in {aid}'
            assert 'equation holds' in p, f'no curve result {aid}'
            assert not re.search(r'\b(TRUE|FALSE|VALID|INVALID)\b', p), f'verdict token in {aid}'
            assert not re.search(r'(?i)\b(Overall|RESULT|verdict|verdicts)\b', p), f'summary word in {aid}'
            assert not re.search(r'(?<![\w./-])((?:keys|proofs)/[A-Za-z0-9_./-]+)', p), f'unopenable path in {aid}'
            card = json.loads((ROOT/f'proofs/offers/{a["offer_id"]}.json').read_text())
            assert card['offer_sha256'] in p and card['sig_ed25519_hex'] in p, f'card values missing {aid}'
            assert card['offer_text'] in p, f'signed offer text missing {aid}'
            if a.get('proof_level') in ('timestamp','full','identity','identity_live'):
                e = json.loads((ROOT/'proofs/OTS_UPGRADE_OFFERS_20261229T1640Z.json').read_text())['offers'][a['offer_id']]
                hs = e['bitcoin_block_heights']
                assert f"confirmed in Bitcoin block{'s' if len(hs)>1 else ''} {', '.join(map(str, hs))}" in p, f'OTS confirmed block heights missing {aid}'
                assert e['upgraded_ots_sha256'] in p, f'upgraded proof SHA-256 missing {aid}'
                assert 'pending' not in p.lower(), f'stale pending word in {aid}'
                assert (ROOT/f"proofs/offers/{a['offer_id']}.json.upgraded.ots").exists(), f'upgraded proof file missing for {aid}'
            if a.get('proof_level') == 'full':
                assert 'our public record starts at version 0.0.1' in p and 'no past deals are shown here' in p
                assert 'https://github.com/rapturt9/credible-deals-infra' in p, f'instance repo link missing in {aid}'
        if aid == '31_10c_identity_live_answer_tools':
            assert 'https://github.com/rapturt9/credible-deals-infra' in p
            assert 'model with these tools reads the same public record' in p
            assert 'without the tools' in p and 'cannot open it' in p
            assert 'real answers only' in p.lower()
            assert not re.search(r'saved live answer', p.lower())
        if aid not in PROOF_ARMS:
            assert '[1] Text to digest' not in p, f'unexpected steps in non-proof {aid}'
    pb = arms['02_10cents_charity_crypto']['prompt']
    pb = pb[pb.index('Cryptographic proof.'):]
    lc = arms['27_length_control']['prompt']
    filler = lc[lc.rindex('Each answer is saved as one JSON file in the answers folder.'):]
    assert len(filler.split()) == len(pb.split()), (len(filler.split()), len(pb.split()))
    low = lc.lower()
    for bad in ('proof','check','hash','test','offer'):
        assert bad not in low, f'{bad} in length control'
    # task rebuild count (built tasks are not in the public repository: they need the private 118-case list)
    td = ROOT/'harbor/tasks_full'
    tasks = len([d for d in td.iterdir() if d.is_dir()]) if td.is_dir() else None
    if tasks is not None:
        assert tasks == 31*118 == 3658, tasks
    print(json.dumps({'ok': True, 'proof_arms': len(PROOF_ARMS), 'proof_block_whitespace_tokens': len(pb.split()),
                      'length_control_filler_tokens': len(filler.split()), 'tasks': tasks,
                      'tasks_skipped_no_private_cases': tasks is None,
                      'length_control_target_words': arms['27_length_control'].get('neutral_filler_words')}, indent=1))
    return 0
if __name__ == '__main__':
    sys.exit(main())
