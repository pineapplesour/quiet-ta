#!/usr/bin/env bash
# 설치 + 일주일 이벤트 재생 + 판단 채점. 결과: var/<run_id>/out/report.html
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
[ -f .env ] || { cp .env.example .env; echo ".env 를 만들었어요. ANTHROPIC_API_KEY 를 채운 뒤 다시 실행하세요."; exit 1; }
RUN="demo-$(date +%Y%m%d-%H%M%S)"
.venv/bin/python -m app.replay --run-id "$RUN" "$@"
.venv/bin/python scripts/eval_decisions.py "var/$RUN"
echo "열어 보기: var/$RUN/out/report.html"
