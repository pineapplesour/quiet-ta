"""에이전트가 기억하는 상태(할 일 장부·캘린더·알림·결정 기록)를 파일로 보관한다.

한 번의 재생(replay)은 var/<run_id>/ 아래에 독립된 상태를 가진다.
  profile.json        사용자 대상·목표·선호·이력
  tracker.json        과제·시험 장부(변경 이력 포함)
  calendar.json       사용자 캘린더(승인 후에만 바뀜)
  log.jsonl           모든 기록(이벤트, 결정, 알림, 승인 요청·결과, 외부 실행)
  ws/sources/         지금까지 도착한 원문(에이전트가 read_file 로 읽음, 쓰기 금지)
  ws/drafts/          에이전트가 만든 초안·체크리스트
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import threading
from pathlib import Path
from typing import Any

from .config import DATA, VAR

EVENTS_FILE = DATA / "events" / "week.jsonl"


def now_iso() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def parse(ts: str) -> dt.datetime:
    return dt.datetime.fromisoformat(ts)


def load_events(path: Path = EVENTS_FILE) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def text_hash(t: str) -> str:
    norm = "".join(t.split())
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


_LOCKS: dict[str, threading.RLock] = {}


class State:
    def __init__(self, run_dir: Path):
        self.dir = Path(run_dir)
        self.ws = self.dir / "ws"
        # 모델이 도구를 한 번에 여러 개 부르면 스레드에서 동시에 돈다. 상태 파일 읽기-고치기-쓰기를 한 줄로 세운다.
        self.lock = _LOCKS.setdefault(str(self.dir.resolve()), threading.RLock())

    # ---------- 생성 ----------
    @classmethod
    def create(cls, run_id: str, profile_id: str = "default") -> "State":
        d = VAR / run_id
        if d.exists():
            shutil.rmtree(d)
        (d / "ws" / "sources").mkdir(parents=True)
        (d / "ws" / "drafts").mkdir(parents=True)
        st = cls(d)
        prof = json.loads((DATA / "profiles" / f"{profile_id}.json").read_text(encoding="utf-8"))
        tracker = json.loads((DATA / "initial" / "tracker.json").read_text(encoding="utf-8"))
        cal = json.loads((DATA / "initial" / "calendar.json").read_text(encoding="utf-8"))
        for item_id, patch in (prof.get("state_overrides", {}).get("tracker") or {}).items():
            for it in tracker:
                if it["id"] == item_id:
                    it.update(patch)
        st._w("profile.json", prof)
        st._w("tracker.json", tracker)
        st._w("calendar.json", cal)
        st._w("calendar_initial.json", cal)
        st._w("tracker_initial.json", tracker)
        (d / "log.jsonl").write_text("", encoding="utf-8")
        # 재생 시작 전에 이미 있던 원문(이벤트가 가리키지 않는 원문)을 넣어 둔다
        event_sources = {e["source"] for e in load_events() if e.get("source")}
        for p in (DATA / "sources").rglob("*.md"):
            rel = p.relative_to(DATA).as_posix()
            if rel not in event_sources:
                st.arrive(rel)
        return st

    def arrive(self, rel_source: str) -> Path:
        """원문 하나가 '도착'한다: 작업 공간에 하드링크(실패하면 복사)."""
        src = DATA / rel_source
        dst = self.ws / rel_source
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)
        return dst

    # ---------- 파일 ----------
    def _r(self, name: str) -> Any:
        return json.loads((self.dir / name).read_text(encoding="utf-8"))

    def _w(self, name: str, obj: Any) -> None:
        tmp = self.dir / f"{name}.{threading.get_ident()}.tmp"
        tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.dir / name)

    @property
    def profile(self) -> dict:
        return self._r("profile.json")

    @property
    def tracker(self) -> list[dict]:
        return self._r("tracker.json")

    def save_tracker(self, t: list[dict]) -> None:
        self._w("tracker.json", t)

    @property
    def calendar(self) -> list[dict]:
        return self._r("calendar.json")

    def save_calendar(self, c: list[dict]) -> None:
        self._w("calendar.json", c)

    # ---------- 기록 ----------
    def log(self, kind: str, **rec: Any) -> dict:
        rec = {"kind": kind, "logged_at": now_iso(), **rec}
        with self.lock, (self.dir / "log.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    def logs(self, kind: str | None = None) -> list[dict]:
        p = self.dir / "log.jsonl"
        out = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        return [r for r in out if kind is None or r["kind"] == kind]

    def notifications(self) -> list[dict]:
        """알림의 현재 상태: queued → delivered 로 바뀔 수 있다."""
        notes: dict[str, dict] = {}
        for r in self.logs():
            if r["kind"] == "notification":
                notes[r["id"]] = dict(r)
            elif r["kind"] == "notification_released" and r["id"] in notes:
                notes[r["id"]]["status"] = "released"
                notes[r["id"]]["released_by"] = r["by"]
        return list(notes.values())
