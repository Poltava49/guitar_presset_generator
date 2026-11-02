from typing import Protocol

from .domain import TonePlan
from .standalone import build_standalone


class ExportAdapter(Protocol):
    extension: str

    def export(self, plan: TonePlan) -> bytes: ...


class TonePlanJSONAdapter:
    extension = ".json"

    def export(self, plan: TonePlan) -> bytes:
        return plan.model_dump_json(indent=2).encode("utf-8")


class NativeGP100Adapter:
    """Original native XML export; editor/hardware acceptance remains unverified."""

    extension = ".prst"

    def export(self, plan: TonePlan) -> bytes:
        return build_standalone(plan.intent.model_dump(), plan.output)[0]
