"""핵심 실행 기록을 docs/runs/ 로 내보낸다(사람이 읽는 md + 원본 추적 jsonl).

  python scripts/export_runs.py var/<기본 실행> var/<총무 프로필 실행>
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = [
    ("01-act-new-assignment", "E02", "행동", "새 과제 공지 → 장부 추가·알림·캘린더 추가 승인"),
    ("02-act-goal-conflict", "E06", "행동", "마감 정정이 '시험 전날 밤샘 금지' 목표와 충돌 → 대안 제시"),
    ("03-silent-duplicate", "E03", "침묵", "같은 공지의 학과 전달 메일 → 중복이라 침묵"),
    ("04-silent-resolved", "E05", "침묵", "이미 낸 과제의 마감 연장 → 해결 건이라 침묵"),
    ("05-hold-quiet-hours", "E07", "보류", "밤 11시 40분 고사실 변경 → 방해금지, 알림 대기·캘린더 제안 미룸"),
    ("06-act-morning-release", "E08", "행동", "아침 7시 → 대기 알림 전달·미룬 캘린더 수정 재제안 승인"),
    ("07-reject-email", "E11", "승인 거절", "팀 일정과 시험 충돌 → 팀장 메일 제안, 사용자 거절"),
    ("08-silent-after-reject", "E12", "침묵", "팀장 재촉 메일 → 거절 기록을 보고 다시 묻지 않음"),
    ("09-silent-no-info", "E14", "침묵", "'공지할 예정' 예고 → 확정 정보 없어 침묵"),
    ("10-act-correction", "E13", "행동", "정정의 정정(108호 → B108호) → 장부·캘린더 갱신 승인"),
]
CLUB_CASE = ("11-personalization-club-officer", "E04", "행동(총무 프로필)", "같은 동아리 메일을 동아리 총무 프로필로 → 알림·캘린더 제안")


def summarize(run: Path, eid: str) -> str:
    rows = [json.loads(l) for l in (run / "traces" / f"{eid}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    out = []
    ends = {r.get("call"): r for r in rows if r["kind"] == "tool_end" and r.get("call")}
    for r in rows:
        k = r["kind"]
        if k == "input":
            out.append(f"**입력 이벤트** `{json.dumps(r['event'], ensure_ascii=False)}`\n")
            if r.get("source_text"):
                out.append("**원문**\n\n```\n" + r["source_text"].strip() + "\n```\n")
        elif k == "tool_start":
            out.append(f"- 도구 호출 `{r['tool']}` 입력: `{str(r['input'])[:300]}`")
            e = ends.get(r.get("call"))
            if e:
                out.append(f"  - 결과: `{str(e['output'])[:300].replace(chr(10), ' ')}`")
        elif k == "tool_end" and not r.get("call"):
            out.append(f"  - 결과: `{str(r['output'])[:300].replace(chr(10), ' ')}`")
        elif k == "self_check":
            out.append(f"- **자기 점검(코드)** 장부-캘린더 불일치: {'; '.join(g['text'] for g in r['gaps'])}")
        elif k == "approval_request":
            out.append(f"- **승인 요청** `{r['tool']}` {json.dumps(r['args'], ensure_ascii=False)[:400]}")
        elif k == "approval_result":
            out.append(f"- **승인 결과** `{r['tool']}` → **{r['result']}** {r.get('message') or ''}")
        elif k == "decision":
            out.append(f"\n**최종 판단: {r['decision']}**\n\n이유: {r['reason']}\n\n근거: {', '.join(map(str, r.get('evidence', [])))}\n")
            fc = r.get("fact_check") or {}
            if fc.get("checked"):
                out.append(f"사실 점검: 알림 속 날짜·시각 {fc['checked']}개, 근거 없는 값 {[u['token'] for u in fc.get('unverified', [])] or '없음'}\n")
            if r.get("usage"):
                u = r["usage"]
                out.append(f"모델 호출 {u.get('llm_calls')}회, 입력 토큰 {u.get('input_tokens'):,}, 출력 토큰 {u.get('output_tokens'):,}\n")
    return "\n".join(out)


def main(base: Path, club: Path):
    d = ROOT / "docs" / "runs"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    idx = ["# 핵심 실행 기록", "", f"실행: `{base.name}`(기본 프로필), `{club.name}`(동아리 총무 프로필). 원본 추적은 같은 이름의 `.jsonl`.", "",
           "| # | 이벤트 | 유형 | 내용 |", "|---|---|---|---|"]
    for slug, eid, kind, desc in CASES + [CLUB_CASE]:
        run = club if slug.startswith("11") else base
        (d / f"{slug}.md").write_text(f"# {eid} {kind}: {desc}\n\n실행 `{run.name}`\n\n" + summarize(run, eid), encoding="utf-8")
        shutil.copy(run / "traces" / f"{eid}.jsonl", d / f"{slug}.jsonl")
        idx.append(f"| [{slug[:2]}]({slug}.md) | {eid} | {kind} | {desc} |")
    (d / "README.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
    # 전체 실행 결과물(보고서·일정표·ics·판단 요약·상태 로그)도 같이 둔다
    full = ROOT / "docs" / "example_run"
    if full.exists():
        shutil.rmtree(full)
    shutil.copytree(base / "out", full)
    shutil.copy(base / "log.jsonl", full / "log.jsonl")
    shutil.copytree(base / "ws" / "drafts", full / "drafts")
    print(d)


def export_eval_runs(runs: list[Path], note: dict | None = None):
    """채점에 쓴 모든 재생의 상태 로그·판단 요약·추적을 docs/eval_runs/ 에 그대로 둔다(뺀 실행 포함)."""
    d = ROOT / "docs" / "eval_runs"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    for r in runs:
        t = d / r.name
        t.mkdir()
        for f in ("log.jsonl", "profile.json", "meta.json", "tracker.json", "calendar.json"):
            if (r / f).exists():
                shutil.copy(r / f, t / f)
        if (r / "out" / "decisions.json").exists():
            shutil.copy(r / "out" / "decisions.json", t / "decisions.json")
        shutil.copytree(r / "traces", t / "traces")
    lines = ["# 채점에 쓴 재생 전체", "", "`python scripts/eval_decisions.py docs/eval_runs/<실행>` 으로 다시 채점할 수 있습니다.", ""]
    for r in runs:
        lines.append(f"- `{r.name}`: {(note or {}).get(r.name, '')}")
    (d / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
    if len(sys.argv) > 3:
        notes = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
        export_eval_runs([ROOT / "var" / k for k in notes], notes)
