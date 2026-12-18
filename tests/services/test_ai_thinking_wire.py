"""What the thinking setting puts on the wire, through LiteLLM's real request mapping.

The unit tests in ``test_ai.py`` mock ``acompletion`` and only see the
arguments we hand LiteLLM. LiteLLM then maps (or silently drops) them per
model, and that mapping is where thinking control broke for the recommended
Gemini and OpenAI models. These tests run the real ``acompletion`` against a
local server and assert on the request body a provider would receive.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

from ankinote.model_presets import PRESETS
from ankinote.services.ai import DISABLE_REASONING, LiteLLMTextService
from ankinote.services.provider_factory import build_text_service
from ankinote.settings import ProviderProfile

_OPENAI_REPLY = {
    "id": "chatcmpl-test",
    "object": "chat.completion",
    "created": 0,
    "model": "test",
    "choices": [
        {
            "index": 0,
            "message": {"role": "assistant", "content": "ok"},
            "finish_reason": "stop",
        }
    ],
    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
}
_GEMINI_REPLY = {
    "candidates": [
        {
            "content": {"role": "model", "parts": [{"text": "ok"}]},
            "finishReason": "STOP",
            "index": 0,
        }
    ],
    "usageMetadata": {
        "promptTokenCount": 1,
        "candidatesTokenCount": 1,
        "totalTokenCount": 2,
    },
}
_ANTHROPIC_REPLY = {
    "id": "msg_test",
    "type": "message",
    "role": "assistant",
    "model": "test",
    "content": [{"type": "text", "text": "ok"}],
    "stop_reason": "end_turn",
    "usage": {"input_tokens": 1, "output_tokens": 1},
}


@dataclass
class _Recorder:
    url: str
    bodies: list[dict[str, Any]] = field(default_factory=list)
    headers: list[dict[str, str]] = field(default_factory=list)
    # Answer 400 to a body with ``reasoning_effort``, as a strict router does.
    reject_reasoning_effort: bool = False

    @property
    def body(self) -> dict[str, Any]:
        assert len(self.bodies) == 1, self.bodies
        return self.bodies[0]


@pytest.fixture
def provider_server() -> Iterator[_Recorder]:
    """A local stand-in for the OpenAI, Gemini and Anthropic chat endpoints."""
    recorder = _Recorder(url="")

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length))
            recorder.bodies.append(body)
            recorder.headers.append({k.lower(): v for k, v in self.headers.items()})
            if recorder.reject_reasoning_effort and "reasoning_effort" in body:
                payload = json.dumps(
                    {
                        "error": {
                            "message": "Invalid option: expected one of "
                            '"low"|"medium"|"high"',
                            "type": "invalid_request_error",
                            "param": "reasoning_effort",
                        }
                    }
                ).encode()
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return
            if "generateContent" in self.path:
                reply = _GEMINI_REPLY
            elif self.path.endswith("/messages"):
                reply = _ANTHROPIC_REPLY
            else:
                reply = _OPENAI_REPLY
            payload = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    recorder.url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        yield recorder
    finally:
        server.shutdown()
        server.server_close()


async def _send(
    server: _Recorder,
    model: str,
    reasoning_effort: str | None,
    *,
    force_openai_route: bool = False,
) -> dict[str, Any]:
    service = LiteLLMTextService(
        api_base=server.url,
        api_key="test-key",
        force_openai_route=force_openai_route,
    )
    await service.generate_text(
        model=model,
        messages=[{"role": "user", "content": "hello"}],
        temperature=0.3,
        reasoning_effort=reasoning_effort,
    )
    return server.body


async def _send_profile(
    server: _Recorder, preset_id: str, reasoning_effort: str | None
) -> dict[str, Any]:
    """Send through ``build_text_service`` with a profile saved from a preset."""
    preset = PRESETS[preset_id]
    profile = ProviderProfile(
        vendor=preset.vendor,
        model=preset.models["text"],
        base_url=server.url,
        api_key="test-key",
        preset=preset_id,
    )
    await build_text_service(profile).generate_text(
        model=profile.model,
        messages=[{"role": "user", "content": "hello"}],
        temperature=0.3,
        reasoning_effort=reasoning_effort,
    )
    return server.body


GEMINI_TEXT = PRESETS["gemini"].models["text"]
OPENAI_TEXT = PRESETS["openai"].models["text"]
ANTHROPIC_TEXT = PRESETS["anthropic"].models["text"]
DEEPSEEK_TEXT = PRESETS["deepseek"].models["text"]
BAILIAN_TEXT = PRESETS["bailian"].models["text"]
ARK_TEXT = PRESETS["volcengine"].models["text"]


@pytest.mark.asyncio
async def test_openai_preset_turns_thinking_off(provider_server: _Recorder) -> None:
    body = await _send(provider_server, OPENAI_TEXT, DISABLE_REASONING)

    assert body["reasoning_effort"] == "none"
    # Sampling temperature is accepted while reasoning is off.
    assert body["temperature"] == 0.3


@pytest.mark.asyncio
async def test_openai_preset_forwards_a_thinking_level(
    provider_server: _Recorder,
) -> None:
    body = await _send(provider_server, OPENAI_TEXT, "high")

    assert body["reasoning_effort"] == "high"
    # OpenAI rejects a non-default temperature while reasoning is on.
    assert "temperature" not in body


@pytest.mark.asyncio
async def test_gemini_preset_turns_thinking_down_to_its_floor(
    provider_server: _Recorder,
) -> None:
    body = await _send(provider_server, GEMINI_TEXT, DISABLE_REASONING)

    # Gemini 3 models cannot switch thinking off; "low" is gemini-3.8-flash's
    # lowest level (it has no "minimal", unlike flash-lite).
    thinking = body["generationConfig"]["thinkingConfig"]
    assert thinking["thinkingLevel"] == "low"
    assert thinking["includeThoughts"] is False


@pytest.mark.asyncio
async def test_gemini_preset_forwards_a_thinking_level(
    provider_server: _Recorder,
) -> None:
    body = await _send(provider_server, GEMINI_TEXT, "medium")

    assert body["generationConfig"]["thinkingConfig"]["thinkingLevel"] == "medium"


@pytest.mark.asyncio
async def test_gemini_3_keeps_its_default_temperature(
    provider_server: _Recorder,
) -> None:
    body = await _send(provider_server, GEMINI_TEXT, DISABLE_REASONING)

    # Google advises leaving Gemini 3 at its default temperature of 1.0;
    # lower values can make it loop or degrade.
    assert body["generationConfig"].get("temperature", 1.0) == 1.0


@pytest.mark.asyncio
async def test_older_gemini_keeps_the_requested_temperature(
    provider_server: _Recorder,
) -> None:
    body = await _send(provider_server, "gemini/gemini-2.5-flash", DISABLE_REASONING)

    assert body["generationConfig"]["temperature"] == 0.3


@pytest.mark.asyncio
async def test_anthropic_preset_turns_thinking_off(
    provider_server: _Recorder,
) -> None:
    body = await _send(provider_server, ANTHROPIC_TEXT, DISABLE_REASONING)

    # Haiku 5.5 thinks by default (adaptive, medium effort) when the request
    # has no ``thinking`` block; only an explicit "disabled" turns it off.
    assert body["thinking"] == {"type": "disabled"}
    assert "output_config" not in body
    # Haiku 5.5 rejects any non-default temperature with a 400.
    assert "temperature" not in body


@pytest.mark.asyncio
async def test_deepseek_preset_turns_thinking_off(provider_server: _Recorder) -> None:
    body = await _send_profile(provider_server, "deepseek", DISABLE_REASONING)

    assert body["model"] == DEEPSEEK_TEXT
    assert body["thinking"] == {"type": "disabled"}
    assert "reasoning_effort" not in body


@pytest.mark.asyncio
async def test_deepseek_preset_turns_thinking_on_for_a_level(
    provider_server: _Recorder,
) -> None:
    # DeepSeek has no levels: any level is thinking on.
    body = await _send_profile(provider_server, "deepseek", "medium")

    assert body["thinking"] == {"type": "enabled"}


@pytest.mark.asyncio
async def test_bailian_preset_turns_thinking_off(provider_server: _Recorder) -> None:
    # qwen3.8-flash thinks by default; DashScope takes reasoning_effort "none"
    # to turn it off (checked on the real API, 2026-12-11).
    body = await _send_profile(provider_server, "bailian", DISABLE_REASONING)

    assert body["model"] == BAILIAN_TEXT
    assert body["reasoning_effort"] == "none"
    assert body["temperature"] == 0.3


@pytest.mark.asyncio
async def test_bailian_preset_prints_nothing(
    provider_server: _Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    # LiteLLM looks the model up without its "dashscope/" prefix when
    # reasoning_effort is "none", and prints its provider list to stdout,
    # once per card.
    await _send_profile(provider_server, "bailian", DISABLE_REASONING)

    assert "Provider List" not in capsys.readouterr().out


@pytest.mark.asyncio
async def test_bailian_preset_forwards_a_thinking_level(
    provider_server: _Recorder,
) -> None:
    body = await _send_profile(provider_server, "bailian", "medium")

    assert body["reasoning_effort"] == "medium"


@pytest.mark.asyncio
async def test_custom_endpoint_gets_no_thinking_field_when_off(
    provider_server: _Recorder,
) -> None:
    # A local or third-party OpenAI-compatible server may reject an unknown
    # reasoning_effort value, so "off" leaves it at the server's default.
    body = await _send(
        provider_server, "Qwen/Qwen3-8B", DISABLE_REASONING, force_openai_route=True
    )

    assert "reasoning_effort" not in body
    assert "thinking" not in body


@pytest.mark.asyncio
async def test_deepseek_behind_a_custom_endpoint_gets_both_off_switches(
    provider_server: _Recorder,
) -> None:
    # Routers disagree on DeepSeek's off switch: opencode.ai honours only
    # ``thinking``, commandcode only ``reasoning_effort: "off"``; each ignores
    # the other's field, so both are sent.
    body = await _send(
        provider_server,
        "deepseek/deepseek-v4.1-flash",
        DISABLE_REASONING,
        force_openai_route=True,
    )

    assert body["model"] == "deepseek/deepseek-v4.1-flash"
    assert body["thinking"] == {"type": "disabled"}
    assert body["reasoning_effort"] == "off"


@pytest.mark.asyncio
async def test_router_rejecting_reasoning_effort_off_is_asked_again_without_it(
    provider_server: _Recorder,
) -> None:
    provider_server.reject_reasoning_effort = True
    service = LiteLLMTextService(
        api_base=provider_server.url, api_key="test-key", force_openai_route=True
    )

    answer = await service.generate_text(
        model="deepseek/deepseek-v4.1-flash",
        messages=[{"role": "user", "content": "hello"}],
        reasoning_effort=DISABLE_REASONING,
    )

    assert answer == "ok"
    first, retry = provider_server.bodies
    assert first["reasoning_effort"] == "off"
    assert "reasoning_effort" not in retry
    assert retry["thinking"] == {"type": "disabled"}


async def _send_with_system(server: _Recorder, model: str) -> dict[str, Any]:
    service = LiteLLMTextService(api_base=server.url, api_key="test-key")
    await service.generate_text(
        model=model,
        messages=[
            {"role": "system", "content": "card rules"},
            {"role": "user", "content": "hello"},
        ],
        reasoning_effort=DISABLE_REASONING,
    )
    return server.body


@pytest.mark.asyncio
async def test_anthropic_preset_marks_the_system_prompt_cacheable(
    provider_server: _Recorder,
) -> None:
    body = await _send_with_system(provider_server, ANTHROPIC_TEXT)

    # Claude caches only prompts marked with cache_control; every card of a
    # kind shares its system prompt, so later cards read it from the cache.
    assert body["system"] == [
        {"type": "text", "text": "card rules", "cache_control": {"type": "ephemeral"}}
    ]


@pytest.mark.asyncio
async def test_openai_preset_gets_no_cache_control(provider_server: _Recorder) -> None:
    body = await _send_with_system(provider_server, OPENAI_TEXT)

    # OpenAI caches long prompts by itself; the marker is Claude's.
    assert "cache_control" not in json.dumps(body)


@pytest.mark.asyncio
async def test_volcengine_preset_turns_thinking_off(provider_server: _Recorder) -> None:
    # LiteLLM's volcengine provider drops reasoning_effort; Ark takes "none"
    # for DeepSeek and Doubao models alike (checked 2026-12-13).
    body = await _send_profile(provider_server, "volcengine", DISABLE_REASONING)

    assert body["model"] == ARK_TEXT
    assert body["reasoning_effort"] == "none"
    assert "thinking" not in body


@pytest.mark.asyncio
async def test_volcengine_preset_forwards_a_thinking_level(
    provider_server: _Recorder,
) -> None:
    body = await _send_profile(provider_server, "volcengine", "medium")

    assert body["reasoning_effort"] == "medium"


@pytest.mark.asyncio
async def test_volcengine_preset_asks_again_at_the_default_when_a_level_is_refused(
    provider_server: _Recorder,
) -> None:
    # Ark lists low / high / max / none for deepseek-v4.1-flash, no "medium".
    provider_server.reject_reasoning_effort = True
    profile = ProviderProfile(
        vendor=PRESETS["volcengine"].vendor,
        model=ARK_TEXT,
        base_url=provider_server.url,
        api_key="test-key",
        preset="volcengine",
    )

    await build_text_service(profile).generate_text(
        model=ARK_TEXT,
        messages=[{"role": "user", "content": "hello"}],
        reasoning_effort="medium",
    )

    first, second = provider_server.bodies
    assert first["reasoning_effort"] == "medium"
    assert "reasoning_effort" not in second


@pytest.mark.asyncio
async def test_service_headers_reach_the_wire(provider_server: _Recorder) -> None:
    service = LiteLLMTextService(
        api_base=provider_server.url,
        api_key="test-key",
        force_openai_route=True,
        headers={"CommandCode-Session-Id": "s-1"},
    )

    for _ in range(2):
        await service.generate_text(
            model="deepseek/deepseek-v4.1-flash",
            messages=[{"role": "user", "content": "hello"}],
        )

    assert [h.get("commandcode-session-id") for h in provider_server.headers] == [
        "s-1",
        "s-1",
    ]
