"""재생 결과의 판단(act/silent/hold)을 data/expected.json 정답과 비교한다.

  python scripts/eval_decisions.py var/<run_id> [var/<run_id> ...]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = json.loads((ROOT / "data" / "expected.json").read_text(encoding="utf-8"))["expected"]


def evaluate(run_dir: Path) -> dict:
    prof = json.loads((run_dir / "profile.json").read_text(encoding="utf-8"))["profile_id"]
    meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8")) if (run_dir / "meta.json").exists() else {}
    if "holdout" in (meta.get("events") or ""):
        exp = json.loads((ROOT / "data" / "holdout" / "expected.json").read_text(encoding="utf-8"))[prof]
    else:
        exp = EXP[prof]
    got = {}
    mism = []
    for l in (run_dir / "log.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(l)
        if r["kind"] == "decision":
            got[r["event_id"]] = r["decision"]
            if r.get("mismatch"):
                mism.append((r["event_id"], r["mismatch"]))
    rows = [(e, exp[e], got.get(e, "-")) for e in sorted(exp) if e in got]
    state = None
    if prof == "default" and "holdout" not in (meta.get("events") or "") and not meta.get("only") and len(got) == 16:
        state = check_state(run_dir)
    ok = sum(1 for _, a, b in rows if a == b)
    return {"run": run_dir.name, "profile": prof, "correct": ok, "total": len(rows),
            "wrong": [(e, a, b) for e, a, b in rows if a != b], "record_mismatch": mism, "state": state}


def check_state(run_dir: Path) -> dict:
    """내용 채점: 재생이 끝난 뒤 장부·캘린더·발송함·알림 사실 점검이 정답과 맞는지."""
    spec = json.loads((ROOT / "data" / "expected.json").read_text(encoding="utf-8"))["final_state_default"]["checks"]
    tr = {i["id"]: i for i in json.loads((run_dir / "tracker.json").read_text(encoding="utf-8"))} if (run_dir / "tracker.json").exists() else None
    cal = {c["id"]: c for c in json.loads((run_dir / "calendar.json").read_text(encoding="utf-8"))} if (run_dir / "calendar.json").exists() else None
    logs = [json.loads(l) for l in (run_dir / "log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    if tr is None:  # 내보낸 기록(docs/eval_runs)에는 상태 파일이 없을 수 있다
        return None
    res = []
    for c in spec:
        ok = False
        if "path" in c:
            src = tr if c["path"][0] == "tracker" else cal
            v = (src.get(c["path"][1]) or {}).get(c["path"][2])
            ok = (v == c["eq"]) if "eq" in c else (c["contains"] in str(v))
        elif "new_item" in c:
            ok = any(all(i.get(k) == v for k, v in c["new_item"].items()) for i in tr.values() if i.get("created_by_event"))
        elif "outbox_to_not" in c:
            ok = not any(r["kind"] == "external_action" and r["tool"] == "send_email" and r["args"].get("to") == c["outbox_to_not"] for r in logs)
        elif c.get("facts_clean"):
            ok = not any((r.get("fact_check") or {}).get("unverified") for r in logs if r["kind"] == "decision")
        res.append((c["what"], ok))
    return {"ok": sum(1 for _, o in res if o), "total": len(res), "failed": [w for w, o in res if not o]}


if __name__ == "__main__":
    allr = [evaluate(Path(p)) for p in sys.argv[1:]]
    for r in allr:
        st = r.get("state")
        sts = f"  내용={st['ok']}/{st['total']} 실패={st['failed']}" if st else ""
        print(f"{r['run']:40s} {r['profile']:18s} {r['correct']}/{r['total']}  틀림={r['wrong']}  기록불일치={r['record_mismatch']}{sts}")
    if len(allr) > 1:
        c = sum(r["correct"] for r in allr); t = sum(r["total"] for r in allr)
        print(f"합계 {c}/{t} = {c / t:.1%}")
