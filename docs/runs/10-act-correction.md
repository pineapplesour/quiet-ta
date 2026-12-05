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
- 도구 호출 `search_history` 입력: `{"query": "생리학 고사실 108"}`
  - 결과: `기록함`
- 도구 호출 `get_calendar` 입력: `{"start_date": "2026-12-16", "end_date": "2026-12-18"}`
  - 결과: `기록함`
- **승인 요청** `calendar_update` {"calendar_id": "CAL-01", "location": "과학관 B108호(지하 1층)", "reason": "생리학 담당교수 재정정 공지(12/11 09:00)로 기말고사 고사실 표기 정정: 과학관 108호 → 과학관 B108호(지하 1층). 장부(T-PHYS-FINAL)와 맞춤. 일시(12/17 10:00~11:50) 변경 없음.", "evidence": "/sources/lms/2026-12-11-physio-room-correction.md"}
- **승인 결과** `calendar_update` → **approved** 
- 도구 호출 `upsert_item` 입력: `{"item_id": "T-PHYS-FINAL", "location": "과학관 B108호(지하 1층)", "reason": "생리학 담당교수 LearnUs 재정정 공지(12/11 09:00): 12/8 공지의 '과학관 108호'는 오표기, 정확한 고사실은 과학관 B108호(지하 1층). 일시 12/17 10:00~11:50 동일.", "source": "/sources/lms/2026-12-11-physio-room-correction.md"}`
  - 결과: `기록함`
- 도구 호출 `calendar_update` 입력: `{"calendar_id": "CAL-01", "location": "과학관 B108호(지하 1층)", "reason": "생리학 담당교수 재정정 공지(12/11 09:00)로 기말고사 고사실 표기 정정: 과학관 108호 → 과학관 B108호(지하 1층). 장부(T-PHYS-FINAL)와 맞춤. 일시(12/17 10:00~11:50) 변경 없음.", "evidence": "/sources/lms/2026-12-11-physio-room-correction.md"}`
  - 결과: `기록함`
- 도구 호출 `notify_user` 입력: `{"message": "생리학 기말(12/17 목 10:00~11:50) 고사실이 과학관 B108호(지하 1층)로 정정됐습니다(12/8 '108호'는 오표기). 다음: 캘린더 장소를 B108호로 맞춰 두었으니, 지하 1층 위치를 미리 확인해 두세요.", "evidence": "/sources/lms/2026-12-11-physio-room-correction.md", "item_ids": ["T-PHYS-FINAL"], "urgent": false}`
  - 결과: `기록함`
- 도구 호출 `record_decision` 입력: `{"decision": "act", "reason": "장부 T-PHYS-FINAL의 장소(과학관 108호)와 재정정 공지의 과학관 B108호(지하 1층)가 달라 새 사실로 판단. 장부를 고쳤고, 캘린더 CAL-01 장소 정정을 제안해 사용자가 승인·반영됨. 방해금지 아님(09:00)이라 바로 한 번 알렸다. 일시는 동일.", "evidence": ["/sources/lms/2026-12-11-physio-room-correction.md", "T-PHYS-FINAL (장부: 과학관 108호 → 과학관 B108호)", "CAL-01`
  - 결과: `기록함`

**최종 판단: act**

이유: 장부 T-PHYS-FINAL의 장소(과학관 108호)와 재정정 공지의 과학관 B108호(지하 1층)가 달라 새 사실로 판단. 장부를 고쳤고, 캘린더 CAL-01 장소 정정을 제안해 사용자가 승인·반영됨. 방해금지 아님(09:00)이라 바로 한 번 알렸다. 일시는 동일.

근거: /sources/lms/2026-12-11-physio-room-correction.md, T-PHYS-FINAL (장부: 과학관 108호 → 과학관 B108호), CAL-01 (장소 정정 승인 반영), N-E07-1/N-E08-1 (기존 108호 안내)

사실 점검: 알림 속 날짜·시각 4개, 근거 없는 값 없음

모델 호출 5회, 입력 토큰 91,845, 출력 토큰 2,550
