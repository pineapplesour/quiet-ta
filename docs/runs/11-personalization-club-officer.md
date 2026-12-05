# E04 행동(총무 프로필): 같은 동아리 메일을 동아리 총무 프로필로 → 알림·캘린더 제안

실행 `20261205-232820-pzfull-club_officer-var`

**입력 이벤트** `{"event_id": "E04", "at": "2026-12-07T15:05", "channel": "mail", "title": "동아리 송년회 안내 메일", "source": "sources/mail/2026-12-07-club-party.md"}`

**원문**

```
보낸 사람: 의공학 학술동아리 BMEX <club-lead@example.com>
받는 사람: BMEX 회원 전체
날짜: 2026-12-07 15:05
제목: [BMEX] 2026 송년회 안내 (12/19 금)

종강 기념 송년회를 12월 19일(금) 18:30 신촌 '모락'에서 엽니다.
참석 여부는 12/16까지 구글폼으로 알려 주세요. 회비 1만 원.
```

- 도구 호출 `read_file` 입력: `{"file_path": "/sources/mail/2026-12-07-club-party.md"}`
- 도구 호출 `get_profile` 입력: `{}`
- 도구 호출 `list_items` 입력: `{}`
  - 결과: `{  "profile_id": "club_officer",  "user": "형빈 - 연세대학교 의공학부 2학년. 이번 학기 4과목 수강, 화·목 저녁 과외 아르바이트, 의공학 학술동아리 총무(행사 준비 담당)",  "goal": "기말 주간(12/14~12/18)에 과제 마감과 시험 일정·장소 변경을 하나도 놓치지 않는다. 시험 전날 밤에는 과제 마감을 두지 않는다(밤샘 금지).",  "preferences": [   "알림은 성적에 영향을 주는 것(과제·시험·출석·성적)과 동아리 행사·회의(총무 업무)를 받는다. 학과 홍보는 알`
- 도구 호출 `list_pending` 입력: `{}`
  - 결과: `[  {   "id": "T-MATH-HW4",   "course": "공학수학(2)",   "kind": "assignment",   "title": "과제4 (라플라스 변환)",   "due": "2026-12-09T23:59",   "location": null,   "status": "submitted",   "submitted_at": "2026-12-06T21:14",   "sources": [    "sources/lms/2026-11-30-math-hw4.md"   ],   "notes": [],   "changes"`
  - 결과: `@@ lines 1-7 of 7 @@ 보낸 사람: 의공학 학술동아리 BMEX <club-lead@example.com> 받는 사람: BMEX 회원 전체 날짜: 2026-12-07 15:05 제목: [BMEX] 2026 송년회 안내 (12/19 금)  종강 기념 송년회를 12월 19일(금) 18:30 신촌 '모락'에서 엽니다. 참석 여부는 12/16까지 구글폼으로 알려 주세요. 회비 1만 원.`
  - 결과: `{  "queued_notifications": [],  "deferred_proposals": [] }`
- 도구 호출 `get_calendar` 입력: `{"start_date": "2026-12-16", "end_date": "2026-12-19"}`
- 도구 호출 `search_history` 입력: `{"query": "송년회 BMEX"}`
  - 결과: `[  {   "kind": "event",   "event_id": "E04",   "at": "2026-12-07T15:05",   "channel": "mail",   "title": "동아리 송년회 안내 메일",   "source": "sources/mail/2026-12-07-club-party.md",   "source_hash": "93b05c6870004a19"  } ]`
  - 결과: `[  {   "id": "CAL-02",   "title": "공학수학(2) 기말고사",   "start": "2026-12-16T13:00",   "end": "2026-12-16T14:50",   "location": "제1공학관 A101",   "owner": "me",   "item_id": "T-MATH-FINAL"  },  {   "id": "CAL-01",   "title": "생리학 기말고사",   "start": "2026-12-17T10:00",   "end": "2026-12-17T11:50",   "locati`
- 도구 호출 `upsert_item` 입력: `{"item_id": "T-CLUB-PARTY-1219", "reason": "BMEX 동아리 송년회 안내 메일 신규 등록(12/19 금 18:30, 신촌 모락, 참석 여부 12/16까지 구글폼, 회비 1만 원)", "source": "/sources/mail/2026-12-07-club-party.md", "course": "BMEX 동아리", "kind": "meeting", "title": "2026 BMEX 송년회", "due": "2026-12-19T18:30", "location": "신촌 모락", "status": "t`
- 도구 호출 `notify_user` 입력: `{"message": "BMEX 송년회: 12/19(금) 18:30 신촌 '모락', 회비 1만 원. 다음 할 일: 참석 여부를 12/16(수)까지 구글폼으로 회신(기말 주간이라 미리 확인 필요).", "evidence": "/sources/mail/2026-12-07-club-party.md (장부 T-CLUB-PARTY-1219 신규)", "item_ids": ["T-CLUB-PARTY-1219"]}`
  - 결과: `새 항목 T-CLUB-PARTY-1219 추가.`
  - 결과: `N-E04-1: 보냄`
- 도구 호출 `record_decision` 입력: `{"decision": "act", "reason": "동아리 총무 업무(행사 준비)에 해당하는 새 행사 정보라 알림을 보냈다. 장부·기록에 같은 행사 기록이 없었고, 12/19 18:30 시간대에 캘린더 충돌이 없으며, 현재 시각이 방해금지 전이라 바로 전달했다. 종료 시각이 원문에 없어 캘린더 추가 제안은 하지 않았다.", "evidence": ["/sources/mail/2026-12-07-club-party.md", "search_history: 송년회 BMEX (기록 없음, E04만 존재)", "get_calendar 12`
  - 결과: `기록함`

**최종 판단: act**

이유: 동아리 총무 업무(행사 준비)에 해당하는 새 행사 정보라 알림을 보냈다. 장부·기록에 같은 행사 기록이 없었고, 12/19 18:30 시간대에 캘린더 충돌이 없으며, 현재 시각이 방해금지 전이라 바로 전달했다. 종료 시각이 원문에 없어 캘린더 추가 제안은 하지 않았다.

근거: /sources/mail/2026-12-07-club-party.md, search_history: 송년회 BMEX (기록 없음, E04만 존재), get_calendar 12/16~12/19: 12/19 일정 없음, 알림 N-E04-1

모델 호출 5회, 입력 토큰 60,343, 출력 토큰 2,319
