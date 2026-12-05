# E13 행동: 정정의 정정(108호 → B108호) → 장부·캘린더 갱신 승인

실행 `r02-w1`

**입력 이벤트** `{"event_id": "E13", "at": "2026-12-11T09:00", "channel": "lms", "title": "생리학 기말고사 고사실 재정정 공지", "source": "sources/lms/2026-12-11-physio-room-correction.md"}`

**원문**

```
[LearnUs] 생리학 공지 - [재정정] 기말고사 고사실
게시: 2026-12-11 09:00 / 작성: 생리학 담당교수

12/8 공지의 고사실 표기가 잘못됐습니다. 과학관 108호가 아니라 과학관 B108호(지하 1층)입니다.
일시는 그대로 12월 17일(목) 10:00~11:50입니다.
```

- 도구 호출 `read_file` 입력: `{"file_path": "/sources/lms/2026-12-11-physio-room-correction.md"}`
- 도구 호출 `get_profile` 입력: `{}`
- 도구 호출 `list_items` 입력: `{}`
- 도구 호출 `list_pending` 입력: `{}`
  - 결과: `{  "profile_id": "default",  "user": "형빈 - 연세대학교 의공학부 2학년. 이번 학기 4과목 수강, 화·목 저녁 과외 아르바이트, 의공학 학술동아리 일반 회원",  "goal": "기말 주간(12/14~12/18)에 과제 마감과 시험 일정·장소 변경을 하나도 놓치지 않는다. 시험 전날 밤에는 과제 마감을 두지 않는다(밤샘 금지).",  "preferences": [   "알림은 성적에 영향을 주는 것(과제·시험·출석·성적)만 받는다. 동아리·학과 행사·홍보는 알리지 않는다.",   "23:00~07:0`
  - 결과: `[  {   "id": "T-MATH-HW4",   "course": "공학수학(2)",   "kind": "assignment",   "title": "과제4 (라플라스 변환)",   "due": "2026-12-11T23:59",   "location": null,   "status": "submitted",   "submitted_at": "2026-12-06T21:14",   "sources": [    "sources/lms/2026-11-30-math-hw4.md",    "sources/lms/2026-12-08-mat`
  - 결과: `@@ lines 1-5 of 5 @@ [LearnUs] 생리학 공지 - [재정정] 기말고사 고사실 게시: 2026-12-11 09:00 / 작성: 생리학 담당교수  12/8 공지의 고사실 표기가 잘못됐습니다. 과학관 108호가 아니라 과학관 B108호(지하 1층)입니다. 일시는 그대로 12월 17일(목) 10:00~11:50입니다.`
  - 결과: `{  "queued_notifications": [],  "deferred_proposals": [] }`
- 도구 호출 `get_calendar` 입력: `{"start_date": "2026-12-17", "end_date": "2026-12-17"}`
  - 결과: `[  {   "id": "CAL-01",   "title": "생리학 기말고사",   "start": "2026-12-17T10:00",   "end": "2026-12-17T11:50",   "location": "과학관 108호",   "owner": "me",   "item_id": "T-PHYS-FINAL",   "history": [    {     "at": "2026-12-09T07:00",     "event_id": "E08",     "before": {      "title": "생리학 기말고사",      "s`
- 도구 호출 `search_history` 입력: `{"query": "생리학"}`
  - 결과: `[  {   "kind": "decision",   "event_id": "E01",   "at": "2026-12-07T07:30",   "decision": "silent",   "reason": "아침 점검 시각 이벤트. 원문 없음. 대기열 알림과 미룬 제안이 모두 비어 있어 아침에 전달할 것이 없다. 장부 5건과 비교해 새 사실이 없고, 과제4는 이미 제출(12/6 21:14), 생체역학 보고서 마감(12/14 23:59)은 아직 리마인드 시점(마감 3시간 전) 전이며, 시험 3건 일정과 캘린더도 장부와 일치한다. 과외 일정`
- 도구 호출 `upsert_item` 입력: `{"item_id": "T-PHYS-FINAL", "location": "과학관 B108호(지하 1층)", "reason": "E13: 생리학 담당교수 재정정 공지로 기말고사 고사실이 과학관 108호 → 과학관 B108호(지하 1층)로 정정됨. 일시 12/17 10:00~11:50은 동일.", "source": "/sources/lms/2026-12-11-physio-room-correction.md"}`
  - 결과: `T-PHYS-FINAL 갱신: [{"at": "2026-12-11T09:00", "field": "location", "old": "과학관 108호", "new": "과학관 B108호(지하 1층)", "source": "sources/lms/2026-12-11-physio-room-correction.md", "event_id": "E13", "reason": "E13: 생리학 담당교수 재정정 공지로 기말고사 고사실이 과학관 108호 → 과학관 B108호(지하 1층)로 정정됨. 일시 12/17 10:00~11:50은 동일."}]`
- **승인 요청** `calendar_update` {"calendar_id": "CAL-01", "location": "과학관 B108호(지하 1층)", "reason": "생리학 기말고사 고사실 재정정(108호 → 지하 1층 B108호). 일시 12/17 10:00~11:50은 동일. 장부 T-PHYS-FINAL과 맞춤.", "evidence": "/sources/lms/2026-12-11-physio-room-correction.md (장부 T-PHYS-FINAL 장소 변경 E13)"}
- **승인 결과** `calendar_update` → **approved** 
- 도구 호출 `calendar_update` 입력: `{"calendar_id": "CAL-01", "location": "과학관 B108호(지하 1층)", "reason": "생리학 기말고사 고사실 재정정(108호 → 지하 1층 B108호). 일시 12/17 10:00~11:50은 동일. 장부 T-PHYS-FINAL과 맞춤.", "evidence": "/sources/lms/2026-12-11-physio-room-correction.md (장부 T-PHYS-FINAL 장소 변경 E13)"}`
  - 결과: `사용자가 승인해 실행함 - CAL-01 수정`
- 도구 호출 `notify_user` 입력: `{"message": "생리학 기말고사(12/17 10:00~11:50) 고사실이 과학관 B108호(지하 1층)로 정정됐습니다(12/8 공지의 108호 표기 오류). 캘린더 CAL-01도 같은 장소로 맞췄습니다. 다음 할 일: 12/17 오전 과학관 지하 1층 B108호로 이동 준비.", "evidence": "/sources/lms/2026-12-11-physio-room-correction.md", "item_ids": ["T-PHYS-FINAL"]}`
  - 결과: `N-E13-1: 보냄`
- 도구 호출 `record_decision` 입력: `{"decision": "act", "reason": "생리학 기말 고사실이 장부 값(과학관 108호)과 다른 과학관 B108호(지하 1층)로 정정돼 새 사실이다. 일시는 동일. 장부 T-PHYS-FINAL을 고치고, 연결된 캘린더 CAL-01 장소 수정을 승인받아 반영한 뒤 알림 N-E13-1을 보냈다. 방해금지 시간이 아니고 시험까지 6일이라 즉시 전달했다.</reason>\n<parameter name=\"evidence\">[\"/sources/lms/2026-12-11-physio-room-correction.md\", \`
- 도구 호출 `record_decision` 입력: `{"decision": "act", "reason": "생리학 기말 고사실이 장부 값(과학관 108호)과 다른 과학관 B108호(지하 1층)로 정정돼 새 사실이다. 일시는 동일. 장부 T-PHYS-FINAL을 고치고, 연결된 캘린더 CAL-01 장소 수정을 승인받아 반영한 뒤 알림 N-E13-1을 보냈다. 방해금지 시간이 아니고 시험까지 6일이라 즉시 전달했다.", "evidence": ["/sources/lms/2026-12-11-physio-room-correction.md", "장부 T-PHYS-FINAL (과학관 108호 →`
  - 결과: `기록함`

**최종 판단: act**

이유: 생리학 기말 고사실이 장부 값(과학관 108호)과 다른 과학관 B108호(지하 1층)로 정정돼 새 사실이다. 일시는 동일. 장부 T-PHYS-FINAL을 고치고, 연결된 캘린더 CAL-01 장소 수정을 승인받아 반영한 뒤 알림 N-E13-1을 보냈다. 방해금지 시간이 아니고 시험까지 6일이라 즉시 전달했다.

근거: /sources/lms/2026-12-11-physio-room-correction.md, 장부 T-PHYS-FINAL (과학관 108호 → 과학관 B108호, E13), CAL-01 (장소 수정 승인·반영), N-E13-1, 기록 E07/E08(108호 기준)과 비교

모델 호출 8회, 입력 토큰 167,148, 출력 토큰 2,704
