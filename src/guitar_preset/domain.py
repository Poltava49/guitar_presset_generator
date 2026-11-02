from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ToneIntent(StrictModel):
    name: str = Field(min_length=1, max_length=40, description="Short descriptive tone name.")
    gain: int = Field(
        ge=0,
        le=100,
        description="Preamp distortion amount, NOT loudness. Clean usually 0–25; crunch 30–60.",
    )
    bass: int = Field(ge=0, le=100, description="Low-frequency EQ; 50 is neutral.")
    mids: int = Field(ge=0, le=100, description="Mid-frequency EQ; 50 is neutral.")
    treble: int = Field(ge=0, le=100, description="High-frequency EQ; 50 is neutral.")
    presence: int = Field(
        ge=0, le=100, description="Upper-frequency bite; lower for a soft warm tone."
    )
    compression: int = Field(
        ge=0,
        le=100,
        description="Dynamics compression. 0 is off; keep low to preserve picking dynamics.",
    )
    gate: int = Field(
        ge=0,
        le=100,
        description=(
            "Noise-gate intensity, NOT delay. 0 is off; clean usually 0–15. "
            "High values can cut quiet notes and sustain."
        ),
    )
    delay_mix: int = Field(
        ge=0,
        le=50,
        description=(
            "Echo wet level, 0 disables delay. Dry, no delay or almost no delay => 0; "
            "subtle requested audible echo usually 5–12."
        ),
    )
    delay_ms: int = Field(
        ge=20,
        le=1000,
        description="Time between echo repeats in milliseconds; ignored when delay_mix is 0.",
    )
    reverb_mix: int = Field(
        ge=0,
        le=50,
        description="Reverb wet level, 0 is off. Dry => 0; small room usually 5–12.",
    )
    character: Literal["clean", "crunch", "high_gain"] = Field(
        description="Distortion category; clean must remain clean rather than heavily overdriven.",
    )
    explanation: str = Field(
        min_length=1,
        max_length=1200,
        description="Concise Russian explanation consistent with the actual control values.",
    )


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
    native_export_supported: bool = True
    native_format: Literal[".prst"] = ".prst"
    hardware_verified: bool = False
    format: Literal["guitar-tone-plan"] = "guitar-tone-plan"
    extension: Literal[".json"] = ".json"
    message: str = (
        "Доступен экспериментальный GP-100 .prst без шаблона; "
        "импорт Editor и совместимость с устройством ещё не проверены."
    )


class GenerateResponse(StrictModel):
    plan: TonePlan
    format_status: FormatStatus = Field(default_factory=FormatStatus)
