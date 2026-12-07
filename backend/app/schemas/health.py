"""Health-check responses."""

from typing import Literal

from app.schemas.base import ContractModel


class LivenessStatus(ContractModel):
    status: Literal["ok"] = "ok"


class ReadinessStatus(ContractModel):
    status: Literal["ok", "degraded"]
    checks: dict[str, bool]
