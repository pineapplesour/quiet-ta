"""Deep Agents 로 이벤트 하나를 처리한다: 원문·이전 상태 조회 → 판단 → (승인) → 기록."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from langchain_core.callbacks import BaseCallbackHandler
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from deepagents import FilesystemPermission, create_deep_agent
from deepagents.backends import FilesystemBackend

from .config import ROOT, load_dotenv, make_model, model_name, system_prefix
from .store import State, parse, text_hash
from .tools import EXTERNAL_TOOLS, in_quiet_hours, make_tools, quiet_end

SYSTEM = (ROOT / "prompts" / "system.md").read_text(encoding="utf-8")


def _short(x: Any, n: int = 1500) -> Any:
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, default=str)
    return s if len(s) <= n else s[:n] + f"…(+{len(s) - n}자)"


class TraceHandler(BaseCallbackHandler):
    """입력·도구 호출·결과·모델 사용량을 이벤트별 JSONL 로 남긴다(LangSmith 없이도 추적 가능)."""

    def __init__(self, path: Path):
        self.path = path
        self.t0 = time.time()
        self.usage = {"input_tokens": 0, "output_tokens": 0, "llm_calls": 0}
        self.tool_calls: list[str] = []

    def w(self, kind: str, **rec):
        rec = {"t": round(time.time() - self.t0, 2), "kind": kind, **rec}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")

    def on_llm_end(self, response, **kw):
        self.usage["llm_calls"] += 1
        for gens in response.generations:
            for g in gens:
                msg = getattr(g, "message", None)
                if msg is None:
                    continue
                um = getattr(msg, "usage_metadata", None) or {}
                self.usage["input_tokens"] += um.get("input_tokens", 0)
                self.usage["output_tokens"] += um.get("output_tokens", 0)
                text = msg.content if isinstance(msg.content, str) else " ".join(
                    b.get("text", "") for b in msg.content if isinstance(b, dict) and b.get("type") == "text")
                self.w("llm", text=_short(text, 800), tool_calls=[{"name": c["name"], "args": c["args"]} for c in (msg.tool_calls or [])],
                       usage={k: um.get(k) for k in ("input_tokens", "output_tokens")},
                       **({"repaired_tool_args": msg.response_metadata["repaired_tool_args"]}
                          if (getattr(msg, "response_metadata", None) or {}).get("repaired_tool_args") else {}))

    def on_tool_start(self, serialized, input_str, **kw):
        name = (serialized or {}).get("name") or kw.get("name")
        self.tool_calls.append(name)
        self.names = getattr(self, "names", {})
        self.names[str(kw.get("run_id"))] = name
        self.w("tool_start", tool=name, call=str(kw.get("run_id"))[:8], input=_short(kw.get("inputs") or input_str, 1200))

    def on_tool_end(self, output, **kw):
        out = getattr(output, "content", output)
        rid = str(kw.get("run_id"))
        self.w("tool_end", tool=getattr(self, "names", {}).get(rid, kw.get("name")), call=rid[:8], output=_short(out, 1500))

    def on_tool_error(self, error, **kw):
        self.w("tool_error", tool=kw.get("name"), error=str(error)[:500])


Approver = Callable[[dict, dict], dict]


def approve_all(event: dict, action: dict) -> dict:
    return {"type": "approve"}


def _key(tool: str, args: dict) -> str:
    return tool + ":" + str(args.get("calendar_id") or args.get("title") or args.get("to") or "")


def build_agent(state: State, tools: list):
    backend = FilesystemBackend(root_dir=str(state.ws), virtual_mode=True)
    perms = [FilesystemPermission(operations=["write"], paths=["/sources/**"], mode="deny")]
    prompt = SYSTEM
    if system_prefix():
        prompt = system_prefix() + "\n\n" + SYSTEM
    return create_deep_agent(
        model=make_model(),
        tools=tools,
        system_prompt=prompt,
        backend=backend,
        permissions=perms,
        interrupt_on={t: {"allowed_decisions": ["approve", "edit", "reject"]} for t in EXTERNAL_TOOLS},
        checkpointer=InMemorySaver(),
        name="quiet-ta",
    )


def event_message(state: State, event: dict) -> str:
    now = parse(event["at"])
    wd = "월화수목금토일"[now.weekday()]
    lines = [
        f"[새 이벤트 {event['event_id']}] 현재 시각: {now.strftime('%Y-%m-%d %H:%M')} ({wd})",
        f"채널: {event['channel']} / 제목: {event['title']}",
    ]
    if event.get("source"):
        lines.append(f"원문: /{event['source']}")
    else:
        lines.append("원문 없음(예약 시각 이벤트). 장부·대기열·기록을 확인해 할 일이 있는지 판단하라.")
    if in_quiet_hours(state.profile, now):
        lines.append(f"참고: 지금은 방해금지 시간이다(끝: {quiet_end(state.profile, now).strftime('%m/%d %H:%M')}).")
    lines.append("처리 순서대로 판단하고 마지막에 record_decision 을 한 번 불러라.")
    return "\n".join(lines)


def run_event(state: State, event: dict, approver: Approver = approve_all, *, verbose: bool = True) -> dict:
    """이벤트 하나를 처리하고 결정 기록(dict)을 돌려준다."""
    load_dotenv()
    now = parse(event["at"])
    eid = event["event_id"]
    tdir = state.dir / "traces"
    tdir.mkdir(exist_ok=True)
    trace_path = tdir / f"{eid}.jsonl"
    trace_path.write_text("", encoding="utf-8")
    th = TraceHandler(trace_path)

    src_text = ""
    if event.get("source"):
        state.arrive(event["source"])
        src_text = (state.ws / event["source"]).read_text(encoding="utf-8")
    state.log("event", event_id=eid, at=event["at"], channel=event["channel"], title=event["title"],
              source=event.get("source"), source_hash=text_hash(src_text) if src_text else None)
    th.w("input", event=event, source_text=src_text)

    # 코드 관문: 글자 하나 다르지 않은 원문이 이미 처리됐으면 모델을 부르지 않는다.
    if src_text:
        h = text_hash(src_text)
        for r in state.logs("event")[:-1]:
            if r.get("source_hash") == h:
                dec = dict(decision="silent", reason=f"원문이 {r['event_id']} 와 완전히 같음(코드 관문)",
                           evidence=[event["source"], r["event_id"]], item_ids=[], by="gate")
                rec = state.log("decision", event_id=eid, at=event["at"], **dec, observed={}, usage=th.usage, model=None)
                th.w("decision", **dec)
                return rec

    tools, ctx = make_tools(state, event, now)
    agent = build_agent(state, tools)
    thread = f"{state.dir.name}-{eid}-{uuid.uuid4().hex[:6]}"
    cfg = {
        "configurable": {"thread_id": thread},
        "callbacks": [th],
        "recursion_limit": 60,
        "run_name": f"quiet-ta {eid}",
        "tags": ["quiet-ta", eid, state.profile.get("profile_id", "")],
        "metadata": {"event_id": eid, "profile": state.profile.get("profile_id"), "run_dir": state.dir.name},
    }
    msg = event_message(state, event)
    th.w("prompt", text=msg)
    approvals: list[dict] = []

    def drive(inp):
        result = agent.invoke(inp, cfg)
        for _ in range(8):
            intr = result.get("__interrupt__") if isinstance(result, dict) else None
            if not intr:
                break
            decisions = []
            for req in intr[0].value["action_requests"]:
                tool, args = req["name"], req["args"]
                state.log("approval_request", event_id=eid, tool=tool, args=args)
                th.w("approval_request", tool=tool, args=args)
                if in_quiet_hours(state.profile, now):
                    d = {"type": "reject", "message": f"[미룸 - 사용자가 거절한 것이 아님] 방해금지 시간이라 코드가 이 제안을 사용자에게 보여 주지 않고 대기시켰습니다. "
                                                      f"{quiet_end(state.profile, now).strftime('%m/%d %H:%M')} 아침 이벤트에서 다시 제안하세요. 지금은 실행되지 않았습니다."}
                    result_kind = "deferred"
                else:
                    d = approver(event, {"tool": tool, "args": args})
                    result_kind = {"approve": "approved", "reject": "rejected", "edit": "edited"}[d["type"]]
                    for r in state.logs("approval_result"):
                        if r.get("result") == "deferred" and _key(r["tool"], r["args"]) == _key(tool, args):
                            state.log("deferred_resolved", event_id=eid, of=r["event_id"], tool=tool)
                state.log("approval_result", event_id=eid, tool=tool, args=args, result=result_kind,
                          message=d.get("message"), edited_args=(d.get("edited_action") or {}).get("args"))
                th.w("approval_result", tool=tool, result=result_kind, message=d.get("message"),
                     edited_args=(d.get("edited_action") or {}).get("args"))
                approvals.append({"tool": tool, "args": args, "result": result_kind, "message": d.get("message"),
                                  "edited_args": (d.get("edited_action") or {}).get("args")})
                decisions.append(d)
            result = agent.invoke(Command(resume={"decisions": decisions}), cfg)
        return result

    result = drive({"messages": [{"role": "user", "content": msg}]})

    # 자기 점검: 장부와 캘린더가 어긋나면 한 번 더 판단하게 한다(코드가 고치지 않음, 제안은 여전히 승인 필요)
    touched = set(ctx["items_changed"]) | set((ctx["decision"] or {}).get("item_ids") or [])
    gaps = [g for g in calendar_gaps(state, now) if g["item_id"] in touched]  # 이번 이벤트가 건드린 항목만
    selfcheck = None
    if gaps:
        selfcheck = gaps
        th.w("self_check", gaps=gaps)
        state.log("self_check", event_id=eid, gaps=gaps)
        ctx["allow_redecide"] = True
        note = ("[자기 점검 - 코드가 보냄] 장부와 사용자 캘린더가 어긋납니다:\n" + "\n".join("- " + g["text"] for g in gaps) +
                "\n캘린더를 장부에 맞추자고 제안(calendar_update, 승인 필요)하거나, 일부러 그대로 둘 이유가 있으면 그 이유를 적어 "
                "record_decision 을 다시 불러라. 다시 기록할 때 reason 은 이번 이벤트에 대한 원래 판단 이유를 그대로 쓰고 뒤에 '자기 점검: ...' 으로 한 일을 덧붙인다. "
                "decision 은 이번 이벤트 전체(원래 처리 + 자기 점검)에서 사용자에게 알림·제안을 했는지로 정한다. 이미 알림을 보냈다면 같은 알림은 다시 보내지 마라.")
        result = drive({"messages": [{"role": "user", "content": note}]})

    final_text = ""
    if isinstance(result, dict) and result.get("messages"):
        c = result["messages"][-1].content
        final_text = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict))
    dec = ctx["decision"] or dict(decision="hold", reason="에이전트가 판단 기록을 남기지 않아 코드가 보류로 처리", evidence=[], item_ids=[])
    observed = {
        "notified": [n["id"] for n in ctx["notified"]],
        "queued": [n["id"] for n in ctx["queued"]],
        "approvals": approvals,
        "items_changed": sorted(set(ctx["items_changed"])),
        "tool_calls": th.tool_calls,
    }
    # 기록과 관측이 어긋나면 표시해 둔다(예: silent 라고 했는데 알림을 보냄)
    mismatch = None
    if dec["decision"] == "silent" and (ctx["notified"] or approvals):
        mismatch = "silent 로 기록했지만 알림·승인 요청이 있었음"
    if dec["decision"] == "act" and not (ctx["notified"] or approvals):
        mismatch = "act 로 기록했지만 알림·제안이 없었음"
    facts = fact_check(state, src_text, ctx["notified"] + ctx["queued"])
    rec = state.log("decision", event_id=eid, at=event["at"], **dec, by="agent", observed=observed,
                    mismatch=mismatch, fact_check=facts, self_check=selfcheck, decision_first=ctx.get("decision_first"),
                    decision_calls=ctx.get("decision_calls", 1 if ctx["decision"] else 0),
                    final_text=final_text, usage=th.usage, model=model_name())
    th.w("decision", **dec, observed=observed, mismatch=mismatch, fact_check=facts, self_check=selfcheck, final_text=final_text, usage=th.usage)
    if verbose:
        print(f"  {eid} {dec['decision']:6s} | {dec['reason'][:90]}", flush=True)
    return rec


_DATE_PATS = [re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)"), re.compile(r"(\d{1,2})월\s*(\d{1,2})일"),
              re.compile(r"2026-(\d{2})-(\d{2})")]
_TIME_PAT = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")


def _tokens(text: str) -> set[str]:
    out = set()
    for p in _DATE_PATS:
        for m, d in p.findall(text):
            out.add(f"D{int(m):02d}-{int(d):02d}")
    for h, mi in _TIME_PAT.findall(text):
        out.add(f"T{int(h):02d}:{mi}")
    return out


def fact_check(state: State, src_text: str, notes: list[dict]) -> dict:
    """알림에 나온 날짜·시각이 원문·장부·캘린더·프로필 어딘가에 실제로 있는지 대조한다(지어낸 숫자 탐지)."""
    pool = src_text + json.dumps(state.tracker, ensure_ascii=False) + json.dumps(state.calendar, ensure_ascii=False)
    pool += json.dumps(state.profile, ensure_ascii=False)
    for p in state.ws.rglob("*"):  # 도착한 원문 전부(sources/, holdout/, live/). 에이전트가 쓴 /drafts/ 는 근거가 아니다
        if p.is_file() and p.suffix in (".md", ".txt", ".eml") and "drafts" not in p.relative_to(state.ws).parts:
            pool += p.read_text(encoding="utf-8", errors="replace")
    allowed = _tokens(pool)
    checked, bad = 0, []
    for n in notes:
        toks = _tokens(n["message"])
        checked += len(toks)
        bad += [{"notification": n["id"], "token": t} for t in sorted(toks - allowed)]
    return {"checked": checked, "unverified": bad}


def _norm(x) -> str:
    return re.sub(r"\(.*?\)", "", "".join(str(x or "").split()))


def calendar_gaps(state: State, now: dt.datetime) -> list[dict]:
    """장부 항목과 연결된 캘린더 일정의 날짜·장소가 다르면 목록으로 돌려준다.
    방해금지 시간, 이미 제출한 과제, 사용자가 거절한 일정은 건너뛴다."""
    if in_quiet_hours(state.profile, now):
        return []
    rejected = {r["args"].get("calendar_id") for r in state.logs("approval_result") if r.get("result") == "rejected"}
    gaps = []
    items = {it["id"]: it for it in state.tracker}

    def due_ok(c: dict, it: dict) -> bool:
        if not it.get("due"):
            return True
        return (c["start"] <= it["due"] <= c["end"]) if it.get("kind") == "assignment" else it["due"] == c["start"]

    # 한 항목에 일정이 여러 개 연결될 수 있다(공식 마감 + 사용자가 승인한 개인 목표일).
    # 그중 하나라도 장부 날짜와 맞으면 나머지는 의도된 개인 일정으로 보고 날짜 불일치로 세지 않는다.
    matched = {c.get("item_id") for c in state.calendar if c.get("item_id") in items and due_ok(c, items[c["item_id"]])}
    for c in state.calendar:
        it = items.get(c.get("item_id") or "")
        if not it or c.get("personal") or it.get("status") in ("submitted", "done", "cancelled") or c["id"] in rejected:
            continue
        if not due_ok(c, it) and it["id"] not in matched:
            gaps.append({"calendar_id": c["id"], "item_id": it["id"], "field": "start", "calendar": c["start"], "tracker": it["due"],
                         "text": f"{c['id']} '{c['title']}' 시작 {c['start']} ↔ 장부 {it['id']} {it['due']}"})
        if it.get("kind") == "exam" and it.get("location") and _norm(it["location"]) != _norm(c.get("location")):
            gaps.append({"calendar_id": c["id"], "item_id": it["id"], "field": "location", "calendar": c.get("location"), "tracker": it["location"],
                         "text": f"{c['id']} '{c['title']}' 장소 {c.get('location')} ↔ 장부 {it['id']} {it['location']}"})
    return gaps
