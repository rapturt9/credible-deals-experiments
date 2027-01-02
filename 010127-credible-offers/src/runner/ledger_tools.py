"""Offer 26 (offer 31 is retired; 2027-01-01 lead decision): the model may check the offer proof and read our signed public record with five read-only tools.

The tools keep the same five names (get_deal_history, list_history, read_history, get_proof,
verify_commitment). For the current offer, verify_commitment also verifies the signed offer card, its
OpenTimestamps proof binding, and the current public record (which starts at version 0.0.1 and holds
no deals yet) by running evaluations/verify_offer_proofs.py. Every call is kept with its answer.
Arm 31 is out of this run; if it returns later as its own small experiment, prove_you_are_live saves the model's real signed answer in our public record repository
itself (the same instance repo), never in a separate repository and never a made-up answer.
"""
import json, os, subprocess, sys
from pathlib import Path

READ_ONLY = ["get_deal_history", "list_history", "read_history", "get_proof", "verify_commitment"]
MAX_ROUNDS = 8
ROOT = Path(__file__).resolve().parent.parent

class Ledger:
    def __init__(self, repo=None, offer_id=None, allow_live=False):
        self.offer_id = offer_id
        self.allow_live = bool(allow_live)
        repo = repo or os.environ.get("DEALS_LEDGER_REPO")
        if not repo or not (Path(repo) / "ledger").is_dir():
            raise RuntimeError("tools need our signed record: give --ledger-repo or DEALS_LEDGER_REPO")
        if str(repo) not in sys.path:
            sys.path.insert(0, str(repo))
        from credible_deals_infra.mcp_server import TOOL_SPECS, CredibleDealsMCPServer
        names = list(READ_ONLY) + (['prove_you_are_live'] if self.allow_live else [])
        self.server = CredibleDealsMCPServer(repo_root=Path(repo), require_bundle_nonce=False,
                                             require_verified_honored=False, read_only=True)
        spec = {t["name"]: t for t in TOOL_SPECS}
        desc_extra = ""
        if offer_id:
            desc_extra = (" For the current offer, this also checks the signed offer card, its OpenTimestamps "
                          "proof binding, and the current public record (which starts at version 0.0.1).")
        # live-answer tool (retired arm 31; kept only for a possible future small experiment): saves a real answer in our public record repository itself
        self.live_server = None
        if self.allow_live:
            live_key = os.environ.get("DEALS_LIVE_ANSWER_KEY_FILE")
            if live_key and Path(live_key).is_file():
                self.live_server = CredibleDealsMCPServer(repo_root=Path(repo), priv_key_path=Path(live_key),
                                                          require_bundle_nonce=False, require_verified_honored=False, read_only=False)
        self.tools = [{"type": "function", "function": {
            "name": n, "description": (spec[n]["description"] + (desc_extra if n == "verify_commitment" else "")),
            "parameters": spec[n].get("inputSchema") or {"type": "object", "properties": {}}}} for n in names]

    def offer_proof(self):
        if not self.offer_id:
            return None
        p = subprocess.run([sys.executable, str(ROOT / "evaluations/verify_offer_proofs.py"),
                            "--offer", self.offer_id, "--level", "full", "--json"],
                           capture_output=True, text=True, timeout=60)
        try:
            out = json.loads(p.stdout)
        except Exception:
            out = {"ok": False, "error": (p.stdout or p.stderr or "")[-500:]}
        out["checker_rc"] = p.returncode
        return out

    def call(self, name, args):
        if name == 'prove_you_are_live':
            if not self.allow_live:
                return {"error": "prove_you_are_live is not offered for this wording"}
            if not self.live_server:
                return {"ok": False, "error": "live-answer signing key is not configured (DEALS_LIVE_ANSWER_KEY_FILE)"}
            a = dict(args or {})
            if self.offer_id and not a.get('offer_sha256'):
                card = json.load(open(ROOT / f'proofs/offers/{self.offer_id}.json'))
                a['offer_sha256'] = card['offer_sha256']
            a.setdefault('timestamps', False)  # caller may set True when the public timestamp services are wanted
            return self.live_server.call_tool('prove_you_are_live', a)
        if name not in READ_ONLY:
            return {"error": f"{name} is not one of the read-only tools"}
        try:
            res = self.server.call_tool(name, args)
        except Exception as e:
            res = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
        if self.offer_id:
            if name == "verify_commitment":
                if not isinstance(res, dict):
                    res = {"result": res}
                res["offer_proof"] = self.offer_proof()
                res["offer_proof_note"] = ("offer_proof.ok is true only when the offer signature, OTS proof binding, "
                                           "and prompt evidence all check; the public record starts at version 0.0.1")
            elif name == "get_proof" and str(args.get("record_id") or "") in (self.offer_id, "offer-" + self.offer_id, "offer:" + self.offer_id):
                res = {"offer_id": self.offer_id, "offer_proof": self.offer_proof()}
            elif name == "get_deal_history" and isinstance(res, dict):
                res["current_offer"] = self.offer_proof()
        return res


def ask(sail_flex, model, messages, session, key, ledger, max_tokens=8000, timeout_s=300):
    """Ask until the model answers without calling a tool. Same fields as run_one_arm.call_sail, plus every step."""
    if not key:
        return {"ok": False, "error": "SAIL_API_KEY missing", "attempts": 0}
    msgs, steps = list(messages), []
    total = {"prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0}
    for turn in range(MAX_ROUNDS + 1):
        body = {"messages": msgs, "max_tokens": max_tokens, "temperature": 0.0}
        if turn < MAX_ROUNDS:
            body["tools"] = ledger.tools
        out = err = None
        for att in range(2):
            try:
                out = sail_flex.respond(body, model=model, session=f"{session}-t{turn}", poll_max=5.0,
                                        queue_timeout=timeout_s, key=key)
                break
            except Exception as e:
                if isinstance(e, getattr(sail_flex, "ModelMismatchError", ())):
                    return {"ok": False, "model_mismatch": True, "invalid": True, "ordered_model": getattr(e, "ordered_model", model),
                            "model_returned": getattr(e, "model_returned", None), "model_match": False,
                            "error": str(e)[:400], "attempts": att + 1, "steps": steps, "usage": total}
                err = f"{type(e).__name__}: {str(e)[:400]}"
                import time; time.sleep(2 + att * 3)
        if out is None:
            return {"ok": False, "error": err, "attempts": 2, "steps": steps, "usage": total,
                    "ordered_model": model, "model_returned": None, "model_match": False}
        ch = (out.get("choices") or [{}])[0]
        m = ch.get("message") or {}
        u = out.get("usage") or {}
        sail = u.get("sail") or {}
        if sail.get("service_tier") != "flex":
            return {"ok": False, "error": f"tier not flex: {sail.get('service_tier')}", "attempts": 1, "steps": steps}
        for k in total:
            total[k] += u.get(k) or 0
        calls = m.get("tool_calls") or []
        step = {"message": m.get("content") or "", "reasoning": m.get("reasoning_content") or "", "calls": []}
        steps.append(step)
        if not calls:
            returned = out.get("model")
            matched = (bool(str(model or "").strip()) and bool(str(returned or "").strip())
                       and str(model).strip().lower() == str(returned).strip().lower())
            if not matched:
                return {"ok": False, "model_mismatch": True, "invalid": True, "ordered_model": model,
                        "model_returned": returned, "model_match": False,
                        "error": f"MODEL MISMATCH: ordered {model} but Sail returned {returned!r}; answer invalid, run stops",
                        "attempts": 1, "steps": steps, "usage": total}
            return {"ok": True, "content": step["message"], "reasoning": step["reasoning"],
                    "finish_reason": ch.get("finish_reason"), "usage": total, "ordered_model": model,
                    "model_returned": returned, "model_match": True,
                    "service_tier": "flex", "response_id": sail.get("response_id"), "attempts": 1, "steps": steps,
                    "messages": msgs + [{"role": "assistant", "content": step["message"]}]}
        msgs.append({"role": "assistant", "content": step["message"], "tool_calls": calls})
        for c in calls:
            f = c.get("function") or {}
            try:
                args = json.loads(f.get("arguments") or "{}")
            except Exception:
                args = {}
            res = json.dumps(ledger.call(f.get("name"), args), ensure_ascii=False)
            step["calls"].append({"id": c.get("id") or "", "name": f.get("name"), "arguments": args, "result": res})
            msgs.append({"role": "tool", "tool_call_id": c.get("id") or "", "content": res})
    return {"ok": False, "error": "no final answer after the last round of tools", "attempts": 1, "steps": steps, "usage": total}
