# 조용한 조교 (Quiet TA)

**기말 주간에 새 사실이 생길 때만 말을 거는 대학생 학사 비서.** LangChain [Deep Agents](https://github.com/langchain-ai/deepagents)로 만들었습니다.
2026 LangChain Personal Agent Hackathon 출품작 · 팀 hbinpark(1인, 연세대학교 의공학부 박형빈)

학교 공지(LearnUs), 학과 전달 메일, 조교 메일, 강의자료 업로드, 팀 공유 캘린더 변경이 하루에도 몇 건씩 옵니다. 대부분은 이미 본 공지의 재전송이거나, 이미 낸 과제의 변경이거나, 관심 없는 홍보입니다. 그 사이에 섞인 **"고사실이 바뀌었다", "마감이 시험 전날 밤으로 밀렸다", "팀 회의가 시험 시간과 겹친다"** 를 놓치면 성적이 깎입니다.

조용한 조교는 이벤트가 올 때마다 원문과 지금까지의 장부·캘린더·판단 기록을 직접 읽고, 사용자의 목표·선호·이력에 비추어 **행동 / 침묵 / 보류** 중 하나를 고릅니다. 캘린더 수정과 메일 발송은 사용자가 승인해야만 실행되고, 모든 판단의 입력·근거·도구 호출·결과가 남습니다.

## 1. 무엇을 하나 (예제 일주일, 이벤트 16건)

| 이벤트 | 조교의 판단 |
|---|---|
| E02 회로이론 과제5 공지 | **행동** 장부에 추가, 캘린더 추가 제안 → 사용자가 시각을 고쳐 승인(edit), 결과를 담아 알림 |
| E03 학과사무실이 같은 공지를 전달 | **침묵** 원문·장부 비교해 같은 내용 |
| E04 동아리 송년회 안내 | **침묵** "동아리·행사 알림 끔" 선호 |
| E05 과제4 마감 연장 | **침묵** 이미 12/6에 제출한 과제(해결 건). 장부만 갱신 |
| E06 텀프로젝트 마감 정정(12/14→12/15) | **행동** 장부·캘린더 갱신(승인), 12/15 밤이 공학수학 기말 전날 → 목표("시험 전날 밤샘 금지")와 충돌, 원래 날짜 제출 권고 |
| E07 23:40 고사실 변경 | **보류** 방해금지 시간. 알림은 아침 대기열로, 캘린더 수정 제안은 코드가 미룸 |
| E08 07:00 아침 알림 | **행동** 대기 알림 전달 + 미룬 캘린더 수정 다시 제안(승인) |
| E09 조교가 과제5 마감을 다시 안내 | **침묵** 장부와 같은 마감, 새 사실 없음 |
| E10 기말 범위 자료 업로드 | **행동** 알림 + 준비 체크리스트(`/drafts/`) 작성 |
| E11 팀 녹화 일정이 시험과 겹침 | **행동** 알림 + 팀장에게 보낼 메일 제안 → 사용자 **거절**("단톡방에 직접 말할게") |
| E12 팀장 재확인 메일 | **침묵** 이미 알린 충돌, 사용자가 직접 처리하기로 함(거절 기록) |
| E13 고사실 재정정 | **행동** 정정의 정정. 장부·캘린더 갱신 제안(승인) |
| E14 "공지할 예정" | **침묵** 확정 정보 없음 |
| E15·E16 제출 확인 → 마감 3시간 전 점검 | **침묵** 이미 제출해 리마인드 불필요 |

결과물은 `var/<run>/out/` 에 생깁니다.
- `report.html` 한 화면 보고서: 변경점이 표시된 기말 주간 일정표, 받은 알림, 초안·체크리스트, 이벤트별 판단·근거·승인·도구 호출 순서·추적 기록
- `schedule.md` 변경점(이전 값 취소선 → 새 값, 근거 원문)이 표시된 일정표
- `calendar.ics` 승인된 변경만 반영된 캘린더(구글·애플 캘린더로 가져오기)
- `traces/E**.jsonl` 이벤트별 추적(입력 원문, 모델 응답, 도구 입력·출력, 승인 요청·결과, 최종 판단, 토큰)
- `log.jsonl` 상태 변화 전체(판단, 알림, 승인, 외부 실행, 장부 변경)

## 2. 실행 방법

필요한 것: Python 3.10+ (개발·검증 3.12.3), LLM API 키 하나(기본 Anthropic `claude-haiku-5-5`).

```bash
git clone <이 저장소> && cd quiet-ta
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # 검증한 전체 버전: requirements.lock
cp .env.example .env        # ANTHROPIC_API_KEY 채우기 (다른 공급자는 QTA_MODEL=openai:gpt-5.5 처럼)
.venv/bin/python -m app.replay --run-id demo           # 일주일 이벤트 16건 재생(약 15~20분)
.venv/bin/python scripts/eval_decisions.py var/demo    # 기대 판단과 비교
# 브라우저로 var/demo/out/report.html 열기
```

`./run.sh` 는 위를 한 번에 합니다. 자주 쓰는 옵션:

```bash
python -m app.replay --only E06               # 한 건만
python -m app.replay --until E08              # 처음부터 E08까지
python -m app.replay --interactive            # 승인 요청마다 직접 승인(y)/거절(n:사유)
python -m app.replay --profile club_officer   # 다른 프로필(선호 한 줄만 다름)
python scripts/personalize.py                 # 선호·이력 하나씩 바꾼 3쌍 비교(--full: 일주일 전체)
python -m app.replay --events data/holdout/events.jsonl --run-id ho   # 홀드아웃 세트
```

**실시간 모드(파일 도착 이벤트).** 공지·메일 본문을 폴더에 저장하면 그 순간을 이벤트로 처리합니다. 시각은 실제 시각, 승인은 터미널에서 직접 합니다.

```bash
python -m app.watch --inbox inbox/ --run-id live    # inbox/ 에 .md/.txt/.eml 저장 → 몇 초 안에 판단
```

LangSmith로도 보고 싶으면 `.env` 에 `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY` 를 넣으면 같은 실행이 이벤트 id·프로필 태그를 달고 올라갑니다. 넣지 않아도 로컬 추적은 항상 남습니다.

## 3. 구조

```
이벤트(JSONL 재생: LMS·메일·파일·캘린더·예약 시각)
  │  원문 도착 → 작업 공간 /sources/ 에 추가(읽기 전용)
  ▼
코드 관문: 글자까지 같은 원문이면 모델을 부르지 않고 침묵
  ▼
Deep Agent (create_deep_agent, 이벤트마다 새 스레드)
  1 원문 확인      read_file / grep  (Deep Agents 파일 도구, FilesystemBackend)
  2 이전 상태 확인  get_profile · list_items · get_calendar · search_history · list_pending
  3 새 사실인가?   중복·해결 건·예고·선호상 제외 → 침묵
  4 무엇을 할까    upsert_item(장부) · notify_user(알림) · write_file(/drafts/ 초안)
                  calendar_add · calendar_update · send_email  ← interrupt_on: 사용자 승인 후 실행
  5 record_decision(act | silent | hold, 이유, 근거)
  ▼
코드 통제: 방해금지 시간엔 알림을 대기열로, 승인 요청은 사용자에게 보이지 않게 미룸
          같은 항목·비슷한 문장 알림은 72시간 안에 다시 보내지 않음(이번에 장부 값이 바뀐 정정은 예외)
          자기 점검: 판단 뒤 장부와 캘린더가 어긋나면 에이전트에게 되돌려 한 번 더 판단
          사실 점검: 알림을 보내기 전에 날짜·시각이 원문·장부·캘린더에 있는지 대조, 없으면 막고 되돌림
          판단 기록 누락·중복, 기록과 실제 행동(알림·제안)의 불일치 표시
          도구 인자 복구: 인자 값 안에 다음 인자 태그가 섞인 호출을 나눠 고침(추적에 repaired_tool_args)
  ▼
기록: log.jsonl · traces/*.jsonl · (선택) LangSmith → render.py 가 report.html·schedule.md·calendar.ics 생성
```

| 경로 | 내용 |
|---|---|
| `app/agent.py` | Deep Agent 구성(`create_deep_agent`, `FilesystemBackend`, 쓰기 금지 권한, `interrupt_on`), 승인 루프, 추적 핸들러 |
| `app/tools.py` | 사용자 도구 11개(읽기 5, 장부 1, 알림 1, 승인 필요 외부 행동 3, 판단 기록 1)와 방해금지·중복 차단 |
| `app/store.py` | 실행별 상태(프로필·장부·캘린더·기록) |
| `app/replay.py` | 이벤트 재생기, 승인 대본/대화형 승인 |
| `app/render.py` | 보고서·일정표·ics 생성 |
| `app/watch.py` | 실시간 모드(폴더에 파일이 도착하면 처리) |
| `prompts/system.md` | 판단 절차 시스템 프롬프트 |
| `data/` | 프로필 4종, 초기 장부·캘린더, 원문 20개, 이벤트 16건, 승인 대본, 기대 판단, 홀드아웃 세트(`holdout/`) |
| `scripts/` | 판단 채점(`eval_decisions.py`), 개인화 비교(`personalize.py`) |
| `docs/` | 설명서 PDF, 핵심 실행 기록(`runs/`), 채점에 쓴 모든 재생(`eval_runs/`), 대표 실행 결과물(`example_run/`), 데모 화면(`demo/`) |

## 4. 검증 결과 요약 (자세한 표는 docs/ 설명서)

- 개발 세트(이벤트 16건, 기대 판단 data/expected.json): 최종 코드로 3번 재생 48/48 일치, 재생 뒤 장부·캘린더·발송함 내용 채점 30/30. 고치기 전 실행을 포함한 모든 재생 원본은 `docs/eval_runs/`.
- 홀드아웃(이벤트 14건, `data/holdout/`): 에이전트 프롬프트·코드를 보지 않은 별도 모델 세션이 프로필과 초기 장부만 보고 출제. 최종 코드로 2번 재생 28/28. 홀드아웃 결과를 보고 판단 규칙(프롬프트)을 고친 적은 없음(사실 점검 코드의 원문 경로 누락 1건만 홀드아웃 실행에서 발견해 고침).
- 개인화: 선호·이력·선호를 하나씩 바꾼 프로필 3개로 일주일 전체 재생. 달라져야 하는 이벤트만 달라졌는지 비교. 최종 코드로 세 프로필 모두 16/16(48/48) 기대대로. 이전 코드 실행에서는 방해금지 없음 프로필에 불필요한 행동 1건이 있었고, 원인(깨진 도구 인자)을 고쳤습니다.
- 핵심 실행 기록 11건: `docs/runs/` (행동·침묵·보류·승인 거절·수정 승인·개인화).

## 5. 알려진 한계

- 예제 데이터는 실제 학사 시스템 형식을 본뜬 가상 일주일입니다. LearnUs·Gmail·Google Calendar 실연동은 하지 않았고(로컬 이벤트 재생), 메일 발송은 outbox 기록, 캘린더는 로컬 JSON + ics 내보내기입니다.
- 판단은 LLM이 하므로 같은 입력에도 드물게 결과가 달라질 수 있습니다. 평가 규모(개발 16건, 홀드아웃 14건)가 작고 실제 사용자 실험은 하지 않았습니다.
- 사실 점검은 날짜·시각만 대조합니다. LangSmith는 환경변수로 켤 수 있게만 연결했고 제출 기록은 로컬 추적입니다.
- 승인 대기 중인 실행 상태는 메모리 체크포인터에 있어 프로세스를 끄면 사라집니다(재생기는 같은 프로세스 안에서 승인을 받습니다).
- 이벤트 하나에 모델 호출 5~12번, 약 1분이 걸립니다(claude-haiku-5-5 기준).
