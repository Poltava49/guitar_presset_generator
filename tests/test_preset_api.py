# ruff: noqa: S314 -- only serializer output is parsed in tests
from xml.etree import ElementTree as ET

from fastapi.testclient import TestClient

from guitar_preset.api import app

client = TestClient(app)


def test_prompt_to_native_download_needs_no_uploaded_file() -> None:
    generated = client.post(
        "/api/generate",
        json={
            "prompt": "Хочу звук как у Metallica — Master of Puppets",
            "mode": "demo",
        },
    )
    assert generated.status_code == 200
    plan = generated.json()["plan"]
    body = {"intent": plan["intent"], "output": plan["output"]}
    preview = client.post("/api/preset/preview", json=body)
    assert preview.status_code == 200
    assert preview.json()["template_required"] is False
    assert preview.json()["hardware_verified"] is False
    assert [e["module"] for e in preview.json()["preset"]["effects"]] == [
        "PRE",
        "DST",
        "AMP",
        "NR",
        "CAB",
        "EQ",
        "MOD",
        "DLY",
        "RVB",
    ]
    assert [e["routing_position"] for e in preview.json()["preset"]["effects"]] == list(range(9))
    download = client.post("/api/preset/export", json=body)
    assert download.status_code == 200
    assert "tonecraft.prst" in download.headers["content-disposition"]
    root = ET.fromstring(download.content)
    amp = root.find("presets/Effect[@effectModuleName='AMP']")
    assert amp is not None
    assert amp.get("effectCode") == "117440597"
    drive = root.find("presets/Effect[@effectModuleName='DST']")
    assert drive is not None
    assert drive.get("effectState") == "0"
    assert client.get("/api/health").json()["template_required"] is False


def test_standalone_download_rejects_invalid_or_control_character_input() -> None:
    assert client.post("/api/preset/export", json={"intent": {}}).status_code == 422
    plan = client.post("/api/generate", json={"prompt": "clean jazz", "mode": "demo"}).json()[
        "plan"
    ]
    plan["intent"]["name"] = "A\x00B"
    body = {"intent": plan["intent"], "output": "headphones_line"}
    assert client.post("/api/preset/preview", json=body).status_code == 422
    assert client.post("/api/preset/export", json=body).status_code == 422
