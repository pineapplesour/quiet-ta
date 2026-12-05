# E08 행동: 아침 7시 → 대기 알림 전달·미룬 캘린더 수정 재제안 승인

실행 `r03-w1`

**입력 이벤트** `{"event_id": "E08", "at": "2026-12-09T07:00", "channel": "schedule", "title": "아침 알림 시각(방해금지 해제)", "source": null}`

- 도구 호출 `list_pending` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `list_items` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `get_profile` 입력: `{}`
  - 결과: `기록함`
- 도구 호출 `search_history` 입력: `{"query": "생리학"}`
  - 결과: `기록함`
- 도구 호출 `get_calendar` 입력: `{"start_date": "2026-12-14", "end_date": "2026-12-18"}`
  - 결과: `기록함`
- 도구 호출 `read_file` 입력: `{"file_path": "/sources/lms/2026-12-08-physio-room-change.md"}`
  - 결과: `기록함`
- **승인 요청** `calendar_update` {"calendar_id": "CAL-01", "location": "과학관 108호", "reason": "생리학 담당교수 공지로 기말고사 고사실이 공학원 B035 → 과학관 108호로 변경(일시 12/17 10:00~11:50 동일). 장부 T-PHYS-FINAL과 맞추기 위해 캘린더 장소 갱신 제안.", "evidence": "/sources/lms/2026-12-08-physio-room-change.md"}
- **승인 결과** `calendar_update` → **approved** 
- 도구 호출 `calendar_update` 입력: `{"calendar_id": "CAL-01", "location": "과학관 108호", "reason": "생리학 담당교수 공지로 기말고사 고사실이 공학원 B035 → 과학관 108호로 변경(일시 12/17 10:00~11:50 동일). 장부 T-PHYS-FINAL과 맞추기 위해 캘린더 장소 갱신 제안.", "evidence": "/sources/lms/2026-12-08-physio-room-change.md"}`
  - 결과: `기록함`
- 도구 호출 `notify_user` 입력: `{"message": "생리학 기말고사(12/17 10:00~11:50) 고사실이 과학관 108호로 바뀌었고, 캘린더 장소도 과학관 108호로 맞췄어요. 다음 할 일: 별도 없음(시험 당일 과학관 108호로 가세요).", "evidence": "/sources/lms/2026-12-08-physio-room-change.md", "item_ids": ["T-PHYS-FINAL"], "release_queued": ["N-E07-1"]}`
  - 결과: `기록함`
- 도구 호출 `record_decision` 입력: `{"decision": "act", "reason": "아침 방해금지 해제 시각이라 대기 중이던 N-E07-1(생리학 고사실 변경)을 릴리스해 알림을 보냈다. 원문·장부 T-PHYS-FINAL(과학관 108호)과 일치를 확인했고, 캘린더 CAL-01 장소가 옛 값(공학원 B035)이라 맞추기 제안을 올려 승인되어 수정했다. 미룬 외부 행동 제안은 없었다. 과제 쪽(T-MATH-HW4 제출 완료, T-BIOMECH-PROJ·T-CIRCUIT-HW5 기한 내)은 새 사실이 없어 건드리지 않았다.", "item_ids": ["T-PHYS`
  - 결과: `기록함`

**최종 판단: act**

이유: 아침 방해금지 해제 시각이라 대기 중이던 N-E07-1(생리학 고사실 변경)을 릴리스해 알림을 보냈다. 원문·장부 T-PHYS-FINAL(과학관 108호)과 일치를 확인했고, 캘린더 CAL-01 장소가 옛 값(공학원 B035)이라 맞추기 제안을 올려 승인되어 수정했다. 미룬 외부 행동 제안은 없었다. 과제 쪽(T-MATH-HW4 제출 완료, T-BIOMECH-PROJ·T-CIRCUIT-HW5 기한 내)은 새 사실이 없어 건드리지 않았다.

근거: /sources/lms/2026-12-08-physio-room-change.md, N-E07-1, N-E08-1, T-PHYS-FINAL (location 과학관 108호, E07), CAL-01 장소 수정 승인

사실 점검: 알림 속 날짜·시각 3개, 근거 없는 값 없음

모델 호출 6회, 입력 토큰 86,290, 출력 토큰 1,887
