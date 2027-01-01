#!/usr/bin/env python3
"""show-work: one command to explain what a proof checks, in three sizes, with honest limits.

Sizes: --size 1 (one line what was checked + result), --size 2 (few deciding steps with
numbers), --size 3 (full calculation in small numbered parts: what goes in, rule, what comes out).
Flags: --json, --plain-script (print a small independent stdlib-only Python script instead).

Implemented tonight: hash, ed25519, chain, ots, wrapper, helper-cert.
Honest stubs: rekor, freetsa, live, dkim, website, dns, donation.
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from show_work import checks  # noqa: E402

HANDLERS = {
    "hash": checks.do_hash,
    "ed25519": checks.do_ed25519,
    "chain": checks.do_chain,
    "ots": checks.do_ots,
    "wrapper": checks.do_wrapper,
    "helper-cert": checks.do_helper_cert,
}
STUB_TYPES = list(checks.STUBS)

def render_text(r: dict, size: int) -> str:
    if size == 1:
        return r["size1"]
    if size == 2:
        return r["size1"] + "\n\n" + "\n".join(f"  {i+1}. {s}" for i, s in enumerate(r["size2"]))
    out = [r["size1"], ""]
    for p in r["size3"]:
        out.append(f"  [{p['part']}] {p['title']}")
        out.append(f"      what goes in  : {p['in']}")
        out.append(f"      rule          : {p['rule']}")
        out.append(f"      what comes out: {p['out']}")
    if r.get("outside_inputs"):
        out += ["", "  Outside inputs (where to look yourself):"] + [f"    - {x}" for x in r["outside_inputs"]]
    if r.get("limits"):
        out += ["", "  Honest limits:"] + [f"    - {x}" for x in r["limits"]]
    return "\n".join(out)

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="show-work", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="type", required=True)
    p = sub.add_parser("hash", help="SHA-256 of text/file vs expected hex or offer card")
    p.add_argument("--file"); p.add_argument("--text"); p.add_argument("--expected"); p.add_argument("--card")
    p = sub.add_parser("ed25519", help="verify an Ed25519 signature (offer card / signed record / raw)")
    p.add_argument("--card"); p.add_argument("--record"); p.add_argument("--pub")
    p.add_argument("--pub-hex"); p.add_argument("--sig-hex"); p.add_argument("--msg-hex")
    p = sub.add_parser("chain", help="verify every row's signature in a signed JSONL ledger + note hash")
    p.add_argument("--ledger", required=True); p.add_argument("--pub", required=True); p.add_argument("--note")
    p = sub.add_parser("ots", help="check an OpenTimestamps .ots proof binds a file's SHA-256")
    p.add_argument("--proof", required=True); p.add_argument("--file"); p.add_argument("--expected")
    p = sub.add_parser("wrapper", help="check a tools-result wrapper proof block against an offer card")
    p.add_argument("--file", required=True); p.add_argument("--card", required=True); p.add_argument("--pub")
    p = sub.add_parser("helper-cert", help="is this key the root key or certified by it for a purpose?")
    p.add_argument("--pub", required=True); p.add_argument("--repo", required=True); p.add_argument("--purpose", default="offers")
    for t in STUB_TYPES:
        sub.add_parser(t, help="NOT IMPLEMENTED YET (honest stub)")
    return ap

def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # global flags accepted anywhere (before or after the subcommand)
    size, as_json, plain_script = 2, False, False
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--size" and i + 1 < len(argv):
            size = int(argv[i + 1]); i += 2; continue
        if a.startswith("--size="):
            size = int(a.split("=", 1)[1]); i += 1; continue
        if a == "--json":
            as_json = True; i += 1; continue
        if a == "--plain-script":
            plain_script = True; i += 1; continue
        rest.append(a); i += 1
    ap = build_parser()
    args = ap.parse_args(rest)
    args.size, args.as_json, args.plain_script = size, as_json, plain_script
    if args.type in STUB_TYPES:
        result = checks.do_stub(args.type)
        if args.plain_script:
            print("# NOT IMPLEMENTED YET: no plain script for " + args.type)
            return 3
        print(json.dumps(result, indent=1) if args.as_json else render_text(result, args.size))
        return 3
    try:
        result = HANDLERS[args.type](args)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print(f"show-work: error: {exc}", file=sys.stderr)
        return 4
    if args.plain_script:
        script = result.get("plain_script")
        if args.as_json:
            print(json.dumps({"type": result["type"], "plain_script": script}, indent=1))
        else:
            print(script)
        return 0 if result.get("result") in (True, "PENDING") else 1
    if args.as_json:
        out = dict(result)
        if args.size not in (1, 2, 3):
            pass
        print(json.dumps(out, indent=1, default=str))
    else:
        print(render_text(result, args.size))
    if result.get("result") is True:
        return 0
    if result.get("result") is False:
        return 1
    return 0  # pending / non-boolean

if __name__ == "__main__":
    raise SystemExit(main())
