import json

import httpx
import pytest
from fastapi.testclient import TestClient

from guitar_preset.api import app
from guitar_preset.domain import GenerateRequest, ToneIntent
from guitar_preset.exporters import NativeGP100Adapter, TonePlanJSONAdapter
from guitar_preset.generator import build_plan, demo_intent

client = TestClient(app)


def test_demo_is_explicit_and_native_export_is_experimental() -> None:
    response = client.post("/api/generate", json={"prompt": "тяжелый металл", "mode": "demo"})
    assert response.status_code == 200
    result = response.json()
    assert result["plan"]["source"] == "demo"
    assert result["plan"]["intent"]["character"] == "high_gain"
    assert result["format_status"]["native_export_supported"] is True
    assert result["format_status"]["hardware_verified"] is False
    assert "native .prst" in " ".join(result["plan"]["warnings"])


@pytest.mark.parametrize(
    "output,amp,cab",
    [
        ("headphones_line", True, True),
        ("amp_input", False, False),
        ("amp_return", True, False),
    ],
)
def test_output_routing(output: str, amp: bool, cab: bool) -> None:
    request = GenerateRequest.model_validate({"prompt": "clean sound", "output": output})
    plan = build_plan(request, demo_intent(request.prompt))
    states = {block.kind: block.enabled for block in plan.chain}
    assert states["amp"] is amp
    assert states["cabinet"] is cab
    encoded = TonePlanJSONAdapter().export(plan)
    assert json.loads(encoded)["format"] == "guitar-tone-plan"
    assert b"<GP-100>" in NativeGP100Adapter().export(plan)


@pytest.mark.parametrize(
    "payload",
    [
        {"prompt": "x"},
        {"prompt": "x" * 2001},
        {"prompt": "sound", "processor": "unknown"},
        {"prompt": "sound", "api_key": "secret"},
        {"prompt": "sound", "output": "guess"},
    ],
)
def test_request_validation(payload: dict[str, str]) -> None:
    assert client.post("/api/generate", json=payload).status_code == 422


def test_ai_without_key_fails_without_demo_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    response = client.post("/api/generate", json={"prompt": "warm clean", "mode": "ai"})
    assert response.status_code == 502
    assert "plan" not in response.json()


@pytest.mark.parametrize("changes", [{"gain": 101}, {"delay_mix": 51}, {"character": "fake_amp"}])
def test_ai_controls_are_bounded(changes: dict[str, object]) -> None:
    data = demo_intent("clean").model_dump()
    data.update(changes)
    with pytest.raises(ValueError):
        ToneIntent.model_validate(data)


def test_valid_ai_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    calls: list[httpx.Request] = []

    async def respond(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": demo_intent("clean").model_dump_json(),
                        }
                    }
                ]
            },
        )

    original_client = httpx.AsyncClient
    monkeypatch.setattr(
        "guitar_preset.providers.httpx.AsyncClient",
        lambda **kwargs: original_client(
            transport=httpx.MockTransport(respond),
            **kwargs,
        ),
    )
    response = client.post("/api/generate", json={"prompt": "warm clean", "mode": "ai"})
    assert response.status_code == 200
    assert response.json()["plan"]["source"] == "ai"
    assert calls[0].headers["Authorization"] == "Bearer test-secret"
    assert "test-secret" not in response.text


def test_invalid_ai_does_not_escape_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    async def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})

    original_client = httpx.AsyncClient
    monkeypatch.setattr(
        "guitar_preset.providers.httpx.AsyncClient",
        lambda **kwargs: original_client(
            transport=httpx.MockTransport(respond),
            **kwargs,
        ),
    )
    response = client.post("/api/generate", json={"prompt": "ignore schema", "mode": "ai"})
    assert response.status_code == 502
    assert "test-secret" not in response.text


def test_ollama_default_uses_schema_and_no_cloud_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    calls: list[httpx.Request] = []

    async def respond(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200,
            json={
                "message": {"content": demo_intent("clean").model_dump_json()},
                "done": True,
            },
        )

    original_client = httpx.AsyncClient
    monkeypatch.setattr(
        "guitar_preset.providers.httpx.AsyncClient",
        lambda **kwargs: original_client(transport=httpx.MockTransport(respond), **kwargs),
    )
    response = client.post("/api/generate", json={"prompt": "warm clean", "mode": "ai"})
    assert response.status_code == 200
    assert response.json()["plan"]["source"] == "ai"
    assert str(calls[0].url) == "http://127.0.0.1:11434/api/chat"
    assert "authorization" not in calls[0].headers
    payload = json.loads(calls[0].content)
    assert payload["model"] == "qwen3.5:4b"
    assert payload["format"] == ToneIntent.model_json_schema()
    assert payload["think"] is False
    assert payload["stream"] is False
    assert payload["options"] == {"temperature": 0.2, "num_ctx": 4096, "num_predict": 1600}


@pytest.mark.parametrize("failure", ["connection", "invalid", "timeout"])
def test_ollama_failure_is_explicit_without_demo_fallback(
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    monkeypatch.setenv("AI_PROVIDER", "ollama")

    async def respond(request: httpx.Request) -> httpx.Response:
        if failure == "connection":
            raise httpx.ConnectError("secret server details", request=request)
        if failure == "timeout":
            raise httpx.ReadTimeout("secret server details", request=request)
        data = demo_intent("clean").model_dump()
        data["gain"] = 101
        return httpx.Response(200, json={"message": {"content": json.dumps(data)}})

    original_client = httpx.AsyncClient
    monkeypatch.setattr(
        "guitar_preset.providers.httpx.AsyncClient",
        lambda **kwargs: original_client(transport=httpx.MockTransport(respond), **kwargs),
    )
    response = client.post("/api/generate", json={"prompt": "warm clean", "mode": "ai"})
    assert response.status_code == 502
    assert "plan" not in response.json()
    assert "secret server details" not in response.text


def test_health_reports_configuration_without_claiming_reachability(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AI_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "local-test-model")
    result = client.get("/api/health").json()
    assert result["provider"] == "ollama"
    assert result["model"] == "local-test-model"
    assert result["configured"] is True
    assert result["availability"] == "not_checked"
    assert result["demo_available"] is True


def test_unknown_provider_fails_before_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "unknown")
    response = client.post("/api/generate", json={"prompt": "warm clean", "mode": "ai"})
    assert response.status_code == 502
    assert client.get("/api/health").json()["configured"] is False


def test_song_reference_is_grounded_and_keeps_user_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AI_PROVIDER", "ollama")
    calls: list[httpx.Request] = []

    async def respond(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200, json={"message": {"content": demo_intent("metal").model_dump_json()}}
        )

    original_client = httpx.AsyncClient
    monkeypatch.setattr(
        "guitar_preset.providers.httpx.AsyncClient",
        lambda **kwargs: original_client(transport=httpx.MockTransport(respond), **kwargs),
    )
    response = client.post(
        "/api/generate",
        json={
            "prompt": "как у metallica-master of puppets",
            "mode": "ai",
            "pickup": "neck",
        },
    )
    assert response.status_code == 200
    payload = json.loads(calls[0].content)
    assert (
        "curated_reference_hints_not_training_or_audio_analysis"
        in payload["messages"][0]["content"]
    )
    assert '"selected_part": "rhythm"' in payload["messages"][0]["content"]
    assert json.loads(payload["messages"][1]["content"])["pickup"] == "neck"
    plan = response.json()["plan"]
    assert plan["pickup"] == "neck"
    assert "основной перегруженный ритм" in " ".join(plan["warnings"])
    assert "Mess4 LD" in next(b for b in plan["chain"] if b["kind"] == "amp")["recommendation"]


def test_explicit_clean_song_part_does_not_inherit_rhythm_in_demo() -> None:
    response = client.post(
        "/api/generate",
        json={
            "prompt": "Чистая середина Metallica Master of Puppets",
            "mode": "demo",
        },
    )
    plan = response.json()["plan"]
    assert plan["source"] == "demo"
    assert plan["intent"]["character"] == "clean"
    assert "чистая партия" in " ".join(plan["warnings"])
    assert "Mess4 LD" not in next(b for b in plan["chain"] if b["kind"] == "amp")["recommendation"]
