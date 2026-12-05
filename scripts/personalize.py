"""개인화 확인: 같은 이벤트를 목표·선호·이력 중 하나만 바꾼 프로필로 재생하고 판단이 어떻게 달라지는지 비교한다.

  python scripts/personalize.py                # 3가지 변형 × 해당 이벤트만(빠름)
  python scripts/personalize.py --full         # 3가지 변형 × 일주일 16건 전부

각 변형은 바뀐 한 가지에 영향받는 이벤트(와 그 앞의 필요한 이벤트)만 재생한다.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.replay import main as replay  # noqa: E402

VARIANTS = {
    # 프로필 id: (무엇을 바꿨나, 재생할 이벤트)
    "club_officer": ("선호: 동아리 행사 알림을 받는다(동아리 총무)", "E04"),
    "hw4_not_submitted": ("이력: 공학수학(2) 과제4를 아직 내지 않았다", "E05"),
    "no_quiet_hours": ("선호: 방해금지 시간 없음", "E07,E08"),
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--base", default=None, help="--full 일 때 기본 프로필 전체 재생 결과(var/<run>)를 재사용")
    ap.add_argument("--parallel", action="store_true", help="변형 프로필 재생을 동시에(별도 프로세스)")
    a = ap.parse_args()
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    runs = []
    import subprocess
    procs = []
    for pid, (what, evs) in VARIANTS.items():
        for prof in ("default", pid):
            kind = 'base' if prof == 'default' else 'var'
            rid = f"{stamp}-pz{'full' if a.full else ''}-{pid}-{kind}"
            if a.full and a.base and prof == "default":
                runs.append((pid, prof, Path(a.base)))
                continue
            args = ["--profile", prof, "--run-id", rid] + ([] if a.full else ["--only", evs])
            if a.parallel:
                procs.append(subprocess.Popen([sys.executable, "-m", "app.replay", *args], cwd=ROOT,
                                              stdout=open(f"/tmp/{rid}.log", "w"), stderr=subprocess.STDOUT))
                runs.append((pid, prof, ROOT / "var" / rid))
            else:
                st = replay(args)
                runs.append((pid, prof, st.dir))
    for p in procs:
        p.wait()
    exp = json.loads((ROOT / "data" / "expected.json").read_text(encoding="utf-8"))["expected"]
    print("\n== 개인화 비교 ==")
    for pid, (what, evs) in VARIANTS.items():
        base = next(d for p, pr, d in runs if p == pid and pr == "default")
        var = next(d for p, pr, d in runs if p == pid and pr == pid)
        def decs(d):
            return {json.loads(l)["event_id"]: json.loads(l)["decision"] for l in (d / "log.jsonl").read_text().splitlines() if json.loads(l)["kind"] == "decision"}
        b, v = decs(base), decs(var)
        print(f"- {what}")
        if a.full:
            diff = sorted(e for e in set(b) | set(v) if b.get(e) != v.get(e))
            print(f"    전체 16건 중 판단이 달라진 이벤트: {diff}")
        for e in evs.split(","):
            ok = "기대대로" if (b.get(e) == exp["default"][e] and v.get(e) == exp[pid][e]) else "기대와 다름"
            print(f"    {e}: 기본 {b.get(e)} → 변형 {v.get(e)}  ({ok}; 기대 {exp['default'][e]} → {exp[pid][e]})")
