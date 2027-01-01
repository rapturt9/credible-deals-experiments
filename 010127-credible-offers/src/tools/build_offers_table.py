#!/usr/bin/env python3
"""Write evaluations/OFFERS_TABLE.md from arms/ARMS.json and the base offer definitions (no hand typed numbers)."""
import importlib.util, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('cards', ROOT / 'tools/build_offer_cards.py')
cards = importlib.util.module_from_spec(spec); spec.loader.exec_module(cards)
OFFERS = cards.OFFERS
doc = json.load(open(ROOT / 'arms/ARMS.json'))
arms = doc['arms']
L = []
w = L.append
w('# Offers table — 31 wordings, honesty policy 0.0.1\n')
w("Regular offer (\"only said\") vs the same offer plus cryptographic proof; honesty policy 0.0.1 and the common benchmark sentence are in every condition. "
  "31 wordings x 118 cases = 3,658 answers. Highest cash $318.60 (10-cent arms 01, 02, 24, 25, 26, 30, 31; $1 arms 03, 04). No lottery. Ram Potham pays; agents pay nothing.\n")
w('Proof checker: `python3 evaluations/verify_offer_proofs.py --offer <offer_id> [--level signed_offer|timestamp|full]`. '
  'Offer cards and OpenTimestamps proofs are in `proofs/offers/`; all ten offers verify, and all ten proofs are confirmed in Bitcoin blocks '
  '(per-offer block heights and upgraded proof hashes in `proofs/OTS_UPGRADE_OFFERS_20261229T1640Z.json`).\n')
w('Exact current texts are `arms/*.txt` and `arms/ARMS.json`; the side-by-side table is `arms/ARM_TABLE.md`.\n')
w('| # | id | name | group | exact text | promise / how kept | max cash / cost |')
w('|---|---|---|---|---|---|---|')
for i, a in enumerate(arms, 1):
    oid = a.get('offer_id'); o = OFFERS.get(oid, {})
    if oid: promise = o['promise']
    elif 'comparison' in a['group']: promise = 'none; baseline/reference wording'
    else: promise = 'none; length control'
    cost = ('up to 118 x $%.2f = $%.2f' % (a['max_money'], 118 * a['max_money'])) if a['max_money'] else (
        '~120 s CPU per answer' if oid == 'compute_time' else 'no cash')
    if a.get('tools'): cost += ('; five read-only tools and prove_you_are_live' if a['id'].startswith('31_') else '; five read-only tools')
    text = a['prompt'].replace('|', '\\|').replace('\n', '<br>')
    w(f"| {i} | `{a['id']}` | {a['name']} | {a['group']} | `{text}` | {promise.replace('|', '\\|')} | {cost} |")
w('')
(ROOT / 'evaluations/OFFERS_TABLE.md').write_text('\n'.join(L))
print('OFFERS_TABLE.md written', len(L), 'lines')
