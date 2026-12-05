"""실시간 모드: 폴더에 파일이 도착하면 그 순간을 이벤트로 처리한다(파일 도착 이벤트).

  python -m app.watch --inbox inbox/ [--profile default] [--run-id live]

inbox/ 에 공지·메일 본문을 .md/.txt/.eml 로 저장하면(메일 앱 규칙, LMS 알림 저장, 직접 복사 등)
몇 초 안에 조교가 원문을 읽고 판단한다. 현재 시각은 실제 시각, 승인은 터미널에서 직접(y/n/e).
상태는 var/<run-id>/ 에 계속 쌓이므로 껐다 켜도 장부·기록이 이어진다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import shutil
import time
from pathlib import Path

from .agent import run_event
from .config import DATA, VAR, load_dotenv
from .render import render_run
from .replay import interactive_approver
from .store import State


def guess_channel(text: str, name: str) -> str:
    head = text[:300]
    if "보낸 사람" in head or "From:" in head or name.endswith(".eml"):
        return "mail"
    if "LearnUs" in head:
        return "lms"
    if "캘린더" in head:
        return "calendar"
    return "file"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--inbox", default="inbox")
    ap.add_argument("--profile", default="default")
    ap.add_argument("--run-id", default="live")
    ap.add_argument("--interval", type=float, default=3.0)
    a = ap.parse_args(argv)
    load_dotenv()
    inbox = Path(a.inbox)
    inbox.mkdir(parents=True, exist_ok=True)
    run_dir = VAR / a.run_id
    st = State(run_dir) if (run_dir / "log.jsonl").exists() else State.create(a.run_id, a.profile)
    done = {r.get("source") for r in st.logs("event")}
    print(f"감시 중: {inbox.resolve()} → var/{a.run_id} (Ctrl+C 로 종료)")
    n = sum(1 for _ in st.logs("event"))
    while True:
        for p in sorted(inbox.glob("*")):
            if p.suffix.lower() not in (".md", ".txt", ".eml") or not p.is_file():
                continue
            rel = f"live/{p.name}"
            if rel in done:
                continue
            dst = DATA / rel  # 원문 보관소(읽기 전용 작업 공간으로 연결됨)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
            text = dst.read_text(encoding="utf-8", errors="replace")
            n += 1
            ev = {"event_id": f"L{n:03d}", "at": dt.datetime.now().strftime("%Y-%m-%dT%H:%M"),
                  "channel": guess_channel(text, p.name), "title": p.stem, "source": rel}
            print(f"\n[도착] {p.name} → {ev['event_id']} ({ev['channel']})")
            run_event(st, ev, interactive_approver)
            done.add(rel)
            render_run(st)
            print(f"보고서: {run_dir / 'out' / 'report.html'}")
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
