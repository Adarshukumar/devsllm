"""Liquid Playground (https://playground.liquid.ai) provider.

Uses the site's internal chat API with browser session cookies.
"""

import json
import os
import time
import uuid
from typing import Any, Dict, List, Optional

from devsllm.net._http import compat as requests

from devsllm.providers.base import (
    BaseChat,
    BaseCompletions,
    OpenAICompatibleProvider,
    SimpleModelList,
)
from devsllm.providers.utils import (
    ChatCompletion,
    ChatCompletionChunk,
    ChatCompletionMessage,
    Choice,
    ChoiceDelta,
    CompletionUsage,
    count_tokens,
    format_prompt,
)

BASE_URL = "https://playground.liquid.ai"
MODELS = {
    "lfm2.5-24b-a2b": "lfm2.5-24b-a2b-20261027",
    "lfm2.5-24b-a2b-20261027": "lfm2.5-24b-a2b-20261027",
    "lfm3-1.7b": "lfm3-1.7b-20250904",
    "lfm3-1.7b-20250904": "lfm3-1.7b-20250904",
    "lfm3-2.9b": "lfm3-2.9b-20250904",
    "lfm3-2.9b-20250904": "lfm3-2.9b-20250904",
    "lfm3-8b": "lfm3-8b-20250904",
    "lfm3-8b-20250904": "lfm3-8b-20250904",
    "lfm3-3b": "lfm3-3b-20250904",
    "lfm3-3b-20250904": "lfm3-3b-20250904",
    "lfm3-vl-2b": "lfm3-vl-2b",
    "lfm3-vl-3b": "lfm3-vl-3b",
    "lfm3-vl-8b": "lfm3-vl-8b",
    "lfm3-audio-2b": "lfm3-audio-2b",
    "lfm3-omni-2b": "lfm3-omni-2b",
    "lfm2.5-1.2b": "lfm2.5-1.2b-20251007",
    "lfm2.5-1.2b-20251007": "lfm2.5-1.2b-20251007",
    "lfm2.5-1.2b-jp": "lfm2.5-1.2b-jp-20251007",
    "lfm2.5-1.2b-jp-20251007": "lfm2.5-1.2b-jp-20251007",
    "lfm2.5-3b": "lfm2.5-3b-20251007",
    "lfm2.5-3b-20251007": "lfm2.5-3b-20251007",
    "lfm2.5-vl-3b": "lfm2.5-vl-3b-20251007",
    "lfm2.5-vl-3b-20251007": "lfm2.5-vl-3b-20251007",
    "lfm2.5-12b-a2b": "lfm2.5-12b-a2b-20251001",
    "lfm2.5-12b-a2b-20251001": "lfm2.5-12b-a2b-20251001",
}
AVAILABLE_MODELS = list(MODELS.keys())
DEFAULT_MODEL = "lfm2.5-24b-a2b"

def _get_user_id(session, cookie_header: str) -> Optional[str]:
    """Read the user ID from the caller's own authenticated session."""
    response = session.get(
        f"{BASE_URL}/api/auth/session",
        headers={"Cookie": cookie_header, "Referer": f"{BASE_URL}/chat"},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    return (data.get("user") or {}).get("id") if isinstance(data, dict) else None


class Completions(BaseCompletions):
    def __init__(self, client: "Liquid"):
        self._client = client

    def create(self, *, model=None, messages=None, stream=False, **kwargs):
        model = model or self._client.default_model
        model_slug = MODELS.get(model, model)
        messages = messages or []
        try:
            prompt = format_prompt(messages)
        except Exception:
            prompt = "\n".join(f"{m.get('role', 'user')}: {m.get('content', '')}" for m in messages)

        s = self._client.session
        cookie_header = self._client.session_cookie
        user_id = _get_user_id(s, cookie_header)
        payload = {"userId": user_id} if user_id else {}
        r = s.post(
            f"{BASE_URL}/api/chats",
            headers={
                "Content-Type": "application/json",
                "Cookie": cookie_header,
                "Referer": f"{BASE_URL}/chat",
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
            },
            json=payload,
            timeout=60,
        )
        r.raise_for_status()
        chat_id = r.json().get("newChat", {}).get("id") or r.json().get("id")
        if not chat_id:
            raise ValueError("Liquid did not return a chat ID")

        resp = s.post(
            f"{BASE_URL}/api/chats/{chat_id}/messages/stream",
            headers={
                "Content-Type": "application/json",
                "Accept": "*/*",
                "Cookie": cookie_header,
                "Referer": f"{BASE_URL}/chat",
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
            },
            json={
                "content": prompt,
                "modelSlug": model_slug,
                "parentMessageId": None,
                "addons": [],
                "mode": "completion",
                "imageUuids": [],
            },
            timeout=180,
            stream=True,
        )
        resp.raise_for_status()

        content = resp.text
        out = []
        for line in content.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("0:"):
                try:
                    s2 = json.loads(line[2:])
                    if isinstance(s2, str):
                        out.append(s2)
                except Exception:
                    try:
                        s3 = line[2:]
                        if s3.startswith('"') and s3.endswith('"'):
                            s3 = json.loads(s3)
                        out.append(s3)
                    except Exception:
                        pass
                continue
        final = "".join(out).strip()
        if not final and "</think>" in content:
            final = content.split("</think>")[-1].strip()
        if not final:
            raise ValueError("Liquid returned no parseable text")

        request_id = f"chatcmpl-{uuid.uuid4()}"
        created_time = int(time.time())
        if stream:
            def gen():
                yield ChatCompletionChunk(
                    id=request_id,
                    created=created_time,
                    model=model,
                    choices=[Choice(index=0, delta=ChoiceDelta(content=final), finish_reason=None)],
                )
                yield ChatCompletionChunk(
                    id=request_id,
                    created=created_time,
                    model=model,
                    choices=[Choice(index=0, delta=ChoiceDelta(content=""), finish_reason="stop")],
                )
            return gen()

        return ChatCompletion(
            id=request_id,
            created=created_time,
            model=model,
            choices=[Choice(index=0, message=ChatCompletionMessage(role="assistant", content=final), finish_reason="stop")],
            usage=CompletionUsage(
                prompt_tokens=count_tokens(prompt),
                completion_tokens=count_tokens(final),
                total_tokens=count_tokens(prompt) + count_tokens(final),
            ),
        )


class Chat(BaseChat):
    def __init__(self, client: "Liquid"):
        self.completions = Completions(client)


class Liquid(OpenAICompatibleProvider):
    required_auth = True
    AVAILABLE_MODELS = AVAILABLE_MODELS

    def __init__(self, api_key=None, *, session_cookie=None, proxies=None, **kwargs):
        # Never ship or reuse another person's browser session.
        self.session_cookie = session_cookie or os.environ.get("DEVSLLM_LIQUID_COOKIE")
        if not self.session_cookie:
            raise ValueError("Liquid requires your own session cookie in DEVSLLM_LIQUID_COOKIE")
        super().__init__(proxies=proxies)
        self.default_model = DEFAULT_MODEL
        self.chat = Chat(self)
        self.api_key = api_key

    @property
    def models(self):
        return SimpleModelList(AVAILABLE_MODELS)

    @classmethod
    def get_models(cls):
        return AVAILABLE_MODELS


if __name__ == "__main__":
    c = Liquid()
    try:
        r = c.chat.completions.create(model="lfm2.5-24b-a2b", messages=[{"role": "user", "content": "Hello, how are you?"}], stream=False)
        if r.choices and r.choices[0].message and r.choices[0].message.content:
            print(r.choices[0].message.content)
    except Exception as e:
        print(e)
        raise
