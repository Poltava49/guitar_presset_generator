from typing import Protocol

from .domain import TonePlan


class ExportAdapter(Protocol):
    extension: str

    def export(self, plan: TonePlan) -> bytes: ...


class TonePlanJSONAdapter:
    extension = ".json"

    def export(self, plan: TonePlan) -> bytes:
        return plan.model_dump_json(indent=2).encode("utf-8")


class NativeGP100Adapter:
    """Unavailable until a verified native format and import fixture exist."""

    def export(self, plan: TonePlan) -> bytes:
        raise NotImplementedError("GP-100 native export has not been verified")
