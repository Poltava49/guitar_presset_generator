"""Synthetic fixtures exercise the file contract, not physical pedal compatibility."""

# ruff: noqa: S314 -- XML here is exclusively locally constructed synthetic test data

from typing import Any
from xml.etree import ElementTree as ET

import pytest

from guitar_preset.gp100 import (
    MAX_TEMPLATE_BYTES,
    PresetValidationError,
    export_prst,
    inspect_template,
)


def required(root: ET.Element, path: str) -> ET.Element:
    element = root.find(path)
    assert element is not None
    return element


def template() -> bytes:
    root = ET.Element("GP-100")
    ET.SubElement(
        root,
        "preset_info",
        product="GP-100",
        count="1",
        firmware="1.8",
        software="1.2.0",
    )
    preset = ET.SubElement(
        root, "presets", ppName="Synthetic", ppVolume="35", ppBPM="120", unknown="keep"
    )
    for i, module in enumerate(("PRE", "DST", "AMP", "NR", "CAB", "EQ", "MOD", "DLY", "RVB")):
        attrs = {
            "effectModuleName": module,
            "effectName": "Unknown",
            "effectCode": str(i + 1),
            "effectState": "0",
            "x": str(i),
            "y": "0",
        }
        attrs.update({f"params_{n}": "65535" for n in range(15)})
        if module == "AMP":
            attrs.update(effectName="UK 800", effectCode="117440565")
            attrs.update({f"params_{n}": "50" for n in range(6)})
            attrs["params_6"] = "99"
        ET.SubElement(preset, "Effect", attrs)
    ET.SubElement(preset, "ppCtrl", c11="65535")
    ET.SubElement(preset, "future", opaque="keep")
    return bytes(ET.tostring(root))


def test_inspection_exposes_only_known_parameters() -> None:
    result = inspect_template(template())
    amp = next(e for e in result["effects"] if e["module"] == "AMP")
    assert amp["editable_parameters"] == [
        "Gain",
        "PRES",
        "Master",
        "Bass",
        "Middle",
        "Treble",
    ]
    assert result["firmware"] == "1.8"
    assert result["limitations"]


def test_updates_parameters_preserving_opaque_fields() -> None:
    original = ET.fromstring(template())
    result = ET.fromstring(
        export_prst(
            template(),
            {
                "name": "A & B",
                "effects": [
                    {
                        "module": "AMP",
                        "name": "UK 800",
                        "enabled": True,
                        "parameters": {"Gain": 32, "Bass": 44},
                    }
                ],
            },
        )
    )
    assert required(result, "preset_info").attrib == required(original, "preset_info").attrib
    preset = required(result, "presets")
    assert preset.get("ppName") == "A & B"
    assert preset.get("unknown") == "keep"
    assert required(preset, "future").get("opaque") == "keep"
    amp = required(preset, "Effect[@effectModuleName='AMP']")
    assert amp.get("params_0") == "32"
    assert amp.get("params_3") == "44"
    assert amp.get("params_6") == "99"
    assert amp.get("params_14") == "65535"
    assert amp.get("effectState") == "1"


@pytest.mark.parametrize(
    "payload",
    [
        b"<!DOCTYPE GP-100 [<!ENTITY x 'abc'>]><GP-100/>",
        b"<GP-200/>",
        b"broken",
        b"x" * (MAX_TEMPLATE_BYTES + 1),
        b"\xff\xfe<\x00G\x00P\x00-\x001\x000\x000\x00/\x00>\x00",
    ],
)
def test_rejects_invalid_or_unsafe_templates(payload: bytes) -> None:
    with pytest.raises(PresetValidationError):
        inspect_template(payload)


@pytest.mark.parametrize(
    "tone",
    [
        {"name": "x" * 17},
        {"patch_volume": 100},
        {"bpm": True},
        {"firmware": "2.0"},
        {"effects": [{"module": "AMP", "name": "Mess4 LD"}]},
        {"effects": [{"module": "AMP", "parameters": {"Gain": 100}}]},
        {"effects": [{"module": "AMP", "parameters": {"Gain": float("nan")}}]},
        {"effects": [{"module": "AMP", "parameters": {"Foo": 1}}]},
        {"effects": [{"module": "CAB", "parameters": {"Volume": 1}}]},
        {"effects": [{"module": "AMP", "enabled": "yes"}]},
        {"effects": [{"module": "AMP"}, {"module": "AMP"}]},
    ],
)
def test_rejects_unsupported_edits(tone: dict[str, Any]) -> None:
    with pytest.raises(PresetValidationError):
        export_prst(template(), tone)


def test_rejects_duplicate_modules_and_bulk_files() -> None:
    root = ET.fromstring(template())
    required(root, "presets/Effect").set("effectModuleName", "AMP")
    with pytest.raises(PresetValidationError):
        inspect_template(ET.tostring(root))
    root = ET.fromstring(template())
    required(root, "preset_info").set("count", "2")
    with pytest.raises(PresetValidationError):
        inspect_template(ET.tostring(root))


def test_delay_time_edit_is_blocked_until_xml_scaling_is_verified() -> None:
    root = ET.fromstring(template())
    delay = required(root, "presets/Effect[@effectModuleName='DLY']")
    delay.set("effectCode", "184549378")
    delay.set("effectName", "M-Echo")
    delay.set("params_1", "500")
    data = bytes(ET.tostring(root))
    inspection = inspect_template(data)
    delay_info = next(e for e in inspection["effects"] if e["module"] == "DLY")
    assert "Time" not in delay_info["editable_parameters"]
    with pytest.raises(PresetValidationError):
        export_prst(data, {"effects": [{"module": "DLY", "parameters": {"Time": 400}}]})
