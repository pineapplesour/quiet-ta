"""로컬 이벤트 재생기.

  python -m app.replay                       # 기본 프로필로 일주일 이벤트 16건 재생(승인은 data/approvals/demo.json 대본)
  python -m app.replay --profile club_officer
  python -m app.replay --only E02,E03        # 일부만(앞 이벤트는 실행하지 않음)
  python -m app.replay --interactive         # 승인 요청마다 터미널에서 직접 승인/거절/수정
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from .agent import run_event
from .config import DATA, load_dotenv
from .store import State, load_events


def code_version() -> str:
    """실행한 코드의 git 커밋(작업 트리가 커밋과 다르면 +dirty)."""
    import subprocess
    root = Path(__file__).resolve().parent.parent
    try:
        h = subprocess.check_output(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.check_output(["git", "-C", str(root), "status", "--porcelain", "--", "app", "prompts", "data"], text=True).strip()
        return h + ("+dirty" if dirty else "")
    except Exception:
        return "unknown"


def scripted_approver(path):
    cfg = json.loads(open(path, encoding="utf-8").read())

    def approver(event, action):
        for r in cfg.get("rules", []):
            if r["event_id"] == event["event_id"] and r["tool"] == action["tool"]:
                out = {"type": r["type"]}
                if r.get("message"):
                    out["message"] = r["message"]
                if r["type"] == "edit":
                    out["edited_action"] = {"name": action["tool"], "args": {**action["args"], **r.get("edit_args", {})}}
                return out
        return {"type": cfg.get("default", "approve")}

    return approver


def interactive_approver(event, action):
    print("\n" + "=" * 60)
    print(f"[승인 요청] {event['event_id']} → {action['tool']}")
    for k, v in action["args"].items():
        print(f"  {k}: {v}")
    while True:
        a = input("승인(y) / 거절(n) / 거절+사유(n:사유) / 수정(e:필드=값) > ").strip()
        if a in ("y", "Y", "yes"):
            return {"type": "approve"}
        if a.startswith("e:") and "=" in a:
            k, v = a[2:].split("=", 1)
            return {"type": "edit", "edited_action": {"name": action["tool"], "args": {**action["args"], k.strip(): v.strip()}}}
        if a.startswith("n"):
            msg = a.split(":", 1)[1].strip() if ":" in a else "사용자가 거절"
            return {"type": "reject", "message": msg}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="default")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--only", default=None, help="쉼표로 이벤트 id")
    ap.add_argument("--until", default=None, help="이 이벤트 id 까지")
    ap.add_argument("--approvals", default=str(DATA / "approvals" / "demo.json"))
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--events", default=None)
    a = ap.parse_args(argv)
    load_dotenv()
    run_id = a.run_id or f"{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}-{a.profile}"
    st = State.create(run_id, a.profile)
    events = load_events() if not a.events else load_events(Path(a.events))
    if a.only:
        keep = set(a.only.split(","))
        events = [e for e in events if e["event_id"] in keep]
    if a.until:
        idx = [e["event_id"] for e in events].index(a.until)
        events = events[: idx + 1]
    (st.dir / "meta.json").write_text(json.dumps({"profile": a.profile, "events": a.events or "data/events/week.jsonl",
                                                  "only": a.only, "until": a.until, "code_version": code_version(),
                                                  "started_at": dt.datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False), encoding="utf-8")
    approver = interactive_approver if a.interactive else scripted_approver(a.approvals)
    print(f"재생 {run_id}: 프로필 {a.profile}, 이벤트 {len(events)}건 → var/{run_id}")
    for e in events:
        try:
            run_event(st, e, approver)
        except Exception as ex:  # 한 건이 실패해도 기록하고 계속
            st.log("decision", event_id=e["event_id"], at=e["at"], decision="error", reason=f"{type(ex).__name__}: {ex}"[:400],
                   evidence=[], item_ids=[], by="error", observed={})
            print(f"  {e['event_id']} ERROR {type(ex).__name__}: {str(ex)[:200]}", file=sys.stderr, flush=True)
    from .render import render_run
    out = render_run(st)
    print(f"결과: {out}")
    return st


if __name__ == "__main__":
    main()
