"""The faulty chips of the diagnosis benchmark: one known fault each, everything else equal.

The name of a fault is the answer to find. The entrant never sees this file, the settings or the
name of the folder: see docs/diagnosis-draft.md.
"""
from dataclasses import dataclass, field

CLOCK_NS = 2.5  # gcd is valid at this clock with the published settings


@dataclass(frozen=True)
class Case:
    id: str
    fault: str
    clock_ns: float = CLOCK_NS
    settings: dict = field(default_factory=dict)  # ORFS settings changed for this chip
    drop_sdc: str = ""  # lines of the SDC that start with this text are removed


CASES = [
    Case("healthy-a", "none"),
    Case("healthy-b", "none", clock_ns=3.0),
    Case("clock-a", "clock_too_fast", clock_ns=1.1),
    Case("clock-b", "clock_too_fast", clock_ns=1.8),
    Case("repair-a", "repair_off", settings={"SKIP_CTS_REPAIR_TIMING": "1"}),
    Case("repair-b", "repair_off", settings={"SKIP_CTS_REPAIR_TIMING": "1", "SKIP_INCREMENTAL_REPAIR": "1"}),
    Case("layers-a", "too_few_layers", settings={"MAX_ROUTING_LAYER": "met3"}),
    Case("layers-b", "too_few_layers", settings={"MAX_ROUTING_LAYER": "met2", "MIN_CLK_ROUTING_LAYER": "met1"}),
    Case("tree-a", "bad_clock_tree", settings={"CTS_BUF_LIST": "sky130_fd_sc_hd__clkbuf_1"}),
    Case("tree-b", "bad_clock_tree", settings={"CTS_CLUSTER_SIZE": "200", "CTS_CLUSTER_DIAMETER": "500"}),
    Case("shape-a", "core_too_long", settings={"CORE_ASPECT_RATIO": "10"}),
    Case("shape-b", "core_too_long", settings={"CORE_ASPECT_RATIO": "0.05"}),
    Case("full-a", "core_too_full", settings={"CORE_UTILIZATION": "80"}),
    Case("full-b", "core_too_full", settings={"CORE_UTILIZATION": "92"}),
    Case("antenna-a", "antenna_repair_off", settings={"SKIP_ANTENNA_REPAIR": "1", "SKIP_ANTENNA_REPAIR_POST_DRT": "1"}),
    Case("inputs-a", "input_delays_missing", drop_sdc="set_input_delay"),
    Case("latency-a", "io_latency_missing", drop_sdc="set_clock_latency 0.290 [get_clocks $clk_io_name]"),
]
