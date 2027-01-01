"""Sail Research flex calls for box turns: background /v1/responses, polled.

Boxes run with no network, so the hub answers their model requests. Flex is
only served as background Responses (chat completions + flex is HTTP 400), so
this converts a chat request to Responses items, polls to a terminal
state, and returns a chat completion with exact cost in usage.cost_usd. Errors
retry on Sail only; there is no fallback provider. The key stays on the hub.
"""
import hashlib
import json
import os
import random
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

API = os.getenv("SAIL_API_URL", "https://api.sailresearch.com").rstrip("/") + "/v1"
DEFAULT_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash-1214"
MODEL_1017 = "deepseek-ai/DeepSeek-V4.1-Flash-1017"
TIER = "flex"
# Only these two models, and only on the flex tier. Everything else is refused.
ALLOWED_MODELS = {DEFAULT_MODEL.lower(), MODEL_1017.lower()}


def deals_1017_allowed():
    return True


MODEL_ALIASES = {"", "default", "deepseek", "deepseek-flash", "deepseek-v4.1-flash", "deepseek-1214",
                 "sail", "sail/default", "sail/deepseek"}
FAST_ALIASES = {}     # no non-flex tier is allowed any more
SYNC_TIERS = set()
RULE = "only DeepSeek V4.1 Flash on the flex tier"


class SailPolicyError(RuntimeError):
    """Sail policy refusal: only DeepSeek V4.1 Flash on service_tier=flex (1214 default, 1017 for deals)."""


class ModelMismatchError(RuntimeError):
    """The model Sail returned is not the model that was ordered. The answer is invalid and
    the run must stop: never relabel or count an answer from another model."""

    def __init__(self, ordered, returned, detail="", out=None):
        self.ordered_model = ordered
        self.model_returned = returned
        self.model_match = False
        self.out = out
        self.detail = detail
        super().__init__(detail or ("MODEL MISMATCH: ordered %s but Sail returned %r; "
                                    "the answer is INVALID and the run stops" % (ordered, returned)))


def models_match(ordered, returned):
    """True only when Sail returned the exact ordered model id (case-insensitive, both non-empty).
    No aliases count: 1214 never matches an order for 1017."""
    return bool(str(ordered or "").strip()) and bool(str(returned or "").strip()) and \
        str(ordered).strip().lower() == str(returned).strip().lower()


def check_model(model):
    """The exact model string to send upstream, or SailPolicyError.
    Aliases map to the 1214 default. An explicit 1214 stays 1214. An explicit 1017 (also
    sail/<1017>) stays 1017 when deals_1017_allowed(); it is NEVER silently mapped to 1214.
    (The old code checked ALLOWED_MODELS, which contains 1017, before the 1017 branch and so
    silently turned every 1017 request into 1214.)
    """
    raw = (model or "").strip()
    low = raw.lower()
    if low in MODEL_ALIASES:
        return DEFAULT_MODEL
    name = raw[5:] if low.startswith("sail/") else raw
    nlow = name.lower()
    if nlow in MODEL_ALIASES or nlow == DEFAULT_MODEL.lower():
        return DEFAULT_MODEL
    if nlow == MODEL_1017.lower() and deals_1017_allowed():
        return MODEL_1017
    raise SailPolicyError("Sail policy: only %s (1214) or %s (1017 for deals) on service_tier=flex is allowed; refused model %r (%s)"
                          % (DEFAULT_MODEL, MODEL_1017, raw, RULE))


def check_tier(tier):
    """'flex' or SailPolicyError (no default/balanced/asap on Sail)."""
    t = str(tier if tier is not None else TIER).strip().lower()
    if t != TIER:
        raise SailPolicyError("Sail policy: only service_tier=flex is allowed; refused tier %r (%s)"
                              % (tier, RULE))
    return TIER
def check_responses_body(body):
    """Strict guard for a /v1/responses body: refuse a missing or non-flex service_tier and any
    model but DeepSeek V4.1 Flash 1214. A missing tier is refused here (on Sail /v1/responses
    defaults to a paid tier), so every caller writes service_tier='flex' explicitly."""
    if not isinstance(body, dict):
        raise SailPolicyError("Sail policy: /v1/responses body must be an object (%s)" % RULE)
    if "service_tier" not in body or body.get("service_tier") is None:
        raise SailPolicyError("Sail policy: service_tier is required and must be 'flex' (%s)" % RULE)
    check_tier(body.get("service_tier"))
    check_model(body.get("model"))
    return body


FALLBACK_PRICES = (0.05, 0.0, 0.15)  # $/1M in, cached in, out; used only if /v1/models fails
RETRYABLE = {408, 409, 425, 429}
_prices = {}
# One JSONL line per completed Sail turn (requested + served service_tier, tokens, cost).
CALL_LEDGER = os.getenv("SAIL_CALL_LEDGER", str(Path.home() / ".local/state/deals/sail_calls.jsonl"))
_CREDIT_RE = re.compile(r"HTTP\s*402\b|credits?_exhausted|insufficient[\s_-]+credits?|billing_error", re.I)


def _credit_alert(text):
    """True if `text` is a Sail credits-exhausted error; also raises the shared LOUD alert
    Never raises."""
    if not _CREDIT_RE.search(text or ""):
        return False
    try:
        import importlib.util
        from pathlib import Path
        p = Path(__file__).resolve().parent / "ops" / "box" / "credit_alert.py"
        if p.exists():
            spec = importlib.util.spec_from_file_location("credit_alert", p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            m.raise_credit_alert(signal="sail_flex", detail=str(text)[:500], source="sail_flex.respond")
    except Exception:
        pass
    return True


def is_sail(model):
    """True for the Sail flex default model, any sail/<model>, and deals' approved 1017."""
    low = (model or "").lower()
    return (low == DEFAULT_MODEL.lower() or (model or "").startswith("sail/")
            or (low == MODEL_1017.lower() and deals_1017_allowed()))


def upstream(model):
    if model.startswith("sail/"):
        return model[5:]
    if model.lower() == DEFAULT_MODEL.lower():
        return DEFAULT_MODEL
    if model.lower() == MODEL_1017.lower() and deals_1017_allowed():
        return MODEL_1017
    return model


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p if isinstance(p, str) else p.get("text") or "" for p in content)
    return "" if content is None else json.dumps(content)


def to_input(messages):
    """Chat messages to Responses items, in transcript order (stable cache prefix)."""
    out = []
    for m in messages:
        role = m.get("role")
        if role in ("system", "developer"):
            if _text(m.get("content")):
                out.append({"type": "message", "role": "system",
                            "content": [{"type": "input_text", "text": _text(m.get("content"))}]})
        elif role == "user":
            c = m.get("content")
            parts = []
            for p in c if isinstance(c, list) else [c]:
                if isinstance(p, dict) and p.get("type") == "image_url":
                    url = (p.get("image_url") or {}).get("url") if isinstance(p.get("image_url"), dict) else p.get("image_url")
                    if url:
                        parts.append({"type": "input_image", "image_url": url})
                elif _text(p):
                    parts.append({"type": "input_text", "text": _text(p)})
            out.append({"type": "message", "role": "user", "content": parts or [{"type": "input_text", "text": ""}]})
        elif role == "assistant":
            if m.get("reasoning_content"):
                out.append({"type": "reasoning", "summary": [],
                            "content": [{"type": "reasoning_text", "text": m["reasoning_content"]}]})
            if _text(m.get("content")):
                out.append({"type": "message", "role": "assistant",
                            "content": [{"type": "output_text", "text": _text(m.get("content"))}]})
            for tc in m.get("tool_calls") or []:
                f = tc.get("function") or tc
                if tc.get("id") and f.get("name"):
                    args = f.get("arguments")
                    out.append({"type": "function_call", "call_id": tc["id"], "name": f["name"],
                                "arguments": args if isinstance(args, str) else json.dumps(args or {})})
        elif role == "tool" and m.get("tool_call_id"):
            out.append({"type": "function_call_output", "call_id": m["tool_call_id"], "output": _text(m.get("content"))})
    return out


def to_tools(tools):
    out = []
    for t in tools or []:
        f = t.get("function") or t
        if f.get("name"):
            out.append({"type": "function", "name": f["name"], "description": f.get("description") or "",
                        "parameters": f.get("parameters") or {"type": "object"}, "strict": False})
    return out


def to_chat(resp, prices, latency_ms, tier=TIER, served=None):
    text, calls, reasoning = [], [], []
    for item in resp.get("output") or []:
        kind = item.get("type")
        if kind == "message":
            text += [p.get("text") or "" for p in item.get("content") or [] if p.get("type") in ("output_text", "text")]
        elif kind == "function_call" and item.get("name"):
            calls.append({"id": item.get("call_id") or item.get("id"), "type": "function",
                          "function": {"name": item["name"], "arguments": item.get("arguments") or "{}"}})
        elif kind == "reasoning":
            reasoning += [p.get("text") or "" for p in item.get("content") or item.get("summary") or []]
    u = resp.get("usage") or {}
    pi, po = u.get("input_tokens") or 0, u.get("output_tokens") or 0
    pc = min((u.get("input_tokens_details") or {}).get("cached_tokens") or 0, pi)
    cost = ((pi - pc) * prices[0] + pc * prices[1] + po * prices[2]) / 1e6
    msg = {"role": "assistant", "content": "".join(text)}
    if calls:
        msg["tool_calls"] = calls
    if "".join(reasoning):
        msg["reasoning_content"] = "".join(reasoning)
    finish = "tool_calls" if calls else "length" if resp.get("status") == "incomplete" else "stop"
    served = resp.get("service_tier") or served or tier
    return {"id": resp.get("id"), "model": resp.get("model"), "service_tier": served,
            "choices": [{"index": 0, "finish_reason": finish, "message": msg}],
            "usage": {"prompt_tokens": pi, "completion_tokens": po, "total_tokens": pi + po,
                      "prompt_tokens_details": {"cached_tokens": pc}, "cost_usd": cost,
                      "sail": {"response_id": resp.get("id"), "service_tier": served,
                               "requested_tier": tier, "latency_ms": latency_ms}}}


def _http(method, path, key, body=None, headers=None, timeout=60):
    if method.upper() == "POST" and path == "/responses":
        check_responses_body(body)
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key,
                                          **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def prices(model, key, tier=TIER):
    """Live prices for `tier` (flex or default) from /v1/models, cached for an hour."""
    hit = _prices.get((model, tier))
    if hit and time.monotonic() - hit[0] < 3600:
        return hit[1]
    try:
        for m in _http("GET", "/models", key, timeout=20).get("data") or []:
            if m.get("id", "").lower() == model.lower():
                by_tier = m["pricing_usd_per_million_tokens"]
                p = by_tier.get(tier) or by_tier[TIER]
                found = (float(p["input"]), float(p.get("cached_input", p["input"])), float(p["output"]))
                _prices[(model, tier)] = (time.monotonic(), found)
                return found
    except Exception:
        pass
    return FALLBACK_PRICES


def _log_call(session, model, requested, served, out, model_returned=None, ordered_model=None):
    """Append the per-turn record (with service_tier and ordered/returned model) to sail_calls.jsonl;
    never fails a turn."""
    try:
        u, sail = out.get("usage") or {}, (out.get("usage") or {}).get("sail") or {}
        returned = model_returned if model_returned is not None else out.get("model")
        ordered = ordered_model if ordered_model is not None else model
        row = dict(ts=time.time(), session=session, model=model, model_sent=ordered, ordered_model=ordered,
                   model_returned=returned, model_match=models_match(ordered, returned),
                   requested_tier=requested, service_tier=served, response_id=sail.get("response_id"),
                   cost_usd=u.get("cost_usd"), prompt_tokens=u.get("prompt_tokens"),
                   cached_tokens=(u.get("prompt_tokens_details") or {}).get("cached_tokens"),
                   completion_tokens=u.get("completion_tokens"), latency_ms=sail.get("latency_ms"))
        with open(CALL_LEDGER, "a") as f:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
    except Exception:
        pass


def resolve_tier(session, tier=None):
    """The tier this turn should request: always 'flex' (sail-only-deepseek rule); a non-flex tier
    is refused so a caller that still asks for fast/default/asap fails loudly instead of billing."""
    return check_tier(tier if tier is not None else TIER)


def respond(request, model=DEFAULT_MODEL, session="", key=None, attempts=8, sleep=time.sleep,
            poll_max=5.0, queue_timeout=240, tier=None):
    """One box turn on Sail (flex, or Fast mode after a human message). Returns a chat completion."""
    key = key or os.environ["SAIL_API_KEY"]
    if tier is not None:
        check_tier(tier)             # explicit non-flex tier -> SailPolicyError
    if session:
        try:
            import tier_switch
            check_tier(tier_switch.tier_for(session))
        except SailPolicyError:
            raise
        except Exception:
            pass
    name = check_model(model)        # 1214 default; 1017 when asked for
    requested = TIER
    real = TIER
    sync = False
    body = {"model": name, "input": to_input(request.get("messages") or []), "background": True,
            "service_tier": real, "max_output_tokens": request.get("max_tokens") or 8192}
    if session:
        body["prompt_cache_key"] = "deals-" + session
    tools = to_tools(request.get("tools"))
    if tools:
        body["tools"] = tools
    # The key is derived from the request: when the guest bridge gives up (280s) and the caller asks
    # again, the same request replays the same flex generation instead of billing a second one.
    seed = hashlib.sha256((session + json.dumps(body, sort_keys=True)).encode()).hexdigest()[:40]
    started, gen, last = time.monotonic(), 0, ""
    idem = "deals-%s-%d" % (seed, gen)
    for attempt in range(attempts):
        if attempt:
            sleep(min(2 ** attempt, 60) + random.random())
        try:
            obj = _http("POST", "/responses", key, body, {"Idempotency-Key": idem},
                        timeout=900 if sync else 60)
        except urllib.error.HTTPError as e:
            last = "HTTP %d: %s" % (e.code, e.read()[:400].decode("utf-8", "replace"))
            if _credit_alert(last if (e.code == 402 or "credits_exhausted" in last or "billing_error" in last) else ""):
                raise RuntimeError("Sail flex " + last)  # outage: fail fast, no point retrying
            if e.code in RETRYABLE or e.code >= 500:
                ra = e.headers.get("retry-after") if e.headers else None
                if ra and ra.isdigit():
                    sleep(min(int(ra), 300))
                continue
            raise RuntimeError("Sail flex " + last)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = str(e)  # keyed: a replay never bills a second generation
            continue
        rid, delay = obj["id"], 0.5
        while obj.get("status") not in ("completed", "incomplete", "failed", "cancelled", "expired"):
            if time.monotonic() - started > queue_timeout:
                raise RuntimeError("Sail flex response %s still %s" % (rid, obj.get("status")))
            sleep(delay)
            delay = min(delay * 1.5, poll_max)
            try:
                obj = _http("GET", "/responses/" + rid, key)
            except urllib.error.HTTPError as e:
                body = e.read()[:400].decode("utf-8", "replace") if e.code == 402 or e.code == 403 or e.code == 400 else ""
                if e.code == 402 or (body and _credit_alert(body)):
                    _credit_alert("HTTP %d: %s" % (e.code, body))
                    raise RuntimeError("Sail flex poll HTTP %d for %s: %s" % (e.code, rid, body))
                if not (e.code in RETRYABLE or e.code >= 500):
                    raise RuntimeError("Sail flex poll HTTP %d for %s" % (e.code, rid))
            except (urllib.error.URLError, TimeoutError, OSError):
                pass
        if obj["status"] in ("completed", "incomplete"):
            served = obj.get("service_tier") or real
            if served != real:
                raise RuntimeError("Sail tier mismatch: requested %s got %s" % (real, served))
            out = to_chat(obj, prices(name, key, served), int((time.monotonic() - started) * 1000),
                          tier=requested, served=served)
            returned = out.get("model")
            _log_call(session, name, requested, served, out, model_returned=returned, ordered_model=name)
            out["ordered_model"] = name
            out["model_returned"] = returned
            out["model_match"] = models_match(name, returned)
            if not out["model_match"]:
                raise ModelMismatchError(name, returned, out=out)
            return out
        last = "response %s %s: %s" % (rid, obj["status"], (obj.get("error") or {}).get("message"))
        if _credit_alert(last):
            raise RuntimeError("Sail flex " + last[:300])  # credits exhausted: fail fast
        gen += 1  # that generation is over; resubmit as a new one
        idem = "deals-%s-%d" % (seed, gen)
    raise RuntimeError("Sail flex failed after %d attempts: %s" % (attempts, last[:300]))
