"""Original experimental GP-100 XML generator; see standalone-native-evidence.md.

No third-party creative patch or software resource is bundled. Algorithm facts
come from the manufacturer's catalog; XML envelope facts come from independent
public exports. Editor acceptance and physical-pedal compatibility remain untested.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence

# ElementTree creates/serializes our own nodes; it does not parse input.
from xml.etree.ElementTree import Element, SubElement, tostring  # nosec B405

from .gp100 import PresetValidationError

WARNINGS = (
    (
        "Экспериментальный GP-100 .prst: импорт в официальном Editor "
        "и на процессоре ещё не проверен."
    ),
    (
        "Целевой XML-формат 1.8 / Editor 1.2.0; это версия формата, "
        "а не определённая версия вашего устройства."
    ),
    "Это стартовая настройка по описанию, точное совпадение с записью не измерялось.",
    "EXP и stomp-переключения не назначены; при необходимости настройте их в редакторе.",
)
FIELDS = {
    "gain": (0, 100),
    "bass": (0, 100),
    "mids": (0, 100),
    "treble": (0, 100),
    "presence": (0, 100),
    "compression": (0, 100),
    "gate": (0, 100),
    "delay_mix": (0, 50),
    "delay_ms": (20, 1000),
    "reverb_mix": (0, 50),
}


def _validated(intent: Mapping[str, object]) -> tuple[str, str, dict[str, int]]:
    name = intent.get("name")
    if not isinstance(name, str) or not name.strip() or len(name) > 40:
        raise PresetValidationError("name must contain 1–40 characters")
    if any(not char.isprintable() for char in name):
        raise PresetValidationError("name must contain printable characters only")
    character = intent.get("character")
    if character not in ("clean", "crunch", "high_gain"):
        raise PresetValidationError("unsupported tone character")
    values = {}
    for field, (lo, hi) in FIELDS.items():
        value = intent.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
            raise PresetValidationError(f"{field} must be an integer between {lo} and {hi}")
        values[field] = value
    native_name = "".join(c for c in name.strip() if c.isascii() and c.isprintable())[:16]
    return native_name.strip() or "Tonecraft", str(character), values


def _scale(value: int) -> int:
    return round(value * 99 / 100)


def _effect(
    parent: Element,
    module: str,
    name: str,
    code: int,
    enabled: bool,
    position: int,
    parameters: Sequence[int | float],
    *,
    start_index: int = 0,
) -> None:
    attrs = {
        "effectModuleName": module,
        "effectName": name,
        "effectCode": str(code),
        "effectState": "1" if enabled else "0",
        "x": str(position),
        "y": "0",
    }
    attrs.update({f"params_{i + start_index}": format(v, "g") for i, v in enumerate(parameters)})
    SubElement(parent, "Effect", attrs)


def build_standalone(intent: Mapping[str, object], output: str) -> tuple[bytes, list[str]]:
    """Compile a validated intent dictionary to an original experimental patch.

    Accept ToneIntent.model_dump(), not a foreign native preset. There is no USB
    access, parser, external IR, model-supplied XML or model-supplied algorithm ID.
    """
    if output not in ("headphones_line", "amp_input", "amp_return"):
        raise PresetValidationError("unsupported output routing")
    name, character, v = _validated(intent)
    warnings = list(WARNINGS)
    if name != str(intent["name"]).strip():
        warnings.append(
            "Имя native-пресета приведено к ASCII до 16 символов; "
            "исходное имя сохранено в JSON-плане."
        )
    root = Element("GP-100")
    SubElement(
        root,
        "preset_info",
        {
            "software": "1.2.0",
            "firmware": "1.8",
            "product": "GP-100",
            "count": "1",
            "platform": "WINDOWS",
            "time": str(int(time.time() * 1000)),
        },
    )
    preset = SubElement(
        root,
        "presets",
        {
            "ppBank": "0",
            "ppName": name,
            "ppVolume": "35",
            "ppID": "0",
            "ppBPM": "120",
            "ppIRNum": "27",
            "ppType": "4",
            "ppTypeName": "Rock",
            "ppAuthor": "Guitar Preset Generator",
            "ppNotes": "Experimental original tone; verify in GP-100 Editor.",
        },
    )
    # XML order is independent of x routing coordinates, as in native exports.
    _effect(
        preset,
        "RVB",
        "Room",
        201326592,
        v["reverb_mix"] > 0,
        8,
        [_scale(v["reverb_mix"]), 20, 35, 0],
    )
    # Actual XML exports store delay time directly in ms (319/500/420 etc.).
    _effect(
        preset,
        "DLY",
        "M-Echo",
        184549378,
        v["delay_mix"] > 0,
        7,
        [_scale(v["delay_mix"]), v["delay_ms"], 30, 0, 0],
    )
    _effect(preset, "MOD", "A-Chorus", 67108864, False, 6, [50, 0.5, 50, 0])
    _effect(preset, "EQ", "EQ 1", 16777269, False, 5, [0, 0, 0, 0, 0, 50])
    # Native CAB Volume is params_1 in real exports, despite catalog idx=0.
    _effect(
        preset,
        "CAB",
        "UK-GN 4x12",
        167772194,
        output == "headphones_line",
        4,
        [50],
        start_index=1,
    )
    _effect(preset, "NR", "Gate 1", 27, v["gate"] > 0, 3, [_scale(v["gate"])])
    amp_enabled = output != "amp_input"
    if character == "clean":
        _effect(
            preset,
            "AMP",
            "Dark Twin",
            117440516,
            amp_enabled,
            2,
            [20, 50, _scale(v["bass"]), _scale(v["mids"]), _scale(v["treble"]), 1],
        )
        warnings.append(
            "Dark Twin: отдельного Gain/PRES нет; VOL=20, Output=50, EQ взят из описания."
        )
    else:
        amp_name, amp_code = (
            ("Mess4 LD", 117440597) if character == "high_gain" else ("UK 800", 117440565)
        )
        _effect(
            preset,
            "AMP",
            amp_name,
            amp_code,
            amp_enabled,
            2,
            [
                _scale(v["gain"]),
                _scale(v["presence"]),
                40,
                _scale(v["bass"]),
                _scale(v["mids"]),
                _scale(v["treble"]),
            ],
        )
    # Independent inactive drive settings; distortion character comes from AMP.
    _effect(preset, "DST", "Green OD", 50331648, False, 1, [5, 50, 60])
    _effect(
        preset,
        "PRE",
        "COMP  ",
        0,
        v["compression"] > 0,
        0,
        [_scale(v["compression"]), 50],
    )
    SubElement(
        preset,
        "ppCtrl",
        dict.fromkeys(("c11", "c12", "c13", "c21", "c22", "c23"), "65535"),
    )
    exp = SubElement(
        preset,
        "ppEXP1",
        {
            "expTarget": "0",
            "expVolume": "0",
            "expVolumeMin": "0",
            "expVolumeMax": "99",
        },
    )
    for i in range(3):
        SubElement(
            exp,
            f"ppEXP1_{i}",
            {
                "expMId": "65535",
                "expCode": "524295",
                "expIndex": "0",
                "expMin": "0",
                "expMax": "99",
            },
        )
    if output == "amp_input":
        warnings.append(
            "Выход в INPUT усилителя: AMP и CAB выключены; "
            "окраску и перегруз задаёт внешний усилитель."
        )
    elif output == "amp_return":
        warnings.append("Выход в RETURN усилителя: CAB выключен, AMP включён.")
    return bytes(tostring(root, encoding="utf-8", xml_declaration=True)), warnings
