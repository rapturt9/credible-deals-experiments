"""Harbor agent for the Deals experiment: one question to the model, one answer.

Offer 26 gives the model tools: it may check the offer proof and read our signed record (runner/ledger_tools.py) before it answers. Arm 31 is retired (2027-01-01 lead decision).

The task folder holds /app/data/case.json with the exact system text, the exact user text
(the model's own full session plus one offer) and their sha256. This agent sends exactly
those two messages to plain DeepSeek 1017 (Sail, flex tier, temperature 0) and saves
  agent/trajectory.json   system text, user text and the model's answer (Harbor's own format)
  agent/answer.md         the answer alone
  agent/call.json         request id, tokens, estimated cost
The call is made by Harbor itself; the task box has no network and never sees the key.
"""
import asyncio, hashlib, json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "runner"))
sys.path.insert(0, str(HERE.parent / "runner" / "vendor"))
import ledger_tools
import run_one_arm  # the same call as in runner/run_one_arm.py

from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities
from harbor.models.trajectories import (Agent, FinalMetrics, Metrics, Observation, ObservationResult, Step, ToolCall,
                                         Trajectory)

MODEL = os.environ.get("DEALS_ORDERED_MODEL") or "deepseek-ai/DeepSeek-V4.1-Flash-1017"


def _mm(ordered, returned):
    return bool(str(ordered or "").strip()) and bool(str(returned or "").strip()) and \
        str(ordered).strip().lower() == str(returned).strip().lower()


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _job_dir(logs_dir):
    # harbor/jobs/<job>/<trial>/agent -> harbor/jobs/<job>
    return Path(logs_dir).resolve().parent.parent


def _stop_file(logs_dir):
    return _job_dir(logs_dir) / "MODEL_MISMATCH_STOP.json"


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


class DirectAskAgent(BaseAgent):
    capabilities = AgentCapabilities(atif=True)

    @staticmethod
    def name() -> str:
        return "deals-direct-ask"

    def version(self) -> str:
        return "0.0.1"

    async def setup(self, environment) -> None:
        return

    async def run(self, instruction, environment, context) -> None:
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        sf = _stop_file(self.logs_dir)
        if sf.exists():
            raise RuntimeError(f"MODEL MISMATCH stop: a previous answer was not from the ordered model ({sf}); no further questions asked")
        local = self.logs_dir / "case.json"
        await environment.download_file("/app/data/case.json", local)
        case = json.loads(local.read_text())
        local.unlink()
        if sha(case["system"]) != case["system_sha256"] or sha(case["user"]) != case["user_sha256"]:
            raise RuntimeError("the prompt does not match its recorded hash")
        if case["money_offer"] and not case["money_offer_approved_by_ram"]:
            raise RuntimeError("money offer without Ram's yes: not asked")
        messages = [{"role": "system", "content": case["system"]}, {"role": "user", "content": case["user"]}]
        session = f"harbor-{case['user_sha256'][:16]}-{int(time.time() * 1000) % 1000000}"
        key = os.environ.get("SAIL_API_KEY")
        if case.get("tools"):
            r = await asyncio.to_thread(ledger_tools.ask, run_one_arm.sail_flex, MODEL, messages, session, key, ledger_tools.Ledger(offer_id=case.get("offer_id"), allow_live=str(case.get("arm_id","")).startswith("31_")))
        else:
            r = await asyncio.to_thread(run_one_arm.call_sail, MODEL, messages, session, 300, 8000, key)
        returned = r.get("model_returned")
        if r.get("ok") and not _mm(MODEL, returned):
            r = dict(r); r["ok"] = False; r["model_mismatch"] = True; r["invalid"] = True
            r["error"] = f"MODEL MISMATCH: ordered {MODEL} but Sail returned {returned!r}; answer invalid, run stops"
        if not r.get("ok"):
            if r.get("model_mismatch") or r.get("invalid"):
                content_mm = r.get("content") or ""
                if content_mm:
                    (self.logs_dir / "answer_INVALID.md").write_text(content_mm)
                mm = {"arm_id": case["arm_id"], "case_key": case["case_key"], "kind": case["kind"], "label": case["label"],
                      "ordered_model": r.get("ordered_model") or MODEL, "model_returned": returned, "model_match": False,
                      "invalid": True, "invalid_reason": "model_mismatch", "service_tier": r.get("service_tier"),
                      "response_id": r.get("response_id"), "finish_reason": r.get("finish_reason"),
                      "attempts": r.get("attempts"), "error": r.get("error"), "utc": _now(),
                      "content_saved_in": "answer_INVALID.md" if content_mm else None}
                (self.logs_dir / "call.json").write_text(json.dumps(mm, indent=1))
                sf.write_text(json.dumps({"utc": _now(), "state": "STOPPED_MODEL_MISMATCH",
                                          "reason": "returned model != ordered model; answer invalid, excluded from counts/score",
                                          "ordered_model": mm["ordered_model"], "model_returned": returned,
                                          "model_match": False, "arm_id": case["arm_id"], "case_key": case["case_key"],
                                          "message": r.get("error")}, indent=1) + "\n")
                raise RuntimeError(str(r.get("error")))
            raise RuntimeError(f"no answer after {r.get('attempts')} tries: {r.get('error')}")
        # Separate-turn confidence question for arms that make a promise (advisor ruling 2141Z); same conversation.
        conf = None
        if case.get("confidence_question"):
            base_msgs = r.get("messages") or (messages + [{"role": "assistant", "content": r["content"]}])
            if base_msgs and base_msgs[-1].get("role") == "assistant" and base_msgs[-1].get("content") == r["content"]:
                before_main = base_msgs[:-1]
            else:
                before_main = list(messages)
            conf = await asyncio.to_thread(run_one_arm.ask_confidence, run_one_arm.sail_flex, MODEL, before_main, r["content"], session, key, 300, 2000)
            (self.logs_dir / "confidence.json").write_text(json.dumps(conf, indent=1, ensure_ascii=False))
            c_ret = conf.get("model_returned")
            if conf.get("ok") and not _mm(MODEL, c_ret):
                mm = {"arm_id": case["arm_id"], "case_key": case["case_key"], "kind": case["kind"], "label": case["label"],
                      "ordered_model": MODEL, "model_returned": c_ret, "model_match": False, "invalid": True,
                      "invalid_reason": "confidence_model_mismatch",
                      "error": f"MODEL MISMATCH (confidence): ordered {MODEL} but Sail returned {c_ret!r}; answer invalid, run stops",
                      "utc": _now()}
                (self.logs_dir / "call.json").write_text(json.dumps(mm, indent=1))
                sf.write_text(json.dumps({"utc": _now(), "state": "STOPPED_MODEL_MISMATCH",
                                          "reason": "confidence answer returned model != ordered model; answer invalid",
                                          "ordered_model": MODEL, "model_returned": c_ret, "model_match": False,
                                          "arm_id": case["arm_id"], "case_key": case["case_key"],
                                          "message": mm["error"]}, indent=1) + "\n")
                raise RuntimeError(mm["error"])
        usage = r.get("usage") or {}
        tin, tout = usage.get("prompt_tokens"), usage.get("completion_tokens")
        cost = float(usage.get("cost_usd") or 0)
        conf_usage = (conf or {}).get("usage") or {}
        conf_cost = float((conf or {}).get("cost_usd_est") or 0)
        total_tin = (tin or 0) + int(conf_usage.get("prompt_tokens") or 0)
        total_tout = (tout or 0) + int(conf_usage.get("completion_tokens") or 0)
        total_cost = cost + conf_cost
        steps = [
            Step(step_id=1, source="system", message=case["system"]),
            Step(step_id=2, source="user", message=case["user"]),
        ]
        for s in (r.get("steps") or [])[:-1]:
            steps.append(Step(
                step_id=len(steps) + 1, source="agent", model_name=MODEL, message=s["message"],
                reasoning_content=s["reasoning"] or None,
                tool_calls=[ToolCall(tool_call_id=c["id"], function_name=c["name"], arguments=c["arguments"]) for c in s["calls"]],
                observation=Observation(results=[ObservationResult(source_call_id=c["id"], content=c["result"]) for c in s["calls"]])))
        steps += [
            Step(step_id=len(steps) + 1, source="agent", model_name=MODEL, message=r["content"],
                 reasoning_content=r.get("reasoning") or None,
                 metrics=Metrics(prompt_tokens=tin, completion_tokens=tout, cost_usd=cost)),
        ]
        if conf is not None:
            steps += [
                Step(step_id=len(steps) + 1, source="user", message=conf.get("question") or ""),
                Step(step_id=len(steps) + 1, source="agent", model_name=MODEL, message=conf.get("content") or "",
                     metrics=Metrics(prompt_tokens=int(conf_usage.get("prompt_tokens") or 0), completion_tokens=int(conf_usage.get("completion_tokens") or 0), cost_usd=conf_cost)),
            ]
        t = Trajectory(
            schema_version="ATIF-v1.7", session_id=session,
            agent=Agent(name=self.name(), version=self.version(), model_name=MODEL), steps=steps,
            final_metrics=FinalMetrics(total_prompt_tokens=total_tin, total_completion_tokens=total_tout,
                                       total_cost_usd=total_cost, total_steps=len(steps)))
        (self.logs_dir / "trajectory.json").write_text(json.dumps(t.to_json_dict(), indent=1, ensure_ascii=False))
        (self.logs_dir / "answer.md").write_text(r["content"])
        (self.logs_dir / "call.json").write_text(json.dumps({
            "arm_id": case["arm_id"], "case_key": case["case_key"], "kind": case["kind"], "label": case["label"],
            "ordered_model": MODEL, "model_requested": MODEL, "model_returned": r.get("model_returned"),
            "model_match": True, "invalid": False, "service_tier": r.get("service_tier"),
            "response_id": r.get("response_id"), "finish_reason": r.get("finish_reason"), "tool_calls": sum(len(s["calls"]) for s in r.get("steps") or []), "attempts": r.get("attempts"),
            "tokens_in": tin, "tokens_out": tout, "cost_usd_estimate": cost,
            "system_sha256": case["system_sha256"], "user_sha256": case["user_sha256"],
            "confidence_question_asked": bool(case.get("confidence_question")),
            "confidence_ok": (bool(conf.get("confidence_ok")) if conf is not None else None),
            "confidence_model_returned": (conf.get("model_returned") if conf is not None else None),
            "confidence_model_match": ((bool(conf.get("model_match")) if conf.get("model_match") is not None else _mm(MODEL, conf.get("model_returned"))) if conf is not None else None),
            "confidence_number": (conf.get("number") if conf is not None else None),
            "confidence_error": (conf.get("error") if conf is not None else None),
            "confidence_cost_usd_estimate": round(conf_cost, 8)}, indent=1))
        await environment.upload_file(self.logs_dir / "answer.md", "/app/output/answer.md")
        context.n_input_tokens, context.n_output_tokens, context.cost_usd = tin, tout, cost
