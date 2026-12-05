"""재생 결과를 사람이 바로 쓰는 산출물로 만든다.

var/<run>/out/
  schedule.md     기말 주간 일정표(변경점 표시, 근거 원문 경로)
  calendar.ics    승인된 변경이 반영된 캘린더(구글·애플 캘린더로 가져오기 가능)
  report.html     이벤트별 판단·근거·도구 호출·승인 기록을 한 화면에(단일 파일)
  decisions.json  이벤트별 판단 요약(평가 스크립트 입력)
"""
from __future__ import annotations

import datetime as dt
import html
import json
from pathlib import Path

from .store import State, load_events, parse

WD = "월화수목금토일"
LABEL = {"act": "행동", "silent": "침묵", "hold": "보류", "error": "오류"}


def _fmt(ts: str | None) -> str:
    if not ts:
        return "-"
    d = parse(ts)
    return f"{d.month}/{d.day}({WD[d.weekday()]}) {d.strftime('%H:%M')}"


def _esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


def decisions(st: State) -> list[dict]:
    return [r for r in st.logs("decision")]


def schedule_rows(st: State) -> list[dict]:
    rows = []
    for it in st.tracker:
        ch = [c for c in it.get("changes", []) if c["field"] != "created"]
        rows.append({
            "id": it["id"], "course": it["course"], "kind": it["kind"], "title": it["title"],
            "due": it.get("due"), "end": it.get("end"), "location": it.get("location"), "status": it["status"],
            "changes": ch, "created_by_event": it.get("created_by_event"), "sources": it.get("sources", []),
            "notes": it.get("notes", []),
        })
    rows.sort(key=lambda r: r["due"] or "9999")
    return rows


def schedule_md(st: State) -> str:
    out = ["# 기말 주간 일정표 (변경점 표시)", "",
           "| 날짜·시각 | 과목 | 항목 | 장소 | 상태 | 이번 주 변경 (근거) |", "|---|---|---|---|---|---|"]
    for r in schedule_rows(st):
        tag = "[새로] " if r["created_by_event"] else ""
        ch = "<br>".join(f"{c['field']}: ~~{c['old']}~~ → **{c['new']}** ({c['event_id']}, {c['source']})" for c in r["changes"]) or "-"
        st_ = {"submitted": "제출 완료", "scheduled": "예정", "todo": "할 일", "in_progress": "진행 중", "done": "완료"}.get(r["status"], r["status"])
        out.append(f"| {_fmt(r['due'])} | {r['course']} | {tag}{r['title']} | {r['location'] or '-'} | {st_} | {ch} |")
    return "\n".join(out) + "\n"


def calendar_ics(st: State) -> str:
    def t(ts):
        return parse(ts).strftime("%Y%m%dT%H%M00")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//quiet-ta//KO", "X-WR-TIMEZONE:Asia/Seoul"]
    for c in st.calendar:
        if c.get("owner") != "me":
            continue
        lines += ["BEGIN:VEVENT", f"UID:{c['id']}@quiet-ta", f"DTSTART;TZID=Asia/Seoul:{t(c['start'])}",
                  f"DTEND;TZID=Asia/Seoul:{t(c['end'])}", f"SUMMARY:{c['title']}", f"LOCATION:{c.get('location') or ''}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


CSS = """
:root{--g50:#f9fafb;--g100:#f2f4f6;--g200:#e5e8eb;--g300:#d1d6db;--g500:#8b95a1;--g600:#6b7684;--g700:#4e5968;--g800:#333d4b;--g900:#191f28;
--b50:#e8f3ff;--b500:#3182f6;--b600:#2272eb;--red:#f04452;--green:#03b26c;--orange:#fe9800}
*{box-sizing:border-box}body{margin:0;background:var(--g100);color:var(--g900);font:15px/1.6 Pretendard,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1080px;margin:0 auto;padding:28px 20px 80px}
h1{font-size:28px;letter-spacing:-.5px;margin:6px 0 4px}h2{font-size:20px;margin:0 0 14px;letter-spacing:-.3px}
.sub{color:var(--g600);margin:0 0 22px}
.card{background:#fff;border-radius:20px;padding:24px;margin:16px 0}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.kpi{background:#fff;border-radius:16px;padding:18px}
.kpi b{display:block;font-size:30px;letter-spacing:-.5px}.kpi span{color:var(--g600);font-size:13px}
.badge{display:inline-block;border-radius:999px;padding:2px 10px;font-size:12px;font-weight:700}
.act{background:var(--b50);color:var(--b600)}.silent{background:var(--g100);color:var(--g600)}.hold{background:#fff3e0;color:#e07b00}.error{background:#ffeef0;color:var(--red)}
table{width:100%;border-collapse:collapse}td,th{padding:12px 8px;text-align:left;vertical-align:top;border-bottom:1px solid var(--g100);font-size:14px}th{color:var(--g600);font-weight:600;font-size:13px}
del{color:var(--g500)}.new{color:var(--b600);font-weight:700}.mut{color:var(--g600);font-size:13px}
.ev{border-top:1px solid var(--g100);padding:16px 0}.ev:first-child{border-top:0}
.evh{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.evh .t{font-weight:700}.evh .w{color:var(--g600);font-size:13px}
.reason{margin:8px 0 4px;color:var(--g800)}.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}.chip{background:var(--g100);border-radius:8px;padding:2px 8px;font-size:12px;color:var(--g700)}
.note{background:var(--g50);border-radius:12px;padding:12px 14px;margin:8px 0}.note.q{border-left:3px solid var(--orange)}
.appr{background:var(--g50);border-radius:12px;padding:10px 14px;margin:6px 0;font-size:14px}.appr .r{font-weight:700}.ok{color:var(--green)}.no{color:var(--red)}.df{color:#e07b00}
details{margin-top:8px}summary{cursor:pointer;color:var(--b600);font-size:13px}pre{white-space:pre-wrap;background:var(--g50);border-radius:12px;padding:12px;font-size:12px;max-height:420px;overflow:auto}
.flow{font-size:12px;color:var(--g600)}
@media(max-width:720px){.kpis{grid-template-columns:repeat(2,1fr)}.card{padding:18px;border-radius:16px}td,th{font-size:13px;padding:10px 4px}.hide-m{display:none}}
"""


def report_html(st: State, title_suffix: str = "") -> str:
    prof = st.profile
    events = {e["event_id"]: e for e in load_events()}
    decs = decisions(st)
    notes = st.notifications()
    appr = st.logs("approval_result")
    cnt = {k: sum(1 for d in decs if d["decision"] == k) for k in ("act", "silent", "hold")}
    usage_in = sum((d.get("usage") or {}).get("input_tokens", 0) for d in decs)
    usage_out = sum((d.get("usage") or {}).get("output_tokens", 0) for d in decs)

    h = [f"<!doctype html><html lang=ko><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>",
         f"<title>조용한 조교 - 실행 기록 {_esc(st.dir.name)}</title><style>{CSS}</style><div class=wrap>",
         f"<div class=mut>조용한 조교 · 실행 {_esc(st.dir.name)} · 프로필 {_esc(prof.get('profile_id'))}{_esc(title_suffix)}</div>",
         f"<h1>이벤트 {len(decs)}건 중 {cnt['act']}건만 말을 걸었어요</h1>",
         f"<p class=sub>{_esc(prof['user'])}<br>목표: {_esc(prof['goal'])}</p>",
         "<div class=kpis>",
         f"<div class=kpi><b>{cnt['act']}</b><span>행동(알림·승인 요청)</span></div>",
         f"<div class=kpi><b>{cnt['silent']}</b><span>침묵(중복·해결 건·관련 없음)</span></div>",
         f"<div class=kpi><b>{cnt['hold']}</b><span>보류(방해금지·사용자 결정)</span></div>",
         f"<div class=kpi><b>{sum(1 for a in appr if a['result']=='approved')}/{sum(1 for a in appr if a['result'] in ('approved','rejected','edited'))}</b><span>승인된 외부 행동 / 승인 요청</span></div>",
         "</div>"]

    # 일정표
    h.append("<div class=card><h2>기말 주간 일정표 (변경점 표시)</h2><table><tr><th>날짜·시각</th><th>과목·항목</th><th>장소</th><th>상태</th><th class=hide-m>이번 주 변경·근거</th></tr>")
    for r in schedule_rows(st):
        cell_due = _esc(_fmt(r["due"]))
        cell_loc = _esc(r["location"] or "-")
        chs = []
        for c in r["changes"]:
            if c["field"] == "due":
                cell_due = f"<del>{_esc(_fmt(c['old']))}</del><br><span class=new>{_esc(_fmt(c['new']))}</span>"
            if c["field"] == "location":
                cell_loc = f"<del>{_esc(c['old'])}</del><br><span class=new>{_esc(c['new'])}</span>"
            fl = {"due": "마감·일시", "location": "장소", "status": "상태", "end": "끝"}.get(c["field"], c["field"])
            ov, nv = (_fmt(c["old"]), _fmt(c["new"])) if c["field"] in ("due", "end") else (c["old"], c["new"])
            chs.append(f"{_esc(fl)}: <del>{_esc(ov)}</del> → <b>{_esc(nv)}</b> <span class=mut>({_esc(c['event_id'])}, {_esc(c['source'])})</span>")
        # 같은 필드가 두 번 바뀌면(정정의 정정) 처음 값 → 마지막 값으로 보여 준다
        for fld in ("due", "location"):
            seq = [c for c in r["changes"] if c["field"] == fld]
            if len(seq) >= 2:
                first, last = seq[0]["old"], seq[-1]["new"]
                f = _fmt if fld == "due" else (lambda x: x)
                mid = " → ".join(f"<del>{_esc(f(c['new']))}</del>" for c in seq[:-1])
                html_ = f"<del>{_esc(f(first))}</del> → {mid}<br><span class=new>{_esc(f(last))}</span>"
                if fld == "due":
                    cell_due = html_
                else:
                    cell_loc = html_
        tag = "<span class='badge act'>새로</span> " if r["created_by_event"] else ""
        stt = {"submitted": "<span class='badge silent'>제출 완료</span>", "scheduled": "예정", "todo": "할 일", "in_progress": "진행 중"}.get(r["status"], _esc(r["status"]))
        h.append(f"<tr><td>{cell_due}</td><td>{tag}<b>{_esc(r['course'])}</b><br>{_esc(r['title'].removeprefix(r['course']).strip() or r['title'])}</td><td>{cell_loc}</td><td>{stt}</td>"
                 f"<td class=hide-m>{'<br>'.join(chs) or '<span class=mut>-</span>'}</td></tr>")
    h.append("</table><p class=mut>out/calendar.ics 로 승인된 변경이 반영된 캘린더를 가져올 수 있어요.</p></div>")

    # 받은 알림
    h.append("<div class=card><h2>사용자가 받은 알림</h2>")
    if not notes:
        h.append("<p class=mut>없음</p>")
    for n in notes:
        cls = "note q" if n.get("status") in ("queued", "released") else "note"
        stt = {"delivered": "보냄", "queued": "아침까지 대기", "released": f"대기 → {n.get('released_by')}에 합쳐 보냄"}.get(n.get("status"), n.get("status"))
        h.append(f"<div class='{cls}'><div class=mut>{_esc(n['id'])} · {_esc(_fmt(n['at']))} · {_esc(stt)}</div>"
                 f"<div>{_esc(n['message'])}</div><div class=mut>근거: {_esc(n['evidence'])}</div></div>")
    blocked = st.logs("notification_blocked")
    for b in blocked:
        why = (f"중복 차단, {_esc(b['event_id'])}): {_esc(b['duplicate_of'])}와 유사도 {b['similarity']}" if b.get("duplicate_of")
               else f"사실 점검 차단, {_esc(b['event_id'])}): 근거 없는 날짜·시각 {_esc(', '.join(t.lstrip('DT') for t in b.get('unverified', [])))}")
        h.append(f"<div class=note><div class=mut>보내지 않음({why}</div><div>{_esc(b['message'])}</div></div>")
    h.append("</div>")

    # 초안
    drafts = sorted((st.ws / "drafts").glob("**/*"))
    drafts = [d for d in drafts if d.is_file()]
    if drafts:
        h.append("<div class=card><h2>에이전트가 만든 초안·체크리스트</h2>")
        for d in drafts:
            h.append(f"<details open><summary>/drafts/{_esc(d.relative_to(st.ws / 'drafts'))}</summary><pre>{_esc(d.read_text(encoding='utf-8'))}</pre></details>")
        h.append("</div>")

    # 이벤트 타임라인
    h.append("<div class=card><h2>이벤트별 판단 기록</h2>")
    for d in decs:
        e = events.get(d["event_id"], {})
        h.append("<div class=ev><div class=evh>"
                 f"<span class='badge {d['decision']}'>{LABEL.get(d['decision'], d['decision'])}</span>"
                 f"<span class=t>{_esc(d['event_id'])} {_esc(e.get('title', ''))}</span><span class=w>{_esc(_fmt(d['at']))} · {_esc(e.get('channel', ''))}</span></div>"
                 f"<div class=reason>{_esc(d['reason'])}</div>")
        chips = [f"근거 {_esc(x)}" for x in d.get("evidence", [])]
        h.append("<div class=chips>" + "".join(f"<span class=chip>{c}</span>" for c in chips) + "</div>")
        for a in (d.get("observed") or {}).get("approvals", []):
            cls = {"approved": "ok", "edited": "ok", "rejected": "no", "deferred": "df"}.get(a["result"], "")
            res = {"approved": "승인됨 → 실행", "rejected": "거절됨 → 실행 안 함", "deferred": "방해금지라 사용자에게 묻지 않고 미룸", "edited": "사용자가 고쳐서 승인 → 고친 값으로 실행"}.get(a["result"], a["result"])
            if a.get("edited_args"):
                diff = {k: v for k, v in a["edited_args"].items() if a["args"].get(k) != v}
                res += " · 고친 값 " + json.dumps(diff, ensure_ascii=False)
            args = {k: v for k, v in a["args"].items() if k not in ("reason", "evidence")}
            h.append(f"<div class=appr>승인 요청 <b>{_esc(a['tool'])}</b> <span class='r {cls}'>{_esc(res)}</span>"
                     f"{(' · 사유: ' + _esc(a['message'])) if a.get('message') and a['result'] != 'deferred' else ''}"
                     f"<div class=mut>{_esc(json.dumps(args, ensure_ascii=False))}</div></div>")
        sc = d.get("self_check")
        if sc:
            h.append(f"<div class=mut>자기 점검(코드): 장부-캘린더 불일치 {len(sc)}건을 에이전트에게 되돌려 다시 판단하게 함 · " + _esc("; ".join(g["text"] for g in sc)) + "</div>")
        fc = d.get("fact_check")
        if fc and fc.get("checked"):
            if fc.get("unverified"):
                h.append(f"<div class=mut style='color:var(--red)'>사실 점검: 알림 속 날짜·시각 {fc['checked']}개 중 원문·장부에 없는 값 " + _esc(", ".join(u["token"] for u in fc["unverified"])) + "</div>")
            else:
                h.append(f"<div class=mut>사실 점검: 알림 속 날짜·시각 {fc['checked']}개 모두 원문·장부에서 확인됨</div>")
        if d.get("mismatch"):
            h.append(f"<div class=mut style='color:var(--red)'>기록·관측 불일치: {_esc(d['mismatch'])}</div>")
        obs = d.get("observed") or {}
        if obs.get("tool_calls"):
            h.append(f"<div class=flow>도구 호출 순서: {' → '.join(_esc(t) for t in obs['tool_calls'])}</div>")
        tp = st.dir / "traces" / f"{d['event_id']}.jsonl"
        if tp.exists():
            rows = [json.loads(l) for l in tp.read_text(encoding="utf-8").splitlines() if l.strip()]
            body = "\n".join(json.dumps(r, ensure_ascii=False)[:1800] for r in rows)
            h.append(f"<details><summary>추적 기록 {len(rows)}줄 (입력·원문·모델 응답·도구 입출력) 펼치기</summary><pre>{_esc(body)}</pre></details>")
        h.append("</div>")
    h.append("</div>")
    h.append(f"<p class=mut>모델 {_esc(next((d.get('model') for d in decs if d.get('model')), '-'))} · 입력 토큰 {usage_in:,} · 출력 토큰 {usage_out:,}</p></div>")
    return "".join(h)


def render_run(st: State) -> str:
    out = st.dir / "out"
    out.mkdir(exist_ok=True)
    (out / "schedule.md").write_text(schedule_md(st), encoding="utf-8")
    (out / "calendar.ics").write_text(calendar_ics(st), encoding="utf-8")
    (out / "report.html").write_text(report_html(st), encoding="utf-8")
    slim = [{k: d.get(k) for k in ("event_id", "at", "decision", "reason", "evidence", "item_ids", "by", "mismatch")}
            | {"approvals": [(a["tool"], a["result"]) for a in (d.get("observed") or {}).get("approvals", [])],
               "notified": (d.get("observed") or {}).get("notified"), "queued": (d.get("observed") or {}).get("queued")}
            for d in decisions(st)]
    (out / "decisions.json").write_text(json.dumps(slim, ensure_ascii=False, indent=1), encoding="utf-8")
    return str(out / "report.html")


if __name__ == "__main__":
    import sys

    from .config import VAR

    print(render_run(State(VAR / sys.argv[1])))
