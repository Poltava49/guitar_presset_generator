"""HTTP boundary and explicit tone-to-template compilation."""

from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import Field

from .domain import StrictModel, ToneIntent
from .gp100 import PresetValidationError, export_prst, inspect_template

router = APIRouter(prefix="/api/template")


class TemplateRequest(StrictModel):
    template_xml: str = Field(min_length=1, max_length=262144)


class TemplateToneRequest(TemplateRequest):
    intent: ToneIntent
    output: Literal["headphones_line", "amp_input", "amp_return"]


def compile_edits(request: TemplateToneRequest) -> tuple[dict[str, Any], list[str], list[str]]:
    """Scale semantic controls to known fields; never select a new algorithm."""
    template = request.template_xml.encode("utf-8")
    info = inspect_template(template)
    effects = {effect["module"]: effect for effect in info["effects"]}
    intent = request.intent
    amp = effects["AMP"]
    if request.output == "amp_input":
        raise PresetValidationError(
            "Экспорт во вход комбо пока не поддерживается: нет подтверждённой карты "
            "всех drive-параметров. Используйте JSON-план для ручной настройки."
        )
    if amp["code"] not in (117440565, 117440597):
        raise PresetValidationError(
            "Для экспорта нужен шаблон с AMP UK 800 или Mess4 LD. "
            "Замена модели усилителя пока не поддерживается."
        )
    if intent.character == "clean":
        raise PresetValidationError(
            "Чистый звук требует другого шаблона усилителя. "
            "В этой версии native export поддерживает crunch и high_gain."
        )
    controls = {
        "Gain": round(intent.gain * 99 / 100),
        "PRES": round(intent.presence * 99 / 100),
        "Bass": round(intent.bass * 99 / 100),
        "Middle": round(intent.mids * 99 / 100),
        "Treble": round(intent.treble * 99 / 100),
    }
    edits: list[dict[str, Any]] = [{"module": "AMP", "enabled": True, "parameters": controls}]
    applied = [f"AMP {amp['name']}: {key}={value}" for key, value in controls.items()]
    if request.output == "amp_return":
        edits.append({"module": "CAB", "enabled": False})
        applied.append("CAB: bypass для return")
    warnings = [
        "Это частичное применение плана к исходному пресету. Типы эффектов не заменяются.",
        "Gate, compression, drive, EQ, modulation, Master и громкость сохранены из шаблона.",
        "Время delay, cabinet/IR и pedal routing сохранены; проверьте их в редакторе.",
        "Значения пересчитаны линейно из относительной шкалы: звучание требует настройки на слух.",
        "Совместимость не проверена на устройстве. Сначала импортируйте копию в GP-100 Editor.",
    ]
    for module, code, value in (
        ("DLY", 184549378, intent.delay_mix),
        ("RVB", 201326592, intent.reverb_mix),
    ):
        effect = effects[module]
        if effect["code"] == code:
            mix = round(value * 99 / 100)
            edits.append({"module": module, "enabled": value > 0, "parameters": {"Mix": mix}})
            applied.append(f"{module} {effect['name']}: Mix={mix}, {'on' if value else 'off'}")
        else:
            warnings.append(
                f"{module}: неподдерживаемый алгоритм, блок целиком сохранён из шаблона."
            )
    name = "".join(c for c in intent.name if 32 <= ord(c) < 127).strip()[:16] or "Tonecraft"
    tone = {"name": name, "effects": edits}
    # Validate all parameters before exposing a successful preview.
    export_prst(template, tone)
    return tone, applied, warnings


@router.post("/inspect")
def inspect(request: TemplateRequest) -> dict[str, Any]:
    try:
        return dict(inspect_template(request.template_xml.encode("utf-8")))
    except PresetValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/preview")
def preview(request: TemplateToneRequest) -> dict[str, Any]:
    try:
        _, applied, warnings = compile_edits(request)
        return {"applied": applied, "warnings": warnings, "hardware_verified": False}
    except PresetValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/export")
def export(request: TemplateToneRequest) -> Response:
    try:
        tone, _, _ = compile_edits(request)
        content = export_prst(request.template_xml.encode("utf-8"), tone)
    except PresetValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return Response(
        content,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": 'attachment; filename="tonecraft.prst"',
            "X-Native-Export": "partial-template-edit-unverified",
        },
    )
