# E02 행동: 새 과제 공지 → 장부 추가·알림·캘린더 추가 승인

실행 `r03-w1`

**입력 이벤트** `{"event_id": "E02", "at": "2026-12-07T10:12", "channel": "lms", "title": "회로이론 과제5 공지", "source": "sources/lms/2026-12-07-circuit-hw5.md"}`

**원문**

```
[LearnUs] 회로이론 공지 - 과제5 (2차 회로의 과도응답)
게시: 2026-12-07 10:12 / 작성: 회로이론 담당교수

과제5를 올렸습니다. 교재 9장 연습문제 9.12, 9.18, 9.27, 9.33 네 문제입니다.
제출 마감: 12월 11일(금) 23:59, LearnUs 과제 게시판.
늦은 제출은 받지 않습니다.
```

- 도구 호출 `read_file` 입력: `{"file_path": "/sources/lms/2026-12-07-circuit-hw5.md"}`
  - 결과: `기록함`
- 도구 호출 `get_profile` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `list_items` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `list_pending` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `get_calendar` 입력: `{"start_date": "2026-12-07", "end_date": "2026-12-12"}`
  - 결과: `기록함`
- 도구 호출 `search_history` 입력: `{"query": "회로이론 과제5"}`
  - 결과: `기록함`
- **승인 요청** `calendar_add` {"title": "[마감] 회로이론 과제5 제출 (LearnUs)", "start": "2026-12-11T23:59", "end": "2026-12-11T23:59", "location": "LearnUs 과제 게시판", "reason": "신규 과제 마감을 캘린더에 맞춤. 새 과제 마감 일정 추가 제안(장부 T-CIRCUIT-HW5)", "evidence": "/sources/lms/2026-12-07-circuit-hw5.md", "item_id": "T-CIRCUIT-HW5"}
- **승인 결과** `calendar_add` → **edited** 마감 직전 말고 금요일 저녁 8시부터 잡아 줘.
- 도구 호출 `upsert_item` 입력: `{"item_id": "T-CIRCUIT-HW5", "reason": "LearnUs 공지로 회로이론 과제5 신규 등록(교재 9장 연습문제 9.12, 9.18, 9.27, 9.33, 마감 12/11 23:59, 늦은 제출 불가)", "source": "/sources/lms/2026-12-07-circuit-hw5.md", "course": "회로이론", "kind": "assignment", "title": "과제5 (2차 회로의 과도응답, 교재 9.12·9.18·9.27·9.33)", "due": "2026-12-11T23:59`
  - 결과: `기록함`
- 도구 호출 `calendar_add` 입력: `{"title": "[마감] 회로이론 과제5 제출 (LearnUs)", "start": "2026-12-11T20:00", "end": "2026-12-11T23:59", "location": "LearnUs 과제 게시판", "reason": "신규 과제 마감을 캘린더에 맞춤. 새 과제 마감 일정 추가 제안(장부 T-CIRCUIT-HW5)", "evidence": "/sources/lms/2026-12-07-circuit-hw5.md", "item_id": "T-CIRCUIT-HW5"}`
  - 결과: `기록함`
- 도구 호출 `notify_user` 입력: `{"message": "회로이론 과제5(교재 9.12·9.18·9.27·9.33) 마감은 12/11(금) 23:59, LearnUs 제출이며 늦은 제출은 불가합니다. 캘린더에 12/11 20:00~23:59 일정(CAL-10)으로 반영됐습니다. 다음 할 일: 이번 주 안에 문제 풀이를 시작하세요.", "evidence": "/sources/lms/2026-12-07-circuit-hw5.md (장부 T-CIRCUIT-HW5, 캘린더 CAL-10)", "item_ids": ["T-CIRCUIT-HW5"]}`
  - 결과: `기록함`
- 도구 호출 `record_decision` 입력: `{"decision": "act", "reason": "회로이론 과제5는 기존 장부·기록에 없는 새 과제라 장부(T-CIRCUIT-HW5)에 등록했다. 새 마감(12/11 23:59)은 과제 성적에 직결되므로 캘린더 반영을 제안했고, 승인 실행(CAL-10, 12/11 20:00~23:59)된 뒤 알림(N-E02-1)을 보냈다. 방해금지 시간이 아니고 마감은 24시간 밖이라 바로 보냈다.", "evidence": ["/sources/lms/2026-12-07-circuit-hw5.md", "CAL-10", "N-E02-1", "T-`
  - 결과: `기록함`

**최종 판단: act**

이유: 회로이론 과제5는 기존 장부·기록에 없는 새 과제라 장부(T-CIRCUIT-HW5)에 등록했다. 새 마감(12/11 23:59)은 과제 성적에 직결되므로 캘린더 반영을 제안했고, 승인 실행(CAL-10, 12/11 20:00~23:59)된 뒤 알림(N-E02-1)을 보냈다. 방해금지 시간이 아니고 마감은 24시간 밖이라 바로 보냈다.

근거: /sources/lms/2026-12-07-circuit-hw5.md, CAL-10, N-E02-1, T-CIRCUIT-HW5

사실 점검: 알림 속 날짜·시각 3개, 근거 없는 값 없음

모델 호출 6회, 입력 토큰 76,223, 출력 토큰 2,738
