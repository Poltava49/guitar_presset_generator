"""Standalone GP-100 preset download, with explicit compatibility status."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from .domain import StrictModel, ToneIntent
from .gp100 import PresetValidationError, inspect_template
from .standalone import build_standalone

router = APIRouter(prefix="/api/preset")


class PresetRequest(StrictModel):
    intent: ToneIntent
    output: Literal["headphones_line", "amp_input", "amp_return"] = "headphones_line"


@router.post("/preview")
def preview(request: PresetRequest) -> dict[str, object]:
    try:
        content, warnings = build_standalone(request.intent.model_dump(), request.output)
        info = inspect_template(content)
    except PresetValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "preset": dict(info),
        "warnings": warnings,
        "hardware_verified": False,
        "format": ".prst",
        "template_required": False,
    }


@router.post("/export")
def export(request: PresetRequest) -> Response:
    try:
        content, _ = build_standalone(request.intent.model_dump(), request.output)
    except PresetValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return Response(
        content,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": 'attachment; filename="tonecraft.prst"',
            "X-Hardware-Verified": "false",
            "X-Preset-Source": "original-catalogue-based-preset",
        },
    )
