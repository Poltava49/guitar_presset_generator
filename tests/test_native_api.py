from xml.etree import ElementTree as ET

import pytest
from fastapi.testclient import TestClient
from test_gp100 import template

from guitar_preset.api import app

client = TestClient(app)


def body() -> dict:
    response = client.post("/api/generate", json={"prompt": "металл ритм", "mode": "demo"})
    return {
        "template_xml": template().decode(),
        "intent": response.json()["plan"]["intent"],
        "output": "headphones_line",
    }


def test_preview_and_export_apply_same_controls():
    data = body()
    preview = client.post("/api/template/preview", json=data)
    assert preview.status_code == 200
    assert preview.json()["applied"]
    assert preview.json()["hardware_verified"] is False
    result = client.post("/api/template/export", json=data)
    assert result.status_code == 200
    assert "tonecraft.prst" in result.headers["content-disposition"]
    xml = ET.fromstring(result.content)  # noqa: S314 - own generated test fixture
    amp = xml.find("presets/Effect[@effectModuleName='AMP']")
    assert amp is not None
    assert int(amp.attrib["params_0"]) == round(data["intent"]["gain"] * 99 / 100)
    assert amp.attrib["params_6"] == "99"
    assert xml.find("presets/future") is not None


def test_inspect_and_invalid_xml():
    assert (
        client.post("/api/template/inspect", json={"template_xml": template().decode()}).status_code
        == 200
    )
    response = client.post("/api/template/inspect", json={"template_xml": "<GP-200/>"})
    assert response.status_code == 422


@pytest.mark.parametrize("change", ["clean", "unknown_amp", "amp_input", "sentinel"])
def test_native_rejects_incompatible_plans(change):
    data = body()
    if change == "clean":
        data["intent"]["character"] = "clean"
    elif change == "amp_input":
        data["output"] = "amp_input"
    else:
        xml = ET.fromstring(data["template_xml"])  # noqa: S314 - own test fixture
        amp = xml.find("presets/Effect[@effectModuleName='AMP']")
        assert amp is not None
        amp.set(
            "effectCode" if change == "unknown_amp" else "params_0",
            "999" if change == "unknown_amp" else "65535",
        )
        data["template_xml"] = ET.tostring(xml).decode()
    assert client.post("/api/template/preview", json=data).status_code == 422
    assert client.post("/api/template/export", json=data).status_code == 422


def test_amp_return_disables_cabinet():
    data = body()
    data["output"] = "amp_return"
    xml = ET.fromstring(  # noqa: S314 - own generated test fixture
        client.post("/api/template/export", json=data).content
    )
    cab = xml.find("presets/Effect[@effectModuleName='CAB']")
    assert cab is not None
    assert cab.get("effectState") == "0"


def test_static_interface_is_served():
    assert client.get("/").status_code == 200
    assert "TONECRAFT" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
