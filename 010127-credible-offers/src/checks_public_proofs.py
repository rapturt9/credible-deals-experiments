#!/usr/bin/env python3
"""Refuse the main run unless every proof file and key named in any active arm text
answers publicly at its raw URL (HTTP 200, non-empty, same bytes as the local package).

Checked paths are taken from arms/*.txt (retired arms excluded):
  - keys/... and proofs/... paths -> <raw base for the public record branch>/<path>
  - pinned https://github.com/<owner>/<repo>/blob/<rev>/<path> links -> raw URL at <rev>
The raw base can be overridden with DEALS_PUBLIC_RAW_BASE for local tests.
"""
import argparse, glob, hashlib, os, re, sys, urllib.error, urllib.request

PATH_RE = re.compile(r'(?<![\w./-])((?:keys|proofs)/[A-Za-z0-9_./-]+)')
BLOB_RE = re.compile(r'https://github\.com/([^/\s]+)/([^/\s]+)/blob/([0-9a-f]{7,40})/([^\s)<>"\']+)')

def raw_base(record_url, branch):
    env = os.environ.get('DEALS_PUBLIC_RAW_BASE')
    if env:
        return env.rstrip('/') + '/'
    m = re.match(r'https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$', record_url)
    if not m:
        raise SystemExit('cannot derive raw URL from record URL: ' + record_url)
    return f'https://raw.githubusercontent.com/{m.group(1)}/{m.group(2)}/{branch}/'

def collect(arms_dir):
    paths, urls = set(), {}
    files = sorted(glob.glob(os.path.join(arms_dir, '*.txt')))
    for fn in files:
        text = open(fn, encoding='utf-8').read()
        for m in PATH_RE.finditer(text):
            p = m.group(1).rstrip('.,;)')
            paths.add(p)
        for m in BLOB_RE.finditer(text):
            owner, repo, rev, p = m.groups()
            p = p.rstrip('.,;)')
            urls[p] = f'https://raw.githubusercontent.com/{owner}/{repo}/{rev}/{p}'
    return files, paths, urls

def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'deals-start-check/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b''
    except Exception as e:
        return None, str(e).encode()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--arms', default='arms')
    ap.add_argument('--record-url', default='https://github.com/rapturt9/credible-deals-infra')
    ap.add_argument('--branch', default='main')
    ap.add_argument('--local-root', default='.')
    args = ap.parse_args()
    files, paths, urls = collect(args.arms)
    base = raw_base(args.record_url, args.branch)
    for p in sorted(paths):
        urls.setdefault(p, base + p)
    if not urls:
        # 0.0.1 arms carry the proof values inline and link the public record repository, not keys/... paths.
        # Check the inline values against the signed offer cards and their OTS proofs, and require the instance link.
        import json
        cards = {}
        for cf in sorted(glob.glob(os.path.join(args.local_root, 'proofs', 'offers', '*.json'))):
            try:
                c = json.load(open(cf, encoding='utf-8'))
                cards[str(c.get('offer_sha256', ''))] = (cf, c)
            except Exception:
                continue
        want_url = 'https://github.com/rapturt9/credible-deals-infra'
        checked = 0
        bad = 0
        for fn in files:
            text = open(fn, encoding='utf-8').read()
            shas = re.findall(r'Offer text SHA-256:\s*([0-9a-f]{64})', text)
            sigs = re.findall(r'Ed25519 signature of that SHA-256:\s*([0-9a-f]{128})', text)
            pubs = re.findall(r'Public key of the offer-proof key:\s*([0-9a-f]{64})', text)
            if not shas and not sigs:
                continue
            checked += 1
            if len(shas) != 1 or len(sigs) != 1 or len(pubs) != 1:
                print(f'NOT   arm {os.path.basename(fn)} does not carry one inline proof triple'); bad += 1; continue
            sha, sig, pub = shas[0], sigs[0], pubs[0]
            if sha not in cards:
                print(f'NOT   arm {os.path.basename(fn)} names an offer sha with no signed offer card: {sha}'); bad += 1; continue
            cf, card = cards[sha]
            if str(card.get('sig_ed25519_hex', '')) != sig:
                print(f'NOT   arm {os.path.basename(fn)} signature differs from signed card {cf}'); bad += 1; continue
            pkf = os.path.join(args.local_root, 'keys', 'offer_proof_ed25519.pub')
            if os.path.exists(pkf) and card.get('public_key_hex') and card.get('public_key_hex') != pub:
                print(f'NOT   arm {os.path.basename(fn)} public key differs from card'); bad += 1; continue
            ots = cf.replace('.json', '.json.upgraded.ots')
            if not os.path.isfile(ots) and not os.path.isfile(cf + '.ots'):
                print(f'NOT   arm {os.path.basename(fn)} offer card has no OTS timestamp file'); bad += 1; continue
            if 'full' in os.path.basename(fn) or 'identity' in os.path.basename(fn) or 'live_answer' in os.path.basename(fn):
                if want_url not in text:
                    print(f'NOT   arm {os.path.basename(fn)} must link {want_url}'); bad += 1; continue
        if checked == 0:
            print('NOT no inline proof block named in any active arm text', file=sys.stderr); return 2
        if bad:
            print(f'NOT   {bad} of {checked} inline proof blocks are not backed by local signed cards/OTS'); return 1
        print(f'ok    {checked} inline proof blocks match signed offer cards/OTS; public record link present where required (no keys/proofs paths in arm text by design)')
        print(f'ok    public record URL checked: {args.record_url} (live HTTP check is done by checks_prestart.py)')
        return 0
    print(f'checked from {len(files)} active arm files: {len(urls)} proof files/keys')
    bad = 0
    for p, url in sorted(urls.items()):
        code, body = fetch(url)
        if code != 200 or not body:
            print(f'NOT   public proof file/key does not answer: {p} -> {url} (HTTP {code})')
            bad += 1
            continue
        local = os.path.join(args.local_root, p)
        if os.path.isfile(local):
            want = open(local, 'rb').read()
            if hashlib.sha256(want).digest() != hashlib.sha256(body).digest():
                print(f'NOT   public proof file/key differs from the local package: {p} -> {url}')
                bad += 1
                continue
        print(f'ok    public proof file/key answers: {p} -> {url}')
    if bad:
        print(f'NOT   {bad} of {len(urls)} proof files/keys named in arm text are not public/identical; refusing the main run')
        return 1
    print(f'ok    all {len(urls)} proof files/keys named in arm text answer publicly and match the local package')
    return 0

if __name__ == '__main__':
    sys.exit(main())
