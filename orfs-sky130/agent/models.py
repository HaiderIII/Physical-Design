"""What a trial may change, and what it records.

The clock and the design are in Task, not in Parameters: an entrant that could
relax the clock would "fix" the timing without improving the chip.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Frozen(BaseModel):
    """Refuses unknown fields, wrong types, NaN and later changes."""
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)


class Parameters(Frozen):
    """The only settings an entrant controls. None keeps the published setting.

    Bounds: the ranges ORFS publishes for gcd in designs/sky130hd/gcd/autotuner.json.
    """
    CORE_UTILIZATION: int | None = Field(None, ge=20, le=50, description="Share of the core filled by cells after synthesis, in %. Higher gives a smaller core.")
    PLACE_DENSITY_LB_ADDON: float | None = Field(None, ge=0.0, le=0.2, description="Extra placement density above the lowest one the placer accepts. Higher packs the cells more.")
    CTS_CLUSTER_SIZE: int | None = Field(None, ge=10, le=200, description="Largest number of registers driven by one clock buffer.")

    def make_args(self) -> list[str]:
        return [f"{name}={value}" for name, value in self.model_dump(exclude_none=True).items()]


class Task(Frozen):
    """The fixed part of a comparison: every entrant gets the same one."""
    design: str
    platform: str
    clock_ns: float = Field(gt=0)
    # SHA-256 of the files the flow reads. A run with other inputs is not comparable.
    inputs: dict[str, str]


class Metrics(Frozen):
    """Measures of a finished run. None means unknown, never 0."""
    setup_ws_ns: float | None = None
    setup_tns_ns: float | None = None
    hold_ws_ns: float | None = None
    router_drc: int | None = Field(None, ge=0)
    klayout_drc: int | None = Field(None, ge=0)
    core_area_um2: float | None = Field(None, gt=0)
    cell_area_um2: float | None = Field(None, gt=0)
    utilization: float | None = Field(None, gt=0)
    power_w: float | None = Field(None, gt=0)
    fmax_hz: float | None = Field(None, gt=0)
    wirelength_um: float | None = Field(None, ge=0)
    clock_ns: float | None = Field(None, gt=0)


# completed: the flow reached the end. environment: Docker or the disk was not ready,
# so the settings are not to blame and the trial does not count against the entrant.
Outcome = Literal["completed", "crash", "timeout", "environment", "interrupted"]
Verdict = Literal["failed", "infeasible", "valid"]


class Record(Frozen):
    """One line of the log."""
    trial: str
    entrant: str
    started: str
    seconds: float
    task: Task
    parameters: Parameters
    outcome: Outcome
    verdict: Verdict
    reasons: list[str]
    metrics: Metrics
    image: str | None = None
    # Filled by an LLM entrant only.
    model: str | None = None
    prompt_version: str | None = None
    api_cost_usd: float | None = None
