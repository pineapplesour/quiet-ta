"""설명서(10쪽) HTML·PDF 만들기. 숫자는 전부 실행 기록에서 계산한다.

  ~/miniconda3/bin/python3 scripts/build_docs.py var/<대표 실행> var/<반복 실행들...> --pz var/<개인화 실행 접두>
결과: docs/설명서_조용한조교_박형빈.html / .pdf
"""
import argparse
import glob
import html
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from eval_decisions import evaluate  # noqa: E402

E = html.escape
WD = "월화수목금토일"
L = {"act": "행동", "silent": "침묵", "hold": "보류"}


def logs(run):
    return [json.loads(l) for l in (Path(run) / "log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def fmt(ts):
    from datetime import datetime
    d = datetime.fromisoformat(ts)
    return f"{d.month}/{d.day}({WD[d.weekday()]}) {d.strftime('%H:%M')}"


CSS = """
@page{size:A4;margin:0}
*{box-sizing:border-box}body{margin:0;font-family:Pretendard,"Noto Sans CJK KR","Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:#191f28;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:210mm;height:297mm;padding:16mm 16mm 14mm;position:relative;page-break-after:always;overflow:hidden}
.pn{position:absolute;bottom:8mm;right:16mm;font-size:9pt;color:#8b95a1}.hd{position:absolute;top:7mm;left:16mm;font-size:8.5pt;color:#8b95a1}
h1{font-size:25pt;letter-spacing:-.5px;margin:0 0 6mm;line-height:1.3}h2{font-size:16pt;margin:0 0 4mm;letter-spacing:-.3px}h3{font-size:11.5pt;margin:5mm 0 2mm}
p,li{font-size:10pt;line-height:1.65;margin:0 0 2.2mm}ul{padding-left:5mm;margin:0 0 2mm}
table{border-collapse:collapse;width:100%;font-size:8.8pt;margin:2mm 0}th,td{border-bottom:1px solid #e5e8eb;padding:1.6mm 1.8mm;text-align:left;vertical-align:top;line-height:1.45}th{background:#f2f4f6;font-weight:700}
.box{background:#f2f4f6;border-radius:4mm;padding:4mm 5mm;margin:3mm 0}.blue{background:#e8f3ff}
.k{display:flex;gap:3mm;margin:4mm 0}.k div{flex:1;background:#f2f4f6;border-radius:4mm;padding:4mm}.k b{display:block;font-size:22pt;letter-spacing:-1px}.k span{font-size:8.5pt;color:#6b7684}
.b{display:inline-block;border-radius:99px;padding:0 2.2mm;font-size:8pt;font-weight:700}.act{background:#e8f3ff;color:#2272eb}.silent{background:#e5e8eb;color:#4e5968}.hold{background:#fff3e0;color:#e07b00}
code,pre{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:8.3pt}pre{background:#f9fafb;border:1px solid #e5e8eb;border-radius:3mm;padding:3mm;white-space:pre-wrap;line-height:1.45;margin:2mm 0}
img{max-width:100%;border-radius:3mm;border:1px solid #e5e8eb}.mut{color:#6b7684;font-size:8.8pt}.ok{color:#03b26c;font-weight:700}.ng{color:#f04452;font-weight:700}
.sm th,.sm td{padding:.55mm 1.6mm;font-size:7.8pt}.sm2 p,.sm2 li{font-size:9pt;line-height:1.5;margin-bottom:1.2mm}pre.tight{font-size:7.6pt;line-height:1.38}
.two{display:grid;grid-template-columns:1fr 1fr;gap:5mm}
"""


def build(rep, reps, pz_runs, holdout=(), pzfull=()):
    lg = logs(rep)
    decs = [r for r in lg if r["kind"] == "decision"]
    cnt = {k: sum(1 for d in decs if d["decision"] == k) for k in L}
    evs = {r["event_id"]: r for r in lg if r["kind"] == "event"}
    notes = [r for r in lg if r["kind"] == "notification"]
    appr = [r for r in lg if r["kind"] == "approval_result"]
    ext = [r for r in lg if r["kind"] == "external_action"]
    blocked = [r for r in lg if r["kind"] == "notification_blocked"]
    tin = sum((d.get("usage") or {}).get("input_tokens", 0) for d in decs)
    tout = sum((d.get("usage") or {}).get("output_tokens", 0) for d in decs)
    calls = sum((d.get("usage") or {}).get("llm_calls", 0) for d in decs)
    evals = [evaluate(Path(r)) for r in reps]
    corr = sum(e["correct"] for e in evals)
    tot = sum(e["total"] for e in evals)
    wrong_all = [(e["run"], w) for e in evals for w in e["wrong"]]
    st_ok = sum(e["state"]["ok"] for e in evals if e.get("state"))
    st_tot = sum(e["state"]["total"] for e in evals if e.get("state"))
    meta = json.loads((Path(rep) / "meta.json").read_text(encoding="utf-8")) if (Path(rep) / "meta.json").exists() else {}
    codever = meta.get("code_version", "?")
    exp = json.loads((ROOT / "data" / "expected.json").read_text(encoding="utf-8"))["expected"]
    # 이벤트별 반복 일치
    per = {}
    for r in reps:
        for d in logs(r):
            if d["kind"] == "decision":
                per.setdefault(d["event_id"], []).append(d["decision"])
    pz = []
    for pid, what, ev in [("club_officer", "선호: 동아리 행사·회의 알림을 받는다(동아리 총무)", "E04"),
                          ("hw4_not_submitted", "이력: 공학수학(2) 과제4 미제출", "E05"),
                          ("no_quiet_hours", "선호: 방해금지 시간 없음", "E07")]:
        base = [r for r in pz_runs if f"pz-{pid}-base" in r]
        var = [r for r in pz_runs if f"pz-{pid}-var" in r]
        def dd(runs):
            out = []
            for r in runs:
                for d in logs(r):
                    if d["kind"] == "decision" and d["event_id"] == ev:
                        out.append(d)
            return out
        pz.append((pid, what, ev, dd(base), dd(var)))

    P = []
    pg = [0]

    def page(body, hd="조용한 조교 · 설명서"):
        pg[0] += 1
        P.append(f"<section class=page><div class=hd>{E(hd)}</div>{body}<div class=pn>{pg[0]} / 10</div></section>")

    # 1 표지
    page(f"""<div style="margin-top:28mm"><div class=mut>2026 LangChain Personal Agent Hackathon 출품 설명서</div>
<h1 style="font-size:34pt;margin-top:4mm">조용한 조교<br><span style="font-size:17pt;color:#4e5968">기말 주간, 새 사실이 생길 때만 말을 거는 대학생 학사 비서</span></h1>
<table style="width:auto;font-size:10.5pt;margin:6mm 0"><tr><th>작품명</th><td>조용한 조교 (Quiet TA)</td></tr><tr><th>팀명</th><td>hbinpark (1인 팀)</td></tr>
<tr><th>참가자</th><td>박형빈 · 연세대학교 의공학부 2학년</td></tr><tr><th>만든 것</th><td>LangChain Deep Agents(deepagents 0.7.44) 퍼스널 에이전트 + 로컬 이벤트 재생기 + 판단 채점·개인화 비교 스크립트</td></tr>
<tr><th>소스</th><td>README.md · 예제 데이터 data/ · 실행 기록 docs/runs/</td></tr></table>
<div class=k><div><b>{len(decs)}</b><span>일주일 동안 들어온 이벤트</span></div><div><b>{cnt['act']}</b><span>사용자에게 말을 건 이벤트</span></div><div><b>{cnt['silent'] + cnt['hold']}</b><span>침묵·보류한 이벤트</span></div><div><b>{corr}/{tot}</b><span>기대 판단 일치(반복 {len(reps)}회)</span></div></div>
<div class="box blue"><p style="margin:0"><b>한 줄 요약.</b> LearnUs 공지·학과 메일·조교 메일·강의자료 업로드·팀 공유 캘린더 변경이 올 때마다, 에이전트가 원문과 지금까지의 장부·캘린더·판단 기록을 직접 읽고 사용자의 목표·선호·이력에 비추어 <b>행동 / 침묵 / 보류</b>를 고릅니다. 캘린더 수정·메일 발송은 승인 후에만 실행되고, 모든 판단의 입력·근거·도구 호출·결과가 남습니다.</p></div>
<p class=mut>이 문서의 숫자는 모두 대표 실행 <code>{E(Path(rep).name)}</code>와 반복 실행 {len(reps)}회의 기록(log.jsonl, traces/*.jsonl)에서 계산했습니다. 모델: claude-haiku-5-5. 기록을 만든 코드: 커밋 <code>{E(codever)}</code>(각 실행의 meta.json에 남음).</p></div>""")

    # 2 문제와 사용 전후
    page(f"""<h2>1. 해결하는 문제와 사용 전후</h2>
<p><b>누구의 수고인가.</b> 학기 말 대학생은 과목마다 다른 경로로 공지를 받습니다. LearnUs 게시판, 학과사무실이 다시 보내는 전달 메일, 조교 메일, 강의자료 업로드, 팀플 공유 캘린더. 같은 내용이 두세 번 오고, 이미 낸 과제의 마감이 바뀌었다는 공지가 오고, 홍보 메일이 섞입니다. 그 사이의 <b>고사실 변경, 정정의 정정, 시험 시간과 겹치는 팀 일정</b>을 놓치면 바로 성적에 영향을 줍니다.</p>
<p><b>기존 방법의 한계.</b> 앱 알림을 다 켜면 하루 수 건의 알림 중 대부분이 할 일과 무관합니다. 다 끄면 중요한 변경을 놓칩니다. 단순 키워드 필터는 "학과 전달 메일 = 이미 본 공지"나 "제출 끝난 과제의 마감 연장 = 할 일 없음"을 구분하지 못합니다. 원문과 내 장부를 비교해야 알 수 있는 일입니다.</p>
<h3>사용 전 / 사용 후 (예제 일주일 기준)</h3>
<table><tr><th style="width:24%"></th><th>사용 전</th><th>조용한 조교 사용 후</th></tr>
<tr><td>받는 것</td><td>이벤트 {len(decs)}건을 모두 직접 열어 보고 판단</td><td>알림 {sum(1 for n in notes if n['status']=='delivered')}건(대기 후 전달 포함) + 승인 요청 {sum(1 for a in appr if a['result'] in ('approved','rejected','edited'))}건. 나머지 {cnt['silent']}건은 장부만 고치고 침묵</td></tr>
<tr><td>중복 공지</td><td>학과 전달 메일·리마인더를 또 읽음</td><td>원문·장부·기록을 비교해 같은 내용이면 침묵(E03, E09)</td></tr>
<tr><td>이미 끝난 일</td><td>낸 과제의 연장 공지에도 신경 씀</td><td>제출 이력을 보고 침묵, 장부 마감만 갱신(E05, E15, E16)</td></tr>
<tr><td>정정·재정정</td><td>어느 공지가 최신인지 직접 대조</td><td>장부에 이전 값 → 새 값과 근거 원문을 남기고, 일정표에 취소선으로 표시(E13)</td></tr>
<tr><td>목표와 부딪힘</td><td>마감이 시험 전날 밤으로 밀린 걸 나중에 깨달음</td><td>정정 공지 즉시 "공학수학 기말 전날 밤"이라고 짚고 원래 날짜 제출을 권함(E06)</td></tr>
<tr><td>밤늦은 공지</td><td>밤 11시 40분 알림에 깸</td><td>방해금지 시간엔 아침 7시 대기열로, 캘린더 수정 제안도 아침에(E07→E08)</td></tr>
<tr><td>다른 사람과 충돌</td><td>팀 일정과 시험이 겹친 걸 직접 찾고 답장</td><td>충돌 근거를 담은 승인 요청으로 답장 초안을 제안. 사용자가 거절하면 다시 묻지 않음(E11→E12)</td></tr>
<tr><td>바로 쓸 결과</td><td>-</td><td>변경점이 표시된 기말 주간 일정표, 승인된 변경만 담은 calendar.ics, 근거가 붙은 시험 준비 체크리스트</td></tr></table>
<p class=mut>"사용 전" 열은 같은 이벤트를 사람이 직접 처리한다고 가정한 서술이며 사용자 실험 수치가 아닙니다.</p>""")

    # 3 사용자 정의, 이벤트, 결과
    prof = json.loads((Path(rep) / "profile.json").read_text(encoding="utf-8"))
    rows = "".join(f"<tr><td>{E(e['event_id'])}</td><td>{E(fmt(e['at']))}</td><td>{E(e['channel'])}</td><td>{E(e['title'])}</td><td><span class='b {exp['default'][e['event_id']]}'>{L[exp['default'][e['event_id']]]}</span></td></tr>"
                   for e in [json.loads(l) for l in (ROOT / 'data/events/week.jsonl').read_text(encoding='utf-8').splitlines()])
    page(f"""<h2>2. 사용자, 입력, 결과</h2>
<div class="two sm2"><div><h3>사용자(프로필 data/profiles/default.json)</h3>
<p><b>대상</b> {E(prof['user'])}</p><p><b>목표</b> {E(prof['goal'])}</p>
<p><b>선호</b></p><ul>{''.join(f'<li>{E(x)}</li>' for x in prof['preferences'])}</ul>
<p><b>이력</b></p><ul>{''.join(f"<li>{E(h['date'])} {E(h['note'])}</li>" for h in prof['history'])}</ul></div>
<div><h3>입력: 로컬 이벤트 재생(data/events/week.jsonl)</h3>
<p>12/7(월)~12/11(금) 이벤트 16건. 채널 5종: LearnUs 공지(lms), 메일(mail), 강의자료 업로드(file), 공유 캘린더 변경(calendar), 예약 시각(schedule). 이벤트가 도착하면 원문이 작업 공간 <code>/sources/</code>에 생기고, 에이전트는 그 시점까지 도착한 원문만 읽을 수 있습니다.</p>
<h3>결과(var/&lt;run&gt;/out/)</h3><ul><li><b>변경점 표시 일정표</b> report.html·schedule.md: 이전 값 취소선 → 새 값, 근거 원문 경로</li><li><b>calendar.ics</b>: 승인된 변경만 반영, 캘린더 앱으로 가져오기</li><li><b>알림·초안</b>: 결론 한 줄 + 근거, 시험 준비 체크리스트(/drafts/)</li><li><b>추적</b>: traces/E**.jsonl, log.jsonl</li></ul></div></div>
<h3>이벤트 16건과 기대 판단(data/expected.json)</h3>
<table class=sm><tr><th>id</th><th>시각</th><th>채널</th><th>내용</th><th>기대</th></tr>{rows}</table>
<p class=mut>기대 판단은 실행 전에 사람이 정한 정답입니다. act = 알림을 보내거나 외부 행동을 제안함(거절돼도 act), silent = 사용자에게 아무것도 보내지 않음(장부 갱신은 가능), hold = 전달·실행을 미룸.</p>""")

    # 4 구조
    page("""<h2>3. 구조</h2>
<pre class=tight>이벤트(lms · mail · file · calendar · schedule)  ── data/events/week.jsonl 를 시각 순서로 재생
   │ 원문 도착 → 작업 공간 /sources/ (FilesystemBackend, 쓰기 금지 권한)
   ▼
[코드 관문] 글자까지 같은 원문을 이미 처리했으면 모델을 부르지 않고 침묵 기록
   ▼
[Deep Agent]  create_deep_agent(model, tools, system_prompt, backend, permissions, interrupt_on, checkpointer)
   ① 원문 확인    read_file · grep                          (Deep Agents 기본 파일 도구)
   ② 이전 상태    get_profile · list_items · get_calendar · search_history · list_pending
   ③ 새 사실?     중복 / 해결 건 / 예고 / 선호상 제외 → 침묵
   ④ 행동         upsert_item(장부) · notify_user(알림) · write_file(/drafts/ 초안)
                  calendar_add · calendar_update · send_email  ← interrupt_on: 승인 전엔 실행 안 됨
   ⑤ record_decision(act | silent | hold, 이유, 근거)
   ▼
[코드 통제]  방해금지 시간: 알림 → 대기열, 승인 요청 → 사용자에게 보이지 않게 미룸(deferred)
            중복 알림 차단: 72시간 안, 같은 항목 + 문장 유사도 0.55 이상(이번에 장부 값이 바뀐 항목은 예외)
            보내기 전 사실 점검: 알림 속 날짜·시각이 원문·장부·캘린더에 없으면 보내지 않고 되돌림
            판단 기록 누락 → 보류로 기록 / 기록과 실제 행동(알림·제안) 불일치 → 표시
   ▼
[기록]  log.jsonl(상태 변화) · traces/E**.jsonl(입력·원문·모델 응답·도구 입출력·승인·판단·토큰) · (선택) LangSmith
   ▼
render.py → report.html · schedule.md · calendar.ics · decisions.json</pre>
<h3>왜 이렇게 나눴나</h3>
<ul class=sm2><li><b>판단은 에이전트, 안전장치는 코드.</b> 무엇이 새 사실인지는 원문과 장부를 읽어야 알 수 있어 Deep Agent가 맡습니다. 반대로 "밤에 깨우지 않는다", "같은 알림을 두 번 보내지 않는다", "외부 행동은 승인 후"는 모델이 잊어도 지켜져야 하므로 도구 안과 재생기에서 코드로 강제합니다.</li>
<li><b>이벤트마다 새 스레드, 기억은 장부와 기록.</b> 대화 기록을 늘리지 않고, 장부(tracker.json)·캘린더·판단 기록(log.jsonl)을 읽기 도구로 조회합니다. 그래서 한 이벤트의 판단 근거가 항상 같은 형태로 남고, 프로필·이력만 바꿔 같은 이벤트를 다시 돌릴 수 있습니다.</li>
<li><b>원문은 읽기 전용.</b> FilesystemPermission으로 /sources/** 쓰기를 막아, 에이전트가 근거를 고칠 수 없습니다. 에이전트가 쓰는 곳은 /drafts/ 뿐입니다.</li>
<li><b>모델 교체 가능.</b> 기본 claude-haiku-5-5, <code>QTA_MODEL=openai:gpt-5.5</code>처럼 바꾸면 langchain init_chat_model로 다른 공급자를 씁니다.</li></ul>
<h3>도구 11개(app/tools.py)</h3>
<table class=sm><tr><th>종류</th><th>도구</th><th>하는 일</th></tr>
<tr><td>읽기</td><td>get_profile, list_items, get_calendar, search_history, list_pending (+read_file, grep)</td><td>프로필·장부·캘린더·지난 판단과 승인/거절·대기열, 원문</td></tr>
<tr><td>내부 기록</td><td>upsert_item</td><td>장부 갱신, 바뀐 값마다 이전→이후·근거 원문·이벤트 id 저장</td></tr>
<tr><td>알림</td><td>notify_user</td><td>방해금지·중복 차단을 코드가 판정</td></tr>
<tr><td>외부(승인)</td><td>calendar_add, calendar_update, send_email</td><td>interrupt_on 으로 승인/수정/거절</td></tr>
<tr><td>판단</td><td>record_decision</td><td>act/silent/hold + 이유 + 근거</td></tr></table>""")

    # 5 Deep Agents 단계: E06 실제 추적
    tr = [json.loads(l) for l in (Path(rep) / "traces" / "E06.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    steps = []
    for r in sorted(tr, key=lambda r: r.get("t", 0)):
        if r["kind"] == "tool_start":
            steps.append(f"<tr><td>{r['t']}s</td><td><code>{E(r['tool'])}</code></td><td>{E(str(r['input'])[:170])}</td></tr>")
    dec6 = next(d for d in decs if d["event_id"] == "E06")
    a6 = [a for a in appr if a["event_id"] == "E06"]
    cal6 = (f"④ 연결된 캘린더 일정(CAL-04) 수정을 승인 요청으로 올려 결과(<b>{ {'approved': '승인', 'rejected': '거절', 'edited': '수정 승인', 'deferred': '미룸'}[a6[0]['result']] }</b>)를 확인하고" if a6
            else "④ (이 실행에서는 캘린더 수정 제안 없이)")
    sc6 = "불일치 없음" if not dec6.get("self_check") else f"불일치 {len(dec6['self_check'])}건을 되돌림"
    n6 = [n for n in notes if n["event_id"] == "E06"]
    page(f"""<h2>4. Deep Agents가 수행한 단계 - 실제 추적 E06</h2>
<p>화요일 13:00, 생체역학 조교의 정정 공지 "최종 보고서 마감은 12/14(월)이 아니라 12/15(화) 23:59"가 도착했을 때 에이전트가 실제로 부른 도구 순서입니다(<code>docs/runs/02-act-goal-conflict.jsonl</code>).</p>
<table><tr><th style="width:9%">경과</th><th style="width:19%">도구</th><th>입력(앞부분)</th></tr>{''.join(steps)}</table>
<div class=box><p><b>최종 판단</b> <span class='b {dec6['decision']}'>{L[dec6['decision']]}</span> {E(dec6['reason'])}</p>
{''.join(f"<p><b>보낸 알림</b> {E(n['message'])}<br><span class=mut>근거 {E(n['evidence'])}</span></p>" for n in n6)}</div>
<p>단계를 나누면 다음과 같습니다. ① <code>read_file</code>로 원문 전체를 읽고 ② 프로필(목표 "시험 전날 밤 마감 금지")과 장부(기존 마감 12/14, 시험 일정)를 함께 조회한 뒤 ③ 정정된 값을 장부에 반영하고(이전 값과 근거 원문이 변경 이력에 남음) {cal6} ⑤ 새 마감 12/15 밤이 12/16 13:00 공학수학 기말 전날이라는 점을 목표와 대조해 알림에 적고 ⑥ 판단을 기록합니다. 판단을 마친 뒤 코드가 장부와 캘린더를 대조해 어긋나면 에이전트에게 되돌려 한 번 더 판단하게 합니다(자기 점검, 이 실행의 E06에서는 {sc6}). 단순 일정 동기화라면 "마감 하루 연장"으로 끝났을 변화를, 사용자의 목표를 근거로 "원래 날짜에 끝내라"는 다음 단계로 바꾼 것이 이 작품이 노리는 지점입니다.</p>""")

    # 6 판단 정확성
    trs = ""
    for e in sorted(exp["default"]):
        got = per.get(e, [])
        ok = sum(1 for g in got if g == exp["default"][e])
        trs += f"<tr><td>{e}</td><td>{E(evs[e]['title']) if e in evs else ''}</td><td><span class='b {exp['default'][e]}'>{L[exp['default'][e]]}</span></td><td>{' '.join(f'<span class=\"b {g}\">{L.get(g, g)}</span>' for g in got)}</td><td class={'ok' if ok == len(got) else 'ng'}>{ok}/{len(got)}</td></tr>"
    wl = "".join(f"<li><code>{E(r)}</code> {E(w[0])}: 기대 {L.get(w[1], w[1])}, 실제 {L.get(w[2], w[2])}</li>" for r, w in wrong_all) or "<li>없음</li>"
    hold_html = ""
    if holdout:
        hev = [evaluate(Path(r)) for r in holdout]
        hexp = json.loads((ROOT / "data" / "holdout" / "expected.json").read_text(encoding="utf-8"))
        hper = {}
        for r in holdout:
            for d in logs(r):
                if d["kind"] == "decision":
                    hper.setdefault(d["event_id"], []).append(d["decision"])
        hc = sum(e["correct"] for e in hev); ht = sum(e["total"] for e in hev)
        cells = "".join(f"<tr><td>{k}</td><td>{E(hexp['_why'].get(k, ''))[:60]}</td><td><span class='b {v}'>{L[v]}</span></td><td>{' '.join(f'<span class=\"b {g}\">{L.get(g, g)}</span>' for g in hper.get(k, []))}</td></tr>"
                        for k, v in sorted(hexp["default"].items()))
        hold_html = (f"<h3>처음 보는 주간(홀드아웃) {hc}/{ht} = {hc / ht:.0%}</h3><p style='font-size:8.5pt;margin:1mm 0'>개발에 쓰지 않은 이벤트 14건과 기대 판단을 <b>별도 모델(claude-opus-5-5) 세션</b>이 프로필·초기 장부만 보고 만들었습니다(에이전트 프롬프트·코드 비공개, data/holdout/). 최종 코드로 {len(holdout)}번 재생. 홀드아웃을 보고 판단 규칙을 고친 적은 없습니다(사실 점검 코드 버그 1건만 여기서 발견).</p>"
                     f"<table class=sm><tr><th>id</th><th>출제자가 적은 기대 이유</th><th>기대</th><th>실제</th></tr>{cells}</table>")
    page(f"""<h2>5. 판단 정확성 - 기대 판단과 비교</h2>
<p>같은 일주일(기본 프로필)을 처음부터 끝까지 {len(reps)}번 재생해, 이벤트마다 에이전트의 판단을 실행 전에 정한 기대 판단과 비교했습니다(<code>scripts/eval_decisions.py</code>).</p>
<div class=k><div><b>{corr}/{tot}</b><span>기대 판단 일치 ({corr / tot:.1%})</span></div><div><b>{st_ok}/{st_tot}</b><span>내용 채점(재생당 10항목)</span></div><div><b>{sum(len(e['record_mismatch']) for e in evals)}</b><span>판단 기록과 실제 행동 불일치</span></div></div>
<p class=mut style="margin:-2mm 0 1mm;font-size:8pt">내용 채점 실패: {E('; '.join(f"{e['run']} {', '.join(e['state']['failed'])}" for e in evals if e.get('state') and e['state']['failed']) or '없음')}. 재생 뒤 장부·캘린더·발송함·알림 사실 점검이 정답과 맞는지(data/expected.json 의 final_state_default).</p>
<table class=sm><tr><th>id</th><th>이벤트</th><th>기대</th><th>재생별 실제 판단</th><th>일치</th></tr>{trs}</table>
<p class=mut>틀린 경우: {'; '.join(f"{E(r)} {E(w[0])} 기대 {L.get(w[1], w[1])}→실제 {L.get(w[2], w[2])}" for r, w in wrong_all) or '없음'}. 반복 실행 {', '.join(E(Path(r).name) for r in reps)}. 고치기 전 실행을 포함한 모든 재생의 원본은 docs/eval_runs/ 에 있습니다.</p>
{hold_html}""")

    # 7 개인화
    prs = ""
    for pid, what, ev, b, v in pz:
        bd = " ".join(f"<span class='b {d['decision']}'>{L[d['decision']]}</span>" for d in b)
        vd = " ".join(f"<span class='b {d['decision']}'>{L[d['decision']]}</span>" for d in v)
        ok = all(d["decision"] == exp["default"][ev] for d in b) and all(d["decision"] == exp[pid][ev] for d in v) and b and v
        prs += f"<tr><td>{E(what)}</td><td>{ev}</td><td>{bd}</td><td>{vd}</td><td class={'ok' if ok else 'ng'}>{'기대대로' if ok else '다름'}</td></tr>"
    ex = []
    for pid, what, ev, b, v in pz:
        if v:
            ex.append(f"<p><b>{E(what)}</b> → {ev} <span class='b {v[-1]['decision']}'>{L[v[-1]['decision']]}</span> {E(v[-1]['reason'][:260])}</p>")
    full_html = ""
    if pzfull:
        base_d = {d["event_id"]: d["decision"] for d in decs}
        rows_f = ""
        for pid, run in pzfull:
            vd = {d["event_id"]: d["decision"] for d in logs(run) if d["kind"] == "decision"}
            diff = sorted(e for e in base_d if vd.get(e) != base_d[e])
            expd = sorted(e for e in exp[pid] if exp[pid][e] != exp["default"][e])
            rows_f += f"<tr><td>{E(pid)}</td><td>{', '.join(f'{e} {L[base_d[e]]}→{L.get(vd.get(e), vd.get(e))}' for e in diff) or '없음'}</td><td>{', '.join(expd)}</td><td class={'ok' if diff == expd else 'ng'}>{'일치' if diff == expd else '다름'}</td></tr>"
        full_html = f"<h3>일주일 전체(16건)를 다시 재생했을 때 달라진 이벤트</h3><table class=sm><tr><th>프로필</th><th>기본 대비 달라진 판단</th><th>달라져야 하는 이벤트</th><th></th></tr>{rows_f}</table><p class=mut>앞 이벤트의 이력이 쌓인 상태에서도 바뀐 한 가지에 해당하는 이벤트만 달라지는지 확인한 것입니다.</p>"
    page(f"""<h2>6. 개인화 - 하나만 바꾸면 행동이 달라진다</h2>
<p>기본 프로필에서 <b>목표·선호·이력 중 한 가지만</b> 바꾼 프로필 3개를 만들고(data/profiles/), 영향받는 이벤트를 기본 프로필과 나란히 재생했습니다(<code>scripts/personalize.py</code>). 코드와 프롬프트는 같고 프로필 파일만 다릅니다.</p>
<table><tr><th>바꾼 것</th><th>이벤트</th><th>기본 프로필</th><th>바꾼 프로필</th><th>결과</th></tr>{prs}</table>
{full_html}<h3>바꾼 프로필에서 에이전트가 남긴 이유</h3>{''.join(ex)}
<div class=box><p style="margin:0"><b>읽는 법.</b> 동아리 송년회 메일(E04)은 "동아리 알림 끔" 선호인 일반 회원에게는 침묵이지만, 행사 담당 총무에게는 알림이 됩니다. 과제4 마감 연장(E05)은 이미 낸 사람에게는 해결 건이라 침묵, 아직 안 낸 사람에게는 새 마감을 알리는 행동입니다. 밤 11시 40분 고사실 변경(E07)은 방해금지 선호가 있으면 아침까지 보류, 없으면 바로 알립니다.</p></div>""")

    # 8 통제·추적
    ap_rows = "".join(f"<tr><td>{a['event_id']}</td><td><code>{E(a['tool'])}</code></td><td>{E(json.dumps({k: v for k, v in a['args'].items() if k not in ('reason', 'evidence') and v is not None}, ensure_ascii=False)[:120])}</td><td>{E({'approved': '승인→실행', 'rejected': '거절→실행 안 함', 'deferred': '방해금지→미룸', 'edited': '수정 승인'}[a['result']])}{(' · ' + E(a['message'])) if a.get('message') and a['result'] == 'rejected' else ''}</td></tr>" for a in appr)
    sc_n = fc_c = fc_b = 0
    fl = []
    for r in reps:
        for d in logs(r):
            if d["kind"] == "decision":
                sc_n += 1 if d.get("self_check") else 0
                fc = d.get("fact_check") or {}
                fc_c += fc.get("checked", 0)
                fc_b += len(fc.get("unverified", []))
                fl += [f"{Path(r).name} {d['event_id']} {u['token'][1:]}" for u in fc.get("unverified", [])]
    fc_list = ", ".join(fl)
    rp_n = sum(len(json.loads(l).get("repaired_tool_args") or []) for r in reps for t in sorted((Path(r) / "traces").glob("*.jsonl"))
               for l in t.read_text(encoding="utf-8").splitlines() if '"repaired_tool_args"' in l)
    page(f"""<h2>7. 통제와 추적</h2>
<h3>승인이 필요한 외부 행동 (대표 실행의 모든 승인 요청)</h3>
<table><tr><th>이벤트</th><th>도구</th><th>내용</th><th>결과</th></tr>{ap_rows}</table>
<p>외부 행동 {len(appr)}건 요청 중 실제 실행 {len(ext)}건. 거절된 메일은 outbox에 없고, 거절 사유는 기록에 남아 다음 이벤트(E12)에서 <code>search_history</code>로 조회됩니다. 방해금지 시간에 올라온 제안은 재생기가 사용자에게 보여 주지 않고 "[미룸 - 거절 아님]" 메시지로 돌려보내며(deferred), 아침 이벤트에서 <code>list_pending</code>으로 다시 꺼냅니다. 사용자가 값을 고쳐 승인(edit)하면 고친 값으로 실행됩니다(E02: 마감 일정 시작을 20:00으로). 코드가 막은 알림 {len(blocked)}건(중복 {sum(1 for b in blocked if b.get('duplicate_of'))}, 보내기 전 사실 점검에서 근거 없는 날짜·시각 {sum(1 for b in blocked if b.get('unverified'))}).</p>
<p><b>코드 점검 4가지.</b> ① 자기 점검: 판단이 끝나면 장부와 캘린더를 대조해 어긋나면 에이전트에게 되돌림(반복 {len(reps)}회 중 {sc_n}건 발생). ② 사실 점검: 알림을 보내기 전에 코드가 날짜·시각을 원문·장부·캘린더와 대조해 근거 없는 값이 있으면 보내지 않고 되돌림(조교가 직접 권하는 시각은 <code>own_times_ok</code>로 명시). 판단 기록 때 다시 대조, 반복 실행 전체에서 {fc_c}개 확인, 근거 없는 값 {fc_b}개({E(fc_list) or '없음'}). ③ 판단 기록 누락·중복·불일치 표시. ④ 도구 인자 복구: 모델이 한 인자 값 안에 다음 인자의 태그를 섞어 보내 필수 인자가 빠지는 호출을 코드가 나눠 고침(반복 실행 전체 {rp_n}건, 추적의 <code>repaired_tool_args</code>).</p>
<h3>추적 기록의 모양(traces/E**.jsonl 한 줄 = 한 사건)</h3>
<pre>{{"kind":"input", "event":{{...}}, "source_text":"원문 전체"}}
{{"kind":"llm", "text":"...", "tool_calls":[{{"name":"read_file","args":{{...}}}}], "usage":{{"input_tokens":..,"output_tokens":..}}}}
{{"kind":"tool_start", "tool":"list_items", "input":"{{}}"}}   {{"kind":"tool_end", "output":"..."}}
{{"kind":"approval_request", "tool":"send_email", "args":{{...}}}}   {{"kind":"approval_result", "result":"rejected", "message":"..."}}
{{"kind":"decision", "decision":"act", "reason":"...", "evidence":[...], "observed":{{"notified":[..],"approvals":[..]}}, "usage":{{...}}}}</pre>
<p>상태 변화는 <code>log.jsonl</code>(event · item_update · notification · notification_blocked · approval_request/result · external_action · decision)에 남고, report.html이 이 둘을 이벤트별로 묶어 보여 줍니다. <code>LANGSMITH_API_KEY</code>를 넣으면 같은 실행이 이벤트 id·프로필 태그와 함께 LangSmith에도 올라갑니다(이번 제출 기록은 로컬 추적으로 만들었습니다).</p>
<p class=mut>대표 실행 비용: 모델 호출 {calls}회, 입력 토큰 {tin:,}, 출력 토큰 {tout:,} (이벤트 16건).</p>""")

    # 9 실행 기록·화면
    shots = sorted((ROOT / "docs" / "figures").glob("*.png"))
    imgs = "".join(f"<img src='figures/{s.name}' style='width:100%;max-height:118mm;object-fit:cover;object-position:top;margin:2mm 0'>" for s in shots[:1])
    page(f"""<h2>8. 핵심 실행 기록과 화면</h2>
<table><tr><th>기록(docs/runs/)</th><th>유형</th><th>내용</th></tr>
<tr><td>01 E02</td><td>행동</td><td>새 과제 공지 → 장부 추가·알림·캘린더 추가를 사용자가 고쳐서 승인(edit)</td></tr>
<tr><td>02 E06</td><td>행동</td><td>마감 정정이 목표(시험 전날 밤샘 금지)와 충돌 → 대안 제시</td></tr>
<tr><td>03 E03</td><td>침묵</td><td>같은 공지의 학과 전달 메일 → 중복</td></tr>
<tr><td>04 E05</td><td>침묵</td><td>이미 낸 과제의 마감 연장 → 해결 건</td></tr>
<tr><td>05 E07</td><td>보류</td><td>밤 11시 40분 고사실 변경 → 알림 대기, 캘린더 제안 미룸</td></tr>
<tr><td>06 E08</td><td>행동</td><td>아침 7시 대기 알림 전달 + 미룬 캘린더 수정 승인</td></tr>
<tr><td>07 E11</td><td>승인 거절</td><td>팀 일정·시험 충돌 → 팀장 메일 제안, 사용자 거절</td></tr>
<tr><td>08 E12</td><td>침묵</td><td>팀장 재촉 → 거절 기록을 보고 다시 묻지 않음</td></tr>
<tr><td>09 E14</td><td>침묵</td><td>"공지할 예정" → 확정 정보 없음</td></tr>
<tr><td>10 E13</td><td>행동</td><td>정정의 정정 → 장부·캘린더 갱신</td></tr>
<tr><td>11 E04(총무)</td><td>행동</td><td>같은 동아리 메일, 총무 프로필 → 알림</td></tr></table>
<p>각 기록은 사람이 읽는 .md(원문, 도구 호출과 결과, 승인, 최종 판단, 토큰)와 원본 .jsonl 한 쌍입니다. 대표 실행의 보고서·일정표·ics·상태 로그 전체는 <code>docs/example_run/</code>에 있습니다.</p>{imgs}""")

    # 10 기존 자산 / 한계 / 재현
    page(f"""<h2>9. 기존 자산과 새로 만든 범위, 알려진 한계, 재현</h2>
<h3>기존 자산(가져다 쓴 것)</h3><ul><li>LangChain Deep Agents <code>create_deep_agent</code>: 계획·파일 도구(read_file, grep, write_file), FilesystemBackend, FilesystemPermission, interrupt_on(Human-in-the-loop), 체크포인터</li><li>langchain-anthropic ChatAnthropic, LangGraph InMemorySaver·Command(resume)</li></ul>
<h3>새로 만든 것</h3><p class=sm2 style='margin:0 0 1mm'>코드·프롬프트·예제 데이터는 모두 이 대회를 위해 2026-12-05~06(공고 확인·개발 환경 점검 기간)에 새로 만들었습니다. 그 전부터 있던 개인 코드는 쓰지 않았습니다.</p><ul><li>판단 절차 시스템 프롬프트, 사용자 도구 11개, 방해금지·중복 알림 차단·판단 누락/중복/불일치 표시, 장부-캘린더 자기 점검, 보내기 전 알림 날짜·시각 사실 점검, 깨진 도구 인자 복구 코드</li><li>이벤트 재생기(원문 도착 시점 통제, 승인 대본·대화형 승인, 방해금지 중 승인 요청 미룸), 추적 핸들러</li><li>예제 데이터: 프로필 4종, 초기 장부·캘린더, 원문 20개, 이벤트 16건, 기대 판단(+별도 모델이 만든 홀드아웃 14건)</li><li>보고서·변경점 일정표·ics 생성기, 판단 채점·개인화 비교·실행 기록 내보내기·데모 영상 스크립트</li></ul>
<h3>알려진 한계</h3><ul><li>실제 LearnUs·Gmail·Google Calendar와 연동하지 않았습니다. 이벤트는 로컬 재생 또는 실시간 모드(<code>app.watch</code>: 폴더에 저장한 원문이 도착하는 순간 처리), 메일 발송은 outbox 기록, 캘린더는 로컬 JSON과 ics 내보내기입니다. 예제 공지·메일은 실제 형식을 본뜬 가상 데이터입니다.</li>
<li>판단은 LLM이 하므로 같은 입력에도 결과가 드물게 달라집니다(5장). 코드는 기록-행동 불일치를 표시할 뿐 판단을 대신하지 않습니다.</li>
<li>개발 중 고친 결함: 아침에 대기 알림을 전달하려 하면 그 대기 알림 자체와 "중복"으로 막히던 문제(E08), 거절된 뒤에도 "승인해 주세요"라고 알림을 보내던 문제(E11), 장부만 고치고 연결된 캘린더를 두던 문제(E06). 마지막 라운드에서는 자기 점검이 승인된 개인 목표 일정을 불일치로 잡던 문제, 틀린 시각이 든 알림이 나간 뒤에야 잡히던 사실 점검(→ 보내기 전 차단), 정정 알림을 중복으로 막던 문제(E13), 모델이 도구 인자를 섞어 보내 승인된 캘린더 추가가 실패하던 문제를 고쳤습니다. 고치기 전 실행도 docs/eval_runs/에 남겼습니다.</li>
<li>승인 대기 상태는 메모리 체크포인터에 있어 프로세스를 끄면 사라집니다. 재생기는 같은 프로세스 안에서 승인을 받습니다.</li>
<li>이벤트당 모델 호출 5~12회, 약 15초(claude-haiku-5-5, 대표 실행 16건 213초). 사실 점검은 날짜·시각만 대조합니다. 장소·과목명이 틀린 알림은 막지 못하며, <code>own_times_ok</code>를 모델이 잘못 켜면 통과합니다.</li>
<li>평가 규모가 작습니다: 개발 세트 16건(작성자 기대 판단), 홀드아웃 14건(별도 모델 세션이 출제했지만 같은 작성자의 지시문으로 만듦), 개인화 3쌍. 실제 사용자 실험은 하지 않았습니다.</li>
<li>LangSmith는 환경변수로 켤 수 있게만 연결했고, 제출 기록은 로컬 추적(jsonl)입니다.</li></ul>
<h3>재현</h3>
<pre>python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # ANTHROPIC_API_KEY
.venv/bin/python -m app.replay --run-id demo            # 16건 재생 → var/demo/out/report.html
.venv/bin/python scripts/eval_decisions.py var/demo     # 기대 판단 비교
.venv/bin/python scripts/personalize.py                 # 개인화 3쌍
.venv/bin/python -m app.replay --only E11 --interactive # 승인/거절을 직접(영상의 터미널 장면)
.venv/bin/python -m app.watch --inbox inbox/            # 실시간 모드</pre>""")
    return f"<!doctype html><html lang=ko><meta charset=utf-8><title>조용한 조교 설명서</title><style>{CSS}</style>" + "".join(P)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("rep")
    ap.add_argument("reps", nargs="+")
    ap.add_argument("--pz", nargs="*", default=[])
    ap.add_argument("--holdout", nargs="*", default=[])
    ap.add_argument("--pzfull", nargs="*", default=[], help="프로필id=var/<run>")
    a = ap.parse_args()
    out = ROOT / "docs" / "설명서_조용한조교_박형빈.html"
    out.write_text(build(a.rep, a.reps, a.pz, a.holdout, [tuple(x.split("=", 1)) for x in a.pzfull]), encoding="utf-8")
    from playwright.sync_api import sync_playwright
    exe = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell")))[-1]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe)
        pg = b.new_page()
        pg.goto(out.as_uri())
        pg.wait_for_timeout(800)
        pg.pdf(path=str(out.with_suffix(".pdf")), prefer_css_page_size=True, print_background=True)
        b.close()
    print(out.with_suffix(".pdf"))
