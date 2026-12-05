"""환경설정과 모델 준비. 키 값은 코드에 두지 않고 환경변수(.env)로만 읽는다."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
VAR = Path(os.environ.get("QTA_VAR", ROOT / "var"))


def load_dotenv() -> None:
    """루트의 .env 를 읽는다(없으면 무시). 이미 있는 환경변수는 덮어쓰지 않는다."""
    p = ROOT / ".env"
    if os.environ.get("QTA_NO_DOTENV") == "1" or not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def model_name() -> str:
    return os.environ.get("QTA_MODEL") or os.environ.get("AI_MODEL") or "claude-haiku-5-5"


def make_model():
    """채팅 모델을 만든다.

    - QTA_MODEL 에 `openai:gpt-...` 처럼 공급자를 붙이면 langchain `init_chat_model` 로 만든다.
    - 그 밖에는 Anthropic(ChatAnthropic). ANTHROPIC_API_KEY 또는 ANTHROPIC_AUTH_TOKEN(+ANTHROPIC_BASE_URL) 사용.
    """
    load_dotenv()
    name = model_name()
    temperature = float(os.environ["QTA_TEMPERATURE"]) if os.environ.get("QTA_TEMPERATURE") else None
    if ":" in name and not name.startswith("anthropic:"):
        from langchain.chat_models import init_chat_model

        return init_chat_model(name, **({"temperature": temperature} if temperature is not None else {}))

    from langchain_anthropic import ChatAnthropic

    name = name.removeprefix("anthropic:")
    headers: dict[str, str] = {}
    if os.environ.get("AI_EXTRA_HEADERS"):
        headers.update(json.loads(os.environ["AI_EXTRA_HEADERS"]))
    token = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
    if token:
        headers["authorization"] = f"Bearer {token}"
    prefix = os.environ.get("AI_SYSTEM_PREFIX", "")

    class _Chat(ChatAnthropic):
        """게이트웨이가 시스템 프롬프트 첫 블록을 고정 문구로 요구할 때만 첫 블록을 떼어 보낸다."""

        def _get_request_payload(self, *a, **k):  # noqa: D401
            p = super()._get_request_payload(*a, **k)
            if not prefix:
                return p
            s = p.get("system") or []
            if isinstance(s, str):
                s = [{"type": "text", "text": s}]
            if s and s[0].get("text", "").startswith(prefix):
                rest = s[0]["text"][len(prefix):].lstrip()
                s = [{"type": "text", "text": prefix}] + ([{**s[0], "text": rest}] if rest else []) + s[1:]
            else:
                s = [{"type": "text", "text": prefix}] + s
            p["system"] = s
            return p

    kw = dict(
        model=name,
        max_tokens=int(os.environ.get("QTA_MAX_TOKENS", "3000")),
        temperature=temperature,
        max_retries=int(os.environ.get("QTA_MAX_RETRIES", "3")),
        timeout=float(os.environ.get("AI_TIMEOUT") or 90),
    )
    if os.environ.get("ANTHROPIC_BASE_URL"):
        kw["base_url"] = os.environ["ANTHROPIC_BASE_URL"]
    if headers:
        kw["default_headers"] = headers
    kw["api_key"] = os.environ.get("ANTHROPIC_API_KEY") or ("unused" if token else None)
    return _Chat(**{k: v for k, v in kw.items() if v is not None})


def system_prefix() -> str:
    load_dotenv()
    return os.environ.get("AI_SYSTEM_PREFIX", "")
