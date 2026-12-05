"""실제 실행 기록(var/<run>)으로 3분 데모 화면(docs/demo/demo.html)을 만든다. 장면의 원문·도구 호출·알림·승인은 전부 실행 기록에서 읽는다.

  python scripts/make_demo.py var/<기본 실행> var/<동아리 총무 프로필 실행> [장면길이.json]
장면길이.json 이 있으면(각 장면 나레이션 길이, 초) 그 길이로 자동 재생한다. 없으면 장면마다 8초.
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WD = "월화수목금토일"


def load(run: Path):
    logs = [json.loads(l) for l in (run / "log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    return logs


def fmt(ts):
    from datetime import datetime
    d = datetime.fromisoformat(ts)
    return f"{d.month}/{d.day}({WD[d.weekday()]}) {d.strftime('%H:%M')}"


def event_bundle(run: Path, eid: str) -> dict:
    logs = load(run)
    ev = next(r for r in logs if r["kind"] == "event" and r["event_id"] == eid)
    dec = next(r for r in logs if r["kind"] == "decision" and r["event_id"] == eid)
    src = (run / "ws" / ev["source"]).read_text(encoding="utf-8") if ev.get("source") else "(원문 없음 - 예약 시각 이벤트)"
    tools = []
    tp = run / "traces" / f"{eid}.jsonl"
    for l in tp.read_text(encoding="utf-8").splitlines():
        r = json.loads(l)
        if r["kind"] == "tool_start":
            inp = r["input"]
            try:
                d = json.loads(inp) if isinstance(inp, str) else inp
                brief = d.get("file_path") or d.get("query") or d.get("item_id") or d.get("calendar_id") or d.get("to") or d.get("decision") or ""
            except Exception:
                brief = ""
            tools.append([r["tool"], str(brief)[:40]])
    notes = [r for r in logs if r["kind"] == "notification" and r["event_id"] == eid]
    appr = [r for r in logs if r["kind"] == "approval_result" and r["event_id"] == eid]
    return {
        "eid": eid, "title": ev["title"], "at": fmt(ev["at"]), "channel": ev["channel"], "source": src.strip(),
        "decision": dec["decision"], "reason": dec["reason"], "tools": tools,
        "notes": [{"msg": n["message"], "status": n["status"], "why": n.get("why", "")} for n in notes],
        "approvals": [{"tool": a["tool"], "result": a["result"], "msg": a.get("message") or "",
                       "args": {k: v for k, v in a["args"].items() if k not in ("reason", "evidence")},
                       "edited": {k: v for k, v in (a.get("edited_args") or {}).items() if a["args"].get(k) != v}} for a in appr],
    }


SCENES = [
    # (종류, 이벤트, 프로필 실행 선택, 제목, 나레이션)
    ("intro", None, None, "기말 주간, 공지 16건 중 진짜 봐야 할 건 몇 건일까요",
     "의공학부 2학년 형빈의 기말 주간입니다. 공지, 메일, 팀 캘린더 변경이 일주일에 16건 옵니다. 대부분은 재전송이거나 끝난 일이고, 그 사이에 고사실 변경 같은 중요한 변화가 섞여 있습니다. 조용한 조교는 새 사실이 있을 때만 말을 겁니다."),
    ("event", "E02", "base", "새 과제 공지 - 원문과 장부를 읽고 행동",
     "월요일 오전, 회로이론 과제5 공지가 옵니다. 조교는 Deep Agents의 파일 도구로 원문을 읽고, 프로필과 장부를 확인합니다. 장부에 없는 새 과제라서 장부에 넣고 캘린더 추가를 제안합니다. 사용자는 시작 시각을 저녁 8시로 고쳐 승인하고, 조교는 그 결과를 담아 알림을 보냅니다."),
    ("event", "E03", "base", "같은 공지의 재전송 - 침묵",
     "30분 뒤 학과사무실이 같은 공지를 메일로 전달합니다. 조교는 원문과 장부, 지난 기록을 비교해 마감과 문항이 같다는 걸 확인하고 아무것도 보내지 않습니다."),
    ("event", "E06", "base", "마감 정정이 목표와 부딪힘",
     "화요일, 생체역학 텀프로젝트 마감이 하루 늦춰졌다는 정정 공지입니다. 장부를 고치는 데서 끝나지 않습니다. 새 마감 12월 15일 밤이 공학수학 기말 전날이라, 시험 전날 밤샘을 하지 않겠다는 사용자 목표와 부딪힌다고 알려 줍니다."),
    ("event", "E07", "base", "밤 11시 40분의 변경 - 보류",
     "밤 11시 40분에 생리학 고사실이 바뀝니다. 방해금지 시간이고 시험은 일주일 뒤라 급하지 않습니다. 알림은 아침 대기열로 들어가고, 캘린더 수정 제안도 코드가 막아 사용자를 깨우지 않습니다."),
    ("event", "E08", "base", "아침 7시 - 모아서 전달",
     "아침 7시, 대기열에 있던 고사실 변경을 한 번에 전달하고 미뤄 둔 캘린더 수정을 다시 제안합니다. 사용자가 승인해서 캘린더가 바뀝니다."),
    ("event", "E11", "base", "팀 일정이 시험과 겹침 - 승인 거절",
     "목요일, 팀장이 공유 캘린더에 녹화 일정을 넣었는데 생리학 시험 시간과 겹칩니다. 조교는 충돌을 알리고 팀장에게 보낼 메일을 제안합니다. 사용자는 단톡방에 직접 말하겠다며 거절합니다. 메일은 보내지지 않고 거절 사유가 기록됩니다."),
    ("terminal", "E11", None, "직접 실행 - 터미널에서 거절하기",
     "같은 장면을 대화형 모드로 직접 돌린 실제 터미널 출력입니다. 승인 요청에 사유를 적어 거절하면 메일은 나가지 않고, 판단은 그대로 기록됩니다."),
    ("event", "E12", "base", "같은 건 재촉 - 거절 기록을 보고 침묵",
     "저녁에 팀장의 재확인 메일이 옵니다. 조교는 기록에서 이미 알린 충돌이고 사용자가 직접 처리하기로 했다는 걸 찾아 다시 묻지 않습니다."),
    ("compare", "E04", None, "개인화 - 선호 한 줄을 바꾸면",
     "같은 동아리 송년회 메일도 사용자가 다르면 판단이 달라집니다. 동아리 알림을 끈 일반 회원에게는 침묵하고, 행사 준비를 맡은 총무에게는 알려 줍니다. 코드는 같고 프로필의 선호 한 줄만 다릅니다."),
    ("outro", None, None, "",
     "일주일 동안 사용자가 받은 건 변경점이 표시된 일정표와 몇 개의 알림입니다. 모든 판단은 입력 원문, 도구 호출, 승인과 거절, 최종 이유까지 추적 기록으로 남습니다."),
]


def build(base: Path, club: Path, durations: dict | None) -> str:
    logs = load(base)
    decs = [r for r in logs if r["kind"] == "decision"]
    cnt = {k: sum(1 for d in decs if d["decision"] == k) for k in ("act", "silent", "hold")}
    scenes = []
    for i, (kind, eid, _, title, narr) in enumerate(SCENES):
        s = {"kind": kind, "title": title, "narr": narr, "dur": (durations or {}).get(str(i), 8.0)}
        if kind == "event":
            s["ev"] = event_bundle(base, eid)
        if kind == "compare":
            s["a"] = event_bundle(base, eid)
            s["b"] = event_bundle(club, eid)
        if kind == "outro":
            s["cnt"] = cnt
            s["timeline"] = [[d["event_id"], d["decision"]] for d in decs]
            tr = json.loads((base / "tracker.json").read_text(encoding="utf-8"))
            rows = []
            for it in tr:
                for c in it.get("changes", []):
                    if c["field"] in ("due", "location"):
                        o, n = (fmt(c["old"]), fmt(c["new"])) if c["field"] == "due" else (c["old"], c["new"])
                        rows.append([(it["title"] if it["title"].startswith(it["course"]) else it["course"] + " " + it["title"]), o, n, c["event_id"]])
                    if c["field"] == "created":
                        rows.append([(it["title"] if it["title"].startswith(it["course"]) else it["course"] + " " + it["title"]), "", "새로 추가 " + (fmt(it["due"]) if it.get("due") else ""), c["event_id"]])
            s["rows"] = rows
            s["title"] = f"이벤트 {len(decs)}건 중 {cnt['act']}건만 말을 걸었어요"
        if kind == "terminal":
            s["term"] = (ROOT / "docs" / "demo" / "interactive_E11.txt").read_text(encoding="utf-8")
        if kind == "intro":
            s["cnt"] = cnt
            s["n"] = len(decs)
        scenes.append(s)
    data = json.dumps(scenes, ensure_ascii=False)
    tpl = (ROOT / "scripts" / "demo_template.html").read_text(encoding="utf-8")
    return tpl.replace("/*DATA*/[]", data)


if __name__ == "__main__":
    base, club = Path(sys.argv[1]), Path(sys.argv[2])
    dur = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else None
    out = ROOT / "docs" / "demo" / "demo.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(base, club, dur), encoding="utf-8")
    (ROOT / "docs" / "demo" / "narration.json").write_text(json.dumps([s[4] for s in SCENES], ensure_ascii=False, indent=1), encoding="utf-8")
    print(out)
