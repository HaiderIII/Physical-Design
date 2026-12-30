"""What a trial may change, and what it records.

There are two goals. "area": the clock is fixed by the Task, because an entrant that could
relax it would "fix" the timing without improving the chip. "speed": the entrant picks the
clock and the fastest valid chip wins, so a relaxed clock only gives a worse score.
"""
import hashlib
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SerializeAsAny, model_validator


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
        return [f"{name}={value}" for name, value in self.model_dump(exclude_none=True, exclude={"clock_ns"}).items()]


class SpeedParameters(Parameters):
    """The same settings and the clock. Its range is _SDC_CLK_PERIOD in the same ORFS file."""
    clock_ns: float = Field(ge=0.8, le=5.0, description="Clock period in ns. Shorter is faster, and harder to meet.")


class Riscv32iParameters(SpeedParameters):
    """ORFS publishes no range for riscv32i. The clock goes from half to twice the published
    6 ns. The three other ranges are the ones published for both gcd and ibex."""
    clock_ns: float = Field(ge=3.0, le=12.0, description=SpeedParameters.model_fields["clock_ns"].description)


class IbexParameters(SpeedParameters):
    """The published design (8 ns, density add-on 0.25) is outside the ranges ORFS publishes for it (9 to 16 ns,
    0 to 0.2). These ranges hold both: from half the published clock to the end of the ORFS range."""
    clock_ns: float = Field(ge=4.0, le=16.0, description=SpeedParameters.model_fields["clock_ns"].description)
    PLACE_DENSITY_LB_ADDON: float | None = Field(None, ge=0.0, le=0.25, description=Parameters.model_fields["PLACE_DENSITY_LB_ADDON"].description)


class Task(Frozen):
    """The fixed part of a comparison: every entrant gets the same one."""
    design: str
    platform: str
    goal: Literal["area", "speed"] = "area"
    clock_ns: float | None = Field(None, gt=0)
    # SHA-256 of the files the flow reads. A run with other inputs is not comparable.
    inputs: dict[str, str]
    # "speed" only: the published SDC, with {clock} in place of the period.
    sdc_template: str | None = None
    timeout_s: float = Field(600.0, gt=0)  # gcd takes about 60 s on the reference laptop

    @model_validator(mode="after")
    def _complete(self):
        if (self.goal == "area") != (self.clock_ns is not None) or (self.goal == "speed") != (self.sdc_template is not None):
            raise ValueError("an area task fixes the clock, a speed task gives the SDC template")
        return self

    @property
    def space(self) -> type[Parameters]:
        if self.goal == "area":
            return Parameters
        return {"riscv32i": Riscv32iParameters, "ibex": IbexParameters}.get(self.design, SpeedParameters)

    def clock_for(self, parameters: Parameters) -> float:
        return parameters.clock_ns if self.goal == "speed" else self.clock_ns

    def inputs_for(self, parameters: Parameters) -> dict[str, str]:
        """What the run must have read. The SDC may differ from the published one by its period only."""
        if self.goal == "area":
            return self.inputs
        sdc = self.sdc_template.replace("{clock}", f"{parameters.clock_ns:g}")
        return {**self.inputs, "sdc": hashlib.sha256(sdc.encode()).hexdigest()}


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


class Prediction(Frozen):
    """What an LLM entrant said before the trial, to compare with the result."""
    cause: str = Field(min_length=1, max_length=2000)
    change: str = Field(min_length=1, max_length=2000)
    verdict: Literal["valid", "infeasible"]
    setup_ws_ns: float = Field(ge=-100, le=100)
    evidence: list[str] = Field(max_length=5)
    evidence_found: int = Field(ge=0)  # how many of them are really in the reports it was shown


class Record(Frozen):
    """One line of the log."""
    trial: str
    entrant: str
    started: str
    seconds: float
    task: Task
    parameters: SerializeAsAny[Parameters]
    outcome: Outcome
    verdict: Verdict
    reasons: list[str]
    metrics: Metrics
    image: str | None = None
    # Filled by an LLM entrant only.
    model: str | None = None
    prompt_version: str | None = None
    api_cost_usd: float | None = None  # list price of the calls; a subscription is not billed for them
    prediction: Prediction | None = None

    @model_validator(mode="wrap")
    @classmethod
    def _settings_of_the_task(cls, data, handler):
        """Reads the settings with the ranges of the task, when they come from the log."""
        if isinstance(data, dict) and isinstance(data.get("parameters"), dict):
            task = Task.model_validate(data["task"])
            data = {**data, "task": task, "parameters": task.space.model_validate(data["parameters"])}
        return handler(data)
