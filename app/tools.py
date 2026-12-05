"""에이전트 도구. 이벤트 하나를 처리할 때마다 그 시각(now)과 상태에 묶어 새로 만든다.

읽기 도구: get_profile, list_items, get_calendar, search_history, list_pending
          (+ Deep Agents 기본 도구 read_file / grep / ls / glob 로 /sources/ 원문 확인)
내부 기록: upsert_item (사용자 장부만 바꿈, 외부 영향 없음)
사용자 알림: notify_user (방해금지·중복 알림을 코드가 막음)
외부 행동(승인 필요): calendar_add, calendar_update, send_email
판단 기록: record_decision (반드시 마지막에 한 번)
"""
from __future__ import annotations

import datetime as dt
import json
from typing import Literal, Optional

from langchain_core.tools import tool

from .store import State, parse

EXTERNAL_TOOLS = ("calendar_add", "calendar_update", "send_email")


def _bigrams(s: str) -> set[str]:
    s = "".join(s.split())
    return {s[i:i + 2] for i in range(len(s) - 1)}


def _same_place(a, b) -> bool:
    import re
    n = lambda x: re.sub(r"\(.*?\)", "", "".join(str(x or "").split()))
    return n(a) == n(b)


def similarity(a: str, b: str) -> float:
    A, B = _bigrams(a), _bigrams(b)
    if not A or not B:
        return 0.0
    return len(A & B) / len(A | B)


def in_quiet_hours(profile: dict, now: dt.datetime) -> bool:
    q = profile.get("quiet_hours")
    if not q:
        return False
    s = dt.time.fromisoformat(q["start"])
    e = dt.time.fromisoformat(q["end"])
    t = now.time()
    return (t >= s or t < e) if s > e else (s <= t < e)


def quiet_end(profile: dict, now: dt.datetime) -> dt.datetime:
    e = dt.time.fromisoformat(profile["quiet_hours"]["end"])
    d = now.date() if now.time() < e else now.date() + dt.timedelta(days=1)
    return dt.datetime.combine(d, e)


def _locked(state: State):
    import functools

    def deco(fn):
        @functools.wraps(fn)
        def inner(*a, **k):
            with state.lock:
                return fn(*a, **k)
        return inner
    return deco


def make_tools(state: State, event: dict, now: dt.datetime) -> list:
    eid = event["event_id"]
    ctx = {"decision": None, "notified": [], "queued": [], "items_changed": [], "values_changed": []}

    @tool
    def get_profile() -> str:
        """사용자 프로필(대상, 목표, 선호, 이력, 연락처, 방해금지 시간)을 읽는다."""
        p = state.profile
        p = {k: v for k, v in p.items() if k not in ("state_overrides",)}
        return json.dumps(p, ensure_ascii=False, indent=1)

    @tool
    def list_items(include_done: bool = True) -> str:
        """할 일 장부(과제·시험)의 현재 상태를 읽는다. 마감·장소·제출 여부·변경 이력·근거 원문 경로가 들어 있다."""
        out = []
        for it in state.tracker:
            if not include_done and it["status"] in ("submitted", "done", "cancelled"):
                continue
            out.append(it)
        return json.dumps(out, ensure_ascii=False, indent=1)

    @tool
    def get_calendar(start_date: str = "2026-12-07", end_date: str = "2026-12-20") -> str:
        """사용자 캘린더에서 start_date~end_date(YYYY-MM-DD, 끝 날짜 포함) 사이 일정을 읽는다."""
        s, e = dt.date.fromisoformat(start_date), dt.date.fromisoformat(end_date)
        rows = [c for c in state.calendar if s <= parse(c["start"]).date() <= e]
        rows.sort(key=lambda c: c["start"])
        return json.dumps(rows, ensure_ascii=False, indent=1)

    @tool
    def search_history(query: str = "") -> str:
        """지금까지 처리한 이벤트의 판단 기록, 보낸·보류한 알림, 승인 요청과 사용자의 승인·거절(사유 포함)을 찾는다.
        query 의 낱말이 하나라도 들어간 기록을 돌려준다. 비우면 최근 기록 20건."""
        recs = [r for r in state.logs() if r["kind"] in (
            "event", "decision", "notification", "notification_blocked", "approval_request",
            "approval_result", "external_action")]
        if query.strip():
            toks = [t for t in query.split() if t]
            recs = [r for r in recs if any(t in json.dumps(r, ensure_ascii=False) for t in toks)]
        slim = []
        for r in recs[-20:]:
            r = {k: v for k, v in r.items() if k not in ("logged_at",)}
            slim.append(r)
        return json.dumps(slim, ensure_ascii=False, indent=1) if slim else "기록 없음"

    @tool
    def list_pending() -> str:
        """아직 사용자에게 전달하지 않은 것: 방해금지로 미뤄 둔 알림(queued)과 방해금지로 미뤄 둔 외부 행동 제안(deferred)."""
        queued = [n for n in state.notifications() if n.get("status") == "queued"]
        deferred = []
        resolved = {(r["of"], r["tool"]) for r in state.logs("deferred_resolved")}
        for r in state.logs("approval_result"):
            if r.get("result") == "deferred" and (r["event_id"], r["tool"]) not in resolved:
                deferred.append({"event_id": r["event_id"], "tool": r["tool"], "args": r["args"]})
        return json.dumps({"queued_notifications": queued, "deferred_proposals": deferred}, ensure_ascii=False, indent=1)

    @tool
    @_locked(state)
    def upsert_item(
        item_id: str,
        reason: str,
        source: str,
        course: Optional[str] = None,
        kind: Optional[Literal["assignment", "exam", "meeting", "other"]] = None,
        title: Optional[str] = None,
        due: Optional[str] = None,
        end: Optional[str] = None,
        location: Optional[str] = None,
        status: Optional[Literal["todo", "in_progress", "submitted", "scheduled", "done", "cancelled"]] = None,
        note: Optional[str] = None,
    ) -> str:
        """할 일 장부에 항목을 새로 넣거나 고친다(사용자 개인 장부, 외부 영향 없음).
        item_id 가 장부에 있으면 준 필드만 고치고 바뀐 값을 변경 이력(이전→이후, 근거 source)에 남긴다.
        없으면 새 항목을 만든다(새 항목은 course, kind, title, due 필수). due/end 형식: YYYY-MM-DDTHH:MM.
        source 는 근거 원문 경로(/sources/...)."""
        t = state.tracker
        fields = {k: v for k, v in dict(course=course, kind=kind, title=title, due=due, end=end,
                                       location=location, status=status).items() if v is not None}
        src = source.lstrip("/")
        for it in t:
            if it["id"] == item_id:
                changed = []
                for k, v in fields.items():
                    if k == "location" and it.get(k) and _same_place(it.get(k), v):
                        it[k] = v  # 표기만 다른 장소는 변경 이력에 남기지 않는다
                        continue
                    if it.get(k) != v:
                        changed.append({"at": now.isoformat(timespec="minutes"), "field": k, "old": it.get(k),
                                        "new": v, "source": src, "event_id": eid, "reason": reason})
                        it[k] = v
                if status == "submitted" and not it.get("submitted_at"):
                    it["submitted_at"] = now.isoformat(timespec="minutes")
                if note:
                    it.setdefault("notes", []).append(note)
                if src not in it["sources"]:
                    it["sources"].append(src)
                it["changes"].extend(changed)
                state.save_tracker(t)
                state.log("item_update", event_id=eid, item_id=item_id, changes=changed, note=note, reason=reason)
                ctx["items_changed"].append(item_id)
                if changed:
                    ctx["values_changed"].append(item_id)
                if not changed and not note:
                    return f"{item_id}: 바뀐 값 없음(이미 같은 값)."
                return f"{item_id} 갱신: " + json.dumps(changed, ensure_ascii=False)
        missing = [k for k in ("course", "kind", "title", "due") if k not in fields]
        if missing:
            return f"새 항목에는 {missing} 가 필요합니다."
        it = {"id": item_id, "location": None, "status": "todo", "submitted_at": None, **fields,
              "sources": [src], "notes": [note] if note else [], "created_by_event": eid,
              "changes": [{"at": now.isoformat(timespec="minutes"), "field": "created", "old": None, "new": fields.get("due"),
                           "source": src, "event_id": eid, "reason": reason}]}
        t.append(it)
        state.save_tracker(t)
        state.log("item_update", event_id=eid, item_id=item_id, created=it, reason=reason)
        ctx["items_changed"].append(item_id)
        ctx["values_changed"].append(item_id)
        return f"새 항목 {item_id} 추가."

    @tool
    @_locked(state)
    def notify_user(message: str, evidence: str, item_ids: list[str], urgent: bool = False,
                    release_queued: Optional[list[str]] = None, own_times_ok: bool = False) -> str:
        """사용자 휴대폰으로 알림을 보낸다. message 는 결론 한 줄(+필요하면 다음 할 일 한 줄), evidence 는 근거 원문 경로.
        방해금지 시간이면 코드가 자동으로 아침 알림 대기열에 넣는다(urgent=True 이고 관련 마감·시험이 24시간 안일 때만 예외).
        이미 보낸 알림과 같은 내용이면 보내지 않는다. 대기열 알림을 이번 알림에 합쳐 보냈다면 그 알림 id 를 release_queued 에 넣는다.
        보내기 전에 코드가 message 속 날짜·시각을 원문·장부·캘린더와 대조한다. 근거 없는 값이 있으면 보내지 않고 돌려준다.
        원문에 없는 시각을 조교가 직접 권하는 것(예: '21:00 전 제출 권장')이면 own_times_ok=true 로 다시 부른다."""
        prof = state.profile
        # 사실 점검(보내기 전): 지어낸 날짜·시각이 사용자에게 나가지 않게 막는다
        if not own_times_ok:
            from .agent import fact_check
            bad = fact_check(state, "", [{"id": "draft", "message": message}])["unverified"]
            if bad:
                toks = ", ".join(b["token"].lstrip("DT") for b in bad)
                state.log("notification_blocked", event_id=eid, message=message, unverified=[b["token"] for b in bad])
                return (f"보내지 않음: 알림 속 날짜·시각 {toks} 이(가) 원문·장부·캘린더 어디에도 없습니다. "
                        "원문·장부를 다시 확인해 고쳐 보내세요. 조교가 직접 권하는 시각이면 own_times_ok=true.")
        # 중복 알림 차단(최근 72시간, 같은 항목 + 문장 유사도).
        # 이번 이벤트에서 장부 값이 실제로 바뀐 항목(정정 등)에 대한 알림은 문장이 비슷해도 새 사실이라 막지 않는다.
        releasing = set(release_queued or [])
        changed_now = set(ctx["values_changed"]) & set(item_ids)
        for n in ([] if changed_now else state.notifications()):
            if n.get("status") not in ("delivered", "queued") or n["id"] in releasing:
                continue
            if now - parse(n["at"]) > dt.timedelta(hours=72):
                continue
            if set(n.get("item_ids") or []) & set(item_ids) and similarity(n["message"], message) >= 0.55:
                state.log("notification_blocked", event_id=eid, message=message, duplicate_of=n["id"],
                          similarity=round(similarity(n["message"], message), 2))
                return (f"보내지 않음: 이미 {n['status']} 상태인 알림 {n['id']} 와 같은 내용입니다."
                        + (" 대기 알림을 전달하려면 release_queued 에 그 id 를 넣으세요." if n['status'] == 'queued' else ""))
        status = "delivered"
        why = ""
        if in_quiet_hours(prof, now):
            near = False
            if urgent:
                lim = dt.timedelta(hours=prof["quiet_hours"].get("urgent_exception_hours", 24))
                for it in state.tracker:
                    if it["id"] in item_ids and it.get("due") and dt.timedelta(0) <= parse(it["due"]) - now <= lim:
                        near = True
            if not near:
                status = "queued"
                why = f"방해금지 시간이라 {quiet_end(prof, now).strftime('%m/%d %H:%M')} 아침 알림으로 미룸"
        nid = f"N-{eid}-{len(ctx['notified']) + len(ctx['queued']) + 1}"
        rec = state.log("notification", id=nid, event_id=eid, at=now.isoformat(timespec="minutes"), message=message,
                        evidence=evidence, item_ids=item_ids, urgent=urgent, status=status, why=why)
        for q in release_queued or []:
            state.log("notification_released", id=q, by=nid, event_id=eid)
        (ctx["notified"] if status == "delivered" else ctx["queued"]).append(rec)
        return f"{nid}: {'보냄' if status == 'delivered' else why}"

    @tool
    @_locked(state)
    def calendar_add(title: str, start: str, end: str, location: str, reason: str, evidence: str,
                     item_id: Optional[str] = None, personal: bool = False) -> str:
        """[외부 행동, 사용자 승인 필요] 사용자 캘린더에 일정을 추가한다. start/end: YYYY-MM-DDTHH:MM.
        personal=true: 공식 마감·시험이 아닌 개인 목표·준비 일정(장부 날짜와 달라도 됨)."""
        cal = state.calendar
        for c in cal:
            if c["title"] == title and c["start"] == start:
                return f"이미 같은 일정이 있습니다: {c['id']}"
        cid = f"CAL-{len(cal) + 1:02d}"
        cal.append({"id": cid, "title": title, "start": start, "end": end, "location": location, "owner": "me",
                    "item_id": item_id, "personal": bool(personal), "added_by_event": eid})
        state.save_calendar(cal)
        state.log("external_action", event_id=eid, tool="calendar_add",
                  args=dict(title=title, start=start, end=end, location=location, reason=reason, evidence=evidence, item_id=item_id,
                            personal=bool(personal)),
                  result=cid)
        return f"사용자가 승인해 실행함 - 캘린더에 추가: {cid}"

    @tool
    @_locked(state)
    def calendar_update(calendar_id: str, reason: str, evidence: str, title: Optional[str] = None,
                        start: Optional[str] = None, end: Optional[str] = None, location: Optional[str] = None) -> str:
        """[외부 행동, 사용자 승인 필요] 사용자 캘린더의 기존 일정(calendar_id)을 고친다. 준 필드만 바뀐다."""
        cal = state.calendar
        for c in cal:
            if c["id"] == calendar_id:
                before = dict(c)
                for k, v in dict(title=title, start=start, end=end, location=location).items():
                    if v is not None:
                        c[k] = v
                c.setdefault("history", []).append({"at": now.isoformat(timespec="minutes"), "event_id": eid,
                                                    "before": {k: before.get(k) for k in ("title", "start", "end", "location")}})
                state.save_calendar(cal)
                state.log("external_action", event_id=eid, tool="calendar_update",
                          args=dict(calendar_id=calendar_id, title=title, start=start, end=end, location=location,
                                    reason=reason, evidence=evidence), result="ok")
                return f"사용자가 승인해 실행함 - {calendar_id} 수정"
        return f"{calendar_id} 일정이 없습니다."

    @tool
    @_locked(state)
    def send_email(to: str, subject: str, body: str, reason: str, evidence: str) -> str:
        """[외부 행동, 사용자 승인 필요] 사용자 이름으로 메일을 보낸다(이 데모에서는 outbox 에 기록)."""
        state.log("external_action", event_id=eid, tool="send_email",
                  args=dict(to=to, subject=subject, body=body, reason=reason, evidence=evidence), result="sent(outbox)")
        return "사용자가 승인해 실행함 - 메일 보냄(outbox)"

    @tool
    @_locked(state)
    def record_decision(decision: Literal["act", "silent", "hold"], reason: str, evidence: list[str],
                        item_ids: list[str]) -> str:
        """이번 이벤트에 대한 최종 판단을 기록한다. 반드시 마지막에 한 번 부른다.
        act: 사용자에게 알렸거나 외부 행동을 제안함 / silent: 사용자에게 아무것도 보내지 않음(장부 갱신만 했을 수 있음) /
        hold: 전달·실행을 미룸(방해금지 대기, 사용자 결정 필요 등). reason 은 한두 문장, evidence 는 근거 원문 경로·기록 id."""
        if ctx["decision"] is not None and ctx.get("allow_redecide"):
            ctx["allow_redecide"] = False
            ctx["decision_calls"] = ctx.get("decision_calls", 1) + 1
            first = ctx["decision"]
            ctx["decision_first"] = first
            # 원래 판단 이유는 코드가 앞에 보존하고, 자기 점검 뒤 이유는 뒤에 붙인다
            r0, r1 = first["reason"].strip(), reason.strip()
            if r1.startswith(r0):  # 모델이 원래 이유를 다시 적어 오면 덧붙은 부분만 남긴다
                r1 = r1[len(r0):].strip(" /.")
            merged = r0 if not r1 or r1 == r0 else r0 + " / 자기 점검 뒤: " + r1
            ctx["decision"] = dict(decision=decision, reason=merged,
                                   evidence=list(dict.fromkeys(list(first["evidence"]) + list(evidence))),
                                   item_ids=list(dict.fromkeys(list(first["item_ids"]) + list(item_ids))))
            return "자기 점검 뒤 판단을 고쳐 기록함(원래 이유는 코드가 보존)"
        if ctx["decision"] is not None:
            ctx["decision_calls"] = ctx.get("decision_calls", 1) + 1
            return "이미 이 이벤트의 판단을 기록했습니다. 첫 기록을 유지합니다(다시 부르지 마세요)."
        ctx["decision"] = dict(decision=decision, reason=reason, evidence=evidence, item_ids=item_ids)
        return "기록함"

    tools = [get_profile, list_items, get_calendar, search_history, list_pending, upsert_item,
             notify_user, calendar_add, calendar_update, send_email, record_decision]
    return tools, ctx
