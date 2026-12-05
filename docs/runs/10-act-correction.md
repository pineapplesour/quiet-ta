# E13 행동: 정정의 정정(108호 → B108호) → 장부·캘린더 갱신 승인

실행 `r03-w1`

**입력 이벤트** `{"event_id": "E13", "at": "2026-12-11T09:00", "channel": "lms", "title": "생리학 기말고사 고사실 재정정 공지", "source": "sources/lms/2026-12-11-physio-room-correction.md"}`

**원문**

```
[LearnUs] 생리학 공지 - [재정정] 기말고사 고사실
게시: 2026-12-11 09:00 / 작성: 생리학 담당교수

12/8 공지의 고사실 표기가 잘못됐습니다. 과학관 108호가 아니라 과학관 B108호(지하 1층)입니다.
일시는 그대로 12월 17일(목) 10:00~11:50입니다.
```

- 도구 호출 `read_file` 입력: `{"file_path": "/sources/lms/2026-12-11-physio-room-correction.md"}`
  - 결과: `기록함`
- 도구 호출 `get_profile` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `list_items` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `list_pending` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `search_history` 입력: `{"query": "생리학"}`
  - 결과: `기록함`
- **승인 요청** `calendar_update` {"calendar_id": "CAL-01", "location": "과학관 B108호", "reason": "생리학 담당교수 재정정 공지로 기말고사 고사실이 과학관 108호 → 과학관 B108호(지하 1층)로 정정(일시 12/17 10:00~11:50 동일). 장부 T-PHYS-FINAL과 맞추기 위해 캘린더 장소 갱신 제안.", "evidence": "/sources/lms/2026-12-11-physio-room-correction.md"}
- **승인 결과** `calendar_update` → **approved** 
- 도구 호출 `upsert_item` 입력: `{"item_id": "T-PHYS-FINAL", "reason": "생리학 담당교수 재정정 공지(E13): 고사실 과학관 108호 → 과학관 B108호(지하 1층). 일시 12/17 10:00~11:50은 동일.", "source": "/sources/lms/2026-12-11-physio-room-correction.md", "location": "과학관 B108호"}`
  - 결과: `기록함`
- 도구 호출 `calendar_update` 입력: `{"calendar_id": "CAL-01", "location": "과학관 B108호", "reason": "생리학 담당교수 재정정 공지로 기말고사 고사실이 과학관 108호 → 과학관 B108호(지하 1층)로 정정(일시 12/17 10:00~11:50 동일). 장부 T-PHYS-FINAL과 맞추기 위해 캘린더 장소 갱신 제안.", "evidence": "/sources/lms/2026-12-11-physio-room-correction.md"}`
  - 결과: `기록함`
- 도구 호출 `notify_user` 입력: `{"message": "생리학 기말(12/17 10:00~11:50) 고사실이 과학관 B108호(지하 1층)로 정정됐어요. 캘린더 장소도 맞춰 두었어요. 다음 할 일: 시험 당일 과학관 B108호로 가세요.", "evidence": "/sources/lms/2026-12-11-physio-room-correction.md", "item_ids": ["T-PHYS-FINAL"], "urgent": false}`
  - 결과: `기록함`
- 도구 호출 `record_decision` 입력: `{"decision": "act", "reason": "원문(12/11 재정정)에서 고사실이 과학관 108호에서 과학관 B108호(지하 1층)로 바뀐 것을 확인했다. 장부 T-PHYS-FINAL 장소(과학관 108호)와 다른 새 사실이라 장부를 갱신하고, 캘린더 CAL-01 장소 맞추기를 제안해 승인 후 수정했으며, 결과를 알림(N-E13-1)으로 보냈다. 일시는 동일해 과제·시험 충돌은 없고, 방해금지 시간이 아니며 시험까지 24시간 밖이라 바로 보냈다.", "evidence": ["/sources/lms/2026-12-11-ph`
  - 결과: `기록함`

**최종 판단: act**

이유: 원문(12/11 재정정)에서 고사실이 과학관 108호에서 과학관 B108호(지하 1층)로 바뀐 것을 확인했다. 장부 T-PHYS-FINAL 장소(과학관 108호)와 다른 새 사실이라 장부를 갱신하고, 캘린더 CAL-01 장소 맞추기를 제안해 승인 후 수정했으며, 결과를 알림(N-E13-1)으로 보냈다. 일시는 동일해 과제·시험 충돌은 없고, 방해금지 시간이 아니며 시험까지 24시간 밖이라 바로 보냈다.

근거: /sources/lms/2026-12-11-physio-room-correction.md, T-PHYS-FINAL (location 과학관 108호→과학관 B108호, E13), CAL-01 장소 수정 승인·실행, N-E13-1, 기록 N-E08-1 (이전 장소 과학관 108호와 비교)

사실 점검: 알림 속 날짜·시각 3개, 근거 없는 값 없음

모델 호출 5회, 입력 토큰 97,160, 출력 토큰 2,219
