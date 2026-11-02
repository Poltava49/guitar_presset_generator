"""Independent native-contract checks, not a hardware compatibility claim."""

# ruff: noqa: S314 -- parsing only XML generated locally by the tested serializer

from typing import Any
from xml.etree import ElementTree as ET

import pytest

from guitar_preset.gp100 import PresetValidationError, inspect_template
from guitar_preset.standalone import build_standalone


def intent(**updates: Any) -> dict[str, Any]:
    result = {
        "name": "Puppets rhythm",
        "character": "high_gain",
        "gain": 75,
        "bass": 55,
        "mids": 30,
        "treble": 65,
        "presence": 60,
        "compression": 0,
        "gate": 35,
        "delay_mix": 0,
        "delay_ms": 420,
        "reverb_mix": 0,
    }
    result.update(updates)
    return result


def required(root: ET.Element, path: str) -> ET.Element:
    element = root.find(path)
    assert element is not None
    return element


def test_metal_rhythm_emits_native_factory_only_envelope_without_upload() -> None:
    data, warnings = build_standalone(intent(), "headphones_line")
    root = ET.fromstring(data)
    assert root.tag == "GP-100"
    info = required(root, "preset_info")
    assert info.get("product") == "GP-100"
    assert info.get("count") == "1"
    preset = required(root, "presets")
    assert preset.get("ppIRNum") == "27"
    assert preset.get("ppName") == "Puppets rhythm"
    assert len(preset.findall("Effect")) == 9
    assert {e.get("x") for e in preset.findall("Effect")} == set(map(str, range(9)))
    amp = required(preset, "Effect[@effectModuleName='AMP']")
    assert amp.get("effectName") == "Mess4 LD"
    assert amp.get("effectCode") == "117440597"
    assert [amp.get(f"params_{i}") for i in range(6)] == [
        "74",
        "59",
        "40",
        "54",
        "30",
        "64",
    ]
    cabinet = required(preset, "Effect[@effectModuleName='CAB']")
    assert cabinet.get("effectCode") == "167772194"
    assert cabinet.get("params_1") == "50"
    assert "params_0" not in cabinet.attrib
    assert all(int(e.attrib["effectCode"]) & 0x100000 == 0 for e in preset.findall("Effect"))
    assert all(v == "65535" for v in required(preset, "ppCtrl").attrib.values())
    for target in required(preset, "ppEXP1"):
        assert target.get("expMId") == "65535"
    assert any("не проверен" in w for w in warnings)
    assert inspect_template(data)["preset_name"] == "Puppets rhythm"


def test_zero_wet_controls_really_disable_effects_and_100_gain_is_99() -> None:
    data, _ = build_standalone(intent(gain=100), "headphones_line")
    root = ET.fromstring(data)
    assert required(root, "presets/Effect[@effectModuleName='AMP']").get("params_0") == "99"
    for module in ("PRE", "MOD", "DLY", "RVB"):
        assert (
            required(root, f"presets/Effect[@effectModuleName='{module}']").get("effectState")
            == "0"
        )


@pytest.mark.parametrize(
    "output, amp_on, cab_on",
    [
        ("headphones_line", "1", "1"),
        ("amp_input", "0", "0"),
        ("amp_return", "1", "0"),
    ],
)
def test_output_hardware_routing(output: str, amp_on: str, cab_on: str) -> None:
    data, _ = build_standalone(intent(), output)
    root = ET.fromstring(data)
    assert required(root, "presets/Effect[@effectModuleName='AMP']").get("effectState") == amp_on
    assert required(root, "presets/Effect[@effectModuleName='CAB']").get("effectState") == cab_on


@pytest.mark.parametrize("character, code", [("clean", "117440516"), ("crunch", "117440565")])
def test_clean_and_crunch_use_real_algorithms(character: str, code: str) -> None:
    data, _ = build_standalone(intent(character=character), "headphones_line")
    root = ET.fromstring(data)
    assert required(root, "presets/Effect[@effectModuleName='AMP']").get("effectCode") == code
    assert required(root, "presets/Effect[@effectModuleName='DST']").get("effectState") == "0"


def test_echo_ms_and_room_mix_are_distinct_controls() -> None:
    data, _ = build_standalone(intent(delay_mix=12, delay_ms=420, reverb_mix=8), "headphones_line")
    root = ET.fromstring(data)
    delay = required(root, "presets/Effect[@effectModuleName='DLY']")
    assert delay.get("effectState") == "1"
    assert delay.get("params_0") == "12"
    assert delay.get("params_1") == "420"
    room = required(root, "presets/Effect[@effectModuleName='RVB']")
    assert room.get("effectState") == "1"
    assert room.get("params_0") == "8"


@pytest.mark.parametrize(
    "changes",
    [
        {"gain": 101},
        {"gain": -1},
        {"gain": True},
        {"gain": 1.2},
        {"delay_ms": 0},
        {"delay_mix": 51},
        {"name": ""},
        {"name": "x" * 41},
        {"name": "A\x00B"},
        {"character": "<unknown>"},
        {"gain": float("nan")},
    ],
)
def test_untrusted_model_values_fail_closed(changes: dict[str, Any]) -> None:
    with pytest.raises(PresetValidationError):
        build_standalone(intent(**changes), "headphones_line")


def test_model_cannot_inject_xml_or_entities_through_name() -> None:
    name = "<!DOCTYPE x>"
    data, _ = build_standalone(intent(name=name), "headphones_line")
    assert b"<!DOCTYPE" not in data
    assert required(ET.fromstring(data), "presets").get("ppName") == name
    with pytest.raises(PresetValidationError):
        build_standalone(intent(), "<external>")


def test_unicode_names_are_kept_out_of_unverified_native_name_field() -> None:
    data, warnings = build_standalone(intent(name="Мастер кукол"), "headphones_line")
    assert required(ET.fromstring(data), "presets").get("ppName") == "Tonecraft"
    assert any("ASCII" in warning for warning in warnings)
