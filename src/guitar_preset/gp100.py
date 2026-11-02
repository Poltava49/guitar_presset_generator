"""Conservative GP-100 XML editing. Files still require editor/hardware testing.

Only edit parameters of algorithms already present in a user-owned template.
Unknown fields, expression controls, routing and firmware metadata are retained.
"""

from __future__ import annotations

import math
from typing import Any, TypedDict, cast

# ElementTree is used for serialization/types; parsing uses defusedxml.
from xml.etree import ElementTree as ET  # nosec B405

from defusedxml import ElementTree as SafeET  # type: ignore[import-untyped]
from defusedxml.common import DefusedXmlException  # type: ignore[import-untyped]

MAX_TEMPLATE_BYTES = 256 * 1024
MODULES = frozenset(("PRE", "DST", "AMP", "NR", "CAB", "EQ", "MOD", "DLY", "RVB"))
LIMITATIONS = (
    "Template-based editing only; algorithms and custom IRs are not replaced.",
    "Community-documented parameter mapping; not verified on physical hardware.",
    "Import into the official GP-100 editor and audition before use.",
)

# Factual names, IDs and parameter ordering from the catalog described in docs.
# Deliberately exclude algorithms with uncertain or firmware-specific layouts.
CATALOG = {
    ("AMP", 117440565): (
        "UK 800",
        ("Gain", "PRES", "Master", "Bass", "Middle", "Treble"),
    ),
    ("AMP", 117440597): (
        "Mess4 LD",
        ("Gain", "PRES", "Master", "Bass", "Middle", "Treble"),
    ),
    ("DST", 50331648): ("Green OD", ("Gain", "Tone", "VOL")),
    ("DLY", 184549378): ("M-Echo", ("Mix", "Time", "FdBk", "Sync", "Tail")),
    ("RVB", 201326592): ("Room", ("Mix", "PreDly", "Decay", "Trail")),
}


class PresetValidationError(ValueError):
    """The input cannot be safely interpreted as a supported GP-100 template."""


def _parse(template: bytes) -> tuple[ET.Element, ET.Element]:
    if not isinstance(template, bytes) or not template or len(template) > MAX_TEMPLATE_BYTES:
        raise PresetValidationError("Template must be 1–262144 bytes.")
    try:
        text = template.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise PresetValidationError("Only UTF-8 GP-100 XML is supported.") from exc
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
        raise PresetValidationError("DTD and entity declarations are forbidden.")
    try:
        root = SafeET.fromstring(text)
    except (ET.ParseError, DefusedXmlException) as exc:
        raise PresetValidationError("Malformed XML template.") from exc
    if root.tag != "GP-100":
        raise PresetValidationError("Expected GP-100 XML, not another processor's preset.")
    presets = root.findall("presets")
    info = root.findall("preset_info")
    if len(presets) != 1 or len(info) != 1 or info[0].get("product") != "GP-100":
        raise PresetValidationError("Exactly one GP-100 preset and preset_info are required.")
    if info[0].get("count") != "1":
        raise PresetValidationError("Only single-preset exports are supported.")
    effects = presets[0].findall("Effect")
    if len(effects) != 9 or {e.get("effectModuleName") for e in effects} != MODULES:
        raise PresetValidationError("Expected one instance of each of the nine GP-100 modules.")
    for effect in effects:
        try:
            int(effect.attrib["effectCode"])
        except (ValueError, KeyError) as exc:
            raise PresetValidationError("Each effect requires a numeric effectCode.") from exc
        if effect.get("effectState") not in ("0", "1"):
            raise PresetValidationError("Invalid effect on/off state.")
    return root, presets[0]


class InspectedEffect(TypedDict):
    module: str
    name: str
    code: int
    enabled: bool
    editable_parameters: list[str]
    routing_position: int | None


class TemplateInspection(TypedDict):
    processor: str
    firmware: str | None
    software: str | None
    preset_name: str
    effects: list[InspectedEffect]
    limitations: list[str]


def inspect_template(template: bytes) -> TemplateInspection:
    root, preset = _parse(template)
    info = root.find("preset_info")
    if info is None:
        raise PresetValidationError("Missing preset_info.")
    effects: list[InspectedEffect] = []
    for effect in preset.findall("Effect"):
        module, code = (
            effect.attrib["effectModuleName"],
            int(effect.attrib["effectCode"]),
        )
        entry = CATALOG.get((module, code))
        try:
            position = int(effect.get("x", ""))
        except ValueError:
            position = None
        effects.append(
            {
                "module": module,
                "name": effect.get("effectName", ""),
                "code": code,
                "enabled": effect.get("effectState") == "1",
                "routing_position": position,
                "editable_parameters": [p for p in entry[1] if (module, p) != ("DLY", "Time")]
                if entry
                else [],
            }
        )
    effects.sort(
        key=lambda item: item["routing_position"] if item["routing_position"] is not None else 9999
    )
    return {
        "processor": "Valeton GP-100",
        "firmware": info.get("firmware"),
        "software": info.get("software"),
        "preset_name": preset.get("ppName", ""),
        "effects": effects,
        "limitations": list(LIMITATIONS),
    }


def _number(value: object, lo: float, hi: float, field: str) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PresetValidationError(f"{field} must be a number.")
    if not math.isfinite(value) or not lo <= value <= hi:
        raise PresetValidationError(f"{field} must be between {lo} and {hi}.")
    return format(value, "g")


def export_prst(template: bytes, tone: dict[str, Any]) -> bytes:
    """Apply a validated, limited edit plan to a user's existing .prst XML.

    tone = {name?, patch_volume?, bpm?, effects?: [{module, name?, enabled?,
                                                  parameters?: {Gain: 30}}]}
    Unavailable algorithms/parameters fail closed instead of silently skipping.
    """
    root, preset = _parse(template)
    if not isinstance(tone, dict) or set(tone) - {
        "name",
        "patch_volume",
        "bpm",
        "effects",
    }:
        raise PresetValidationError("Unknown template edit fields.")
    if "name" in tone:
        name = tone["name"]
        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name) > 16
            or any(ord(c) < 32 for c in name)
        ):
            raise PresetValidationError("Preset name must contain 1–16 printable characters.")
        preset.set("ppName", name)
    for field, xml_field, lo, hi in (
        ("patch_volume", "ppVolume", 0, 99),
        ("bpm", "ppBPM", 40, 250),
    ):
        if field in tone:
            value = tone[field]
            if isinstance(value, bool) or not isinstance(value, int):
                raise PresetValidationError(f"{field} must be an integer.")
            preset.set(xml_field, _number(value, lo, hi, field))
    edits = tone.get("effects", [])
    if not isinstance(edits, list):
        raise PresetValidationError("effects must be a list.")
    effects = {e.attrib["effectModuleName"]: e for e in preset.findall("Effect")}
    seen = set()
    for edit in edits:
        if not isinstance(edit, dict) or set(edit) - {
            "module",
            "name",
            "enabled",
            "parameters",
        }:
            raise PresetValidationError("Unknown effect edit fields.")
        module = edit.get("module")
        if not isinstance(module, str) or module not in effects or module in seen:
            raise PresetValidationError("Unknown or duplicate effect module.")
        seen.add(module)
        effect = effects[module]
        entry = CATALOG.get((module, int(effect.attrib["effectCode"])))
        if "name" in edit and (not entry or edit["name"] != entry[0]):
            raise PresetValidationError(
                "Changing algorithms is unsupported; use a matching template."
            )
        if "enabled" in edit:
            if not isinstance(edit["enabled"], bool):
                raise PresetValidationError("enabled must be a boolean.")
            effect.set("effectState", "1" if edit["enabled"] else "0")
        parameters = edit.get("parameters", {})
        if not isinstance(parameters, dict):
            raise PresetValidationError("parameters must be an object.")
        for key, value in parameters.items():
            if not entry or key not in entry[1] or (module, key) == ("DLY", "Time"):
                raise PresetValidationError(f"Unsupported parameter {module}.{key}.")
            index = entry[1].index(key)
            xml_key = f"params_{index}"
            if xml_key not in effect.attrib or effect.attrib[xml_key] == "65535":
                raise PresetValidationError("Template does not expose this parameter.")
            lo, hi = (20, 4000) if (module, key) == ("DLY", "Time") else (0, 99)
            if key in ("Sync", "Tail", "Trail"):
                lo, hi = 0, 1
                if isinstance(value, bool) or not isinstance(value, int):
                    raise PresetValidationError(f"{key} must be 0 or 1.")
            if key == "PreDly":
                hi = 100
            effect.set(xml_key, _number(value, lo, hi, f"{module}.{key}"))
    return cast(bytes, ET.tostring(root, encoding="utf-8", xml_declaration=True))
