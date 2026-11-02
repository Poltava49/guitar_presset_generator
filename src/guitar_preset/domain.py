from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ToneIntent(StrictModel):
    name: str = Field(min_length=1, max_length=40)
    gain: int = Field(ge=0, le=100)
    bass: int = Field(ge=0, le=100)
    mids: int = Field(ge=0, le=100)
    treble: int = Field(ge=0, le=100)
    presence: int = Field(ge=0, le=100)
    compression: int = Field(ge=0, le=100)
    gate: int = Field(ge=0, le=100)
    delay_mix: int = Field(ge=0, le=50)
    delay_ms: int = Field(ge=20, le=1000)
    reverb_mix: int = Field(ge=0, le=50)
    character: Literal["clean", "crunch", "high_gain"]
    explanation: str = Field(min_length=1, max_length=1200)


class GenerateRequest(StrictModel):
    prompt: str = Field(min_length=3, max_length=2000)
    processor: Literal["valeton_gp100"] = "valeton_gp100"
    guitar: Literal["ibanez_grg170dx"] = "ibanez_grg170dx"
    pickup: Literal["bridge", "neck", "middle", "position_2", "position_4"] = "bridge"
    output: Literal["headphones_line", "amp_input", "amp_return"] = "headphones_line"
    mode: Literal["ai", "demo"] = "ai"


class EffectBlock(StrictModel):
    kind: Literal["gate", "compressor", "drive", "amp", "cabinet", "delay", "reverb"]
    enabled: bool
    recommendation: str
    controls: dict[str, int]


class TonePlan(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    format: Literal["guitar-tone-plan"] = "guitar-tone-plan"
    processor: Literal["valeton_gp100"] = "valeton_gp100"
    guitar: Literal["ibanez_grg170dx"] = "ibanez_grg170dx"
    pickup: str
    output: str
    source: Literal["ai", "demo"]
    intent: ToneIntent
    chain: list[EffectBlock]
    warnings: list[str]


class FormatStatus(StrictModel):
    native_export_supported: bool = False
    format: Literal["guitar-tone-plan"] = "guitar-tone-plan"
    extension: Literal[".json"] = ".json"
    message: str = "JSON-план для ручной настройки; не импортируется в GP-100."


class GenerateResponse(StrictModel):
    plan: TonePlan
    format_status: FormatStatus = Field(default_factory=FormatStatus)
