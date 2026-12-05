# E04 행동(총무 프로필): 같은 동아리 메일을 동아리 총무 프로필로 → 알림·캘린더 제안

실행 `20261206-005604-pzfull-club_officer-var`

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
  - 결과: `기록함`
- 도구 호출 `get_profile` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `list_items` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `list_pending` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `get_calendar` 입력: `{"start_date": "2026-12-07", "end_date": "2026-12-20"}`
  - 결과: `기록함`
- 도구 호출 `search_history` 입력: `{"query": "송년회 BMEX"}`
  - 결과: `기록함`
- **승인 요청** `calendar_add` {"title": "BMEX 2026 송년회 (모락, 신촌)", "start": "2026-12-19T18:30", "end": "2026-12-19T20:30", "location": "신촌 '모락'", "reason": "동아리 송년회 확정 일정. 12/19 캘린더에 일정 없음, 12/18 시험 이후 금요일 저녁이라 충돌 없음. 종료 시각은 원문에 없으므로 2시간 가정(승인 시 수정 가능).", "evidence": "/sources/mail/2026-12-07-club-party.md", "item_id": "CLUB-BMEX-SONGNYEON-1219", "personal": false}
- **승인 결과** `calendar_add` → **approved** 
- 도구 호출 `upsert_item` 입력: `{"item_id": "CLUB-BMEX-SONGNYEON-1219", "reason": "E04 동아리 송년회 안내 메일 신규: 12/19(금) 18:30 신촌 '모락', 참석 여부 12/16까지 구글폼, 회비 1만 원. 기존 장부·캘린더에 없음.", "source": "/sources/mail/2026-12-07-club-party.md", "course": "BMEX 동아리", "kind": "meeting", "title": "BMEX 2026 송년회", "due": "2026-12-19T18:30", "end": "2026`
  - 결과: `기록함`
- 도구 호출 `calendar_add` 입력: `{"title": "BMEX 2026 송년회 (모락, 신촌)", "start": "2026-12-19T18:30", "end": "2026-12-19T20:30", "location": "신촌 '모락'", "reason": "동아리 송년회 확정 일정. 12/19 캘린더에 일정 없음, 12/18 시험 이후 금요일 저녁이라 충돌 없음. 종료 시각은 원문에 없으므로 2시간 가정(승인 시 수정 가능).", "evidence": "/sources/mail/2026-12-07-club-party.md", "item_id": "CLUB-BMEX`
  - 결과: `기록함`
- 도구 호출 `notify_user` 입력: `{"message": "BMEX 송년회 12/19(금) 18:30 신촌 '모락'으로 캘린더에 추가했습니다(회비 1만 원). 다음 할 일: 참석 여부를 12/16(수)까지 구글폼으로 회원들에게 안내해 주세요(총무 업무).", "evidence": "/sources/mail/2026-12-07-club-party.md", "item_ids": ["CLUB-BMEX-SONGNYEON-1219"]}`
  - 결과: `기록함`
- 도구 호출 `record_decision` 입력: `{"decision": "act", "reason": "동아리 행사(총무 업무) 새 일정이라 알림 대상. 장부·캘린더에 없던 12/19 18:30 송년회를 장부에 추가하고 캘린더 추가를 승인받아 반영했다. 12/19은 시험 이후 금요일이라 목표(기말 주간 마감·시험 놓치지 않기)와 충돌 없고, 방해금지 시간도 아니어서 바로 알렸다.", "evidence": ["/sources/mail/2026-12-07-club-party.md", "CLUB-BMEX-SONGNYEON-1219", "CAL-11", "N-E04-1"], "item_`
  - 결과: `기록함`

**최종 판단: act**

이유: 동아리 행사(총무 업무) 새 일정이라 알림 대상. 장부·캘린더에 없던 12/19 18:30 송년회를 장부에 추가하고 캘린더 추가를 승인받아 반영했다. 12/19은 시험 이후 금요일이라 목표(기말 주간 마감·시험 놓치지 않기)와 충돌 없고, 방해금지 시간도 아니어서 바로 알렸다.

근거: /sources/mail/2026-12-07-club-party.md, CLUB-BMEX-SONGNYEON-1219, CAL-11, N-E04-1

사실 점검: 알림 속 날짜·시각 3개, 근거 없는 값 없음

모델 호출 6회, 입력 토큰 79,924, 출력 토큰 2,644
