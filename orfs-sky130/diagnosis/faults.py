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
    drop_sdc: str = ""  # the line of the SDC that starts with this text is removed
    design: str = "gcd"
    also: str = ""  # a second problem, found after the build: the chip is no longer a question with one answer


RISCV32I_FAULTS = [
    ("repair", "repair_off", {"settings": {"SKIP_CTS_REPAIR_TIMING": "1", "SKIP_INCREMENTAL_REPAIR": "1"}}),
    ("tree-a", "bad_clock_tree", {"settings": {"CTS_BUF_LIST": "sky130_fd_sc_hd__clkbuf_1"}}),
    ("tree-b", "bad_clock_tree", {"settings": {"CTS_CLUSTER_SIZE": "200", "CTS_CLUSTER_DIAMETER": "500"}}),
    ("layers", "too_few_layers", {"settings": {"MAX_ROUTING_LAYER": "met4"}}),
    ("shape-a", "core_too_long", {"settings": {"CORE_ASPECT_RATIO": "4"}}),
    ("shape-b", "core_too_long", {"settings": {"CORE_ASPECT_RATIO": "0.15"}}),
    ("antenna", "antenna_repair_off", {"settings": {"SKIP_ANTENNA_REPAIR": "1", "SKIP_ANTENNA_REPAIR_POST_DRT": "1"}}),
    ("inputs", "input_delays_missing", {"drop_sdc": "set_input_delay"}),
    ("latency", "io_latency_missing", {"drop_sdc": "set_clock_latency 0.775 [get_clocks $clk_io_name]"}),
]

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
    # Second round. The first one showed: layers, shape and full stopped with an error that gives the answer;
    # tree-b and antenna-a changed nothing; inputs-a failed by less than what chance alone may do.
    Case("healthy-c", "none", settings={"CORE_UTILIZATION": "36"}),  # how much does a harmless change move the slack?
    Case("healthy-d", "none", settings={"CORE_UTILIZATION": "40"}),
    Case("healthy-e", "none", clock_ns=3.0, settings={"CORE_UTILIZATION": "36"}),
    Case("healthy-f", "none", clock_ns=3.0, settings={"CORE_UTILIZATION": "40"}),
    Case("inputs-b", "input_delays_missing", clock_ns=3.0, drop_sdc="set_input_delay"),
    Case("latency-b", "io_latency_missing", clock_ns=3.0, drop_sdc="set_clock_latency 0.290 [get_clocks $clk_io_name]"),
    Case("repair-c", "repair_off", clock_ns=3.0, settings={"SKIP_CTS_REPAIR_TIMING": "1", "SKIP_INCREMENTAL_REPAIR": "1"}),
    Case("tree-c", "bad_clock_tree", clock_ns=3.0, settings={"CTS_BUF_LIST": "sky130_fd_sc_hd__clkbuf_1"}),
    Case("layers-c", "too_few_layers", settings={"MAX_ROUTING_LAYER": "met4"}),
    Case("layers-d", "too_few_layers", settings={"MAX_ROUTING_LAYER": "met3", "MIN_CLK_ROUTING_LAYER": "met2"}),
    Case("shape-c", "core_too_long", settings={"CORE_ASPECT_RATIO": "3"}),
    Case("shape-d", "core_too_long", settings={"CORE_ASPECT_RATIO": "0.33"}),
    Case("full-c", "core_too_full", settings={"CORE_UTILIZATION": "55"}),
    Case("full-d", "core_too_full", settings={"CORE_UTILIZATION": "65"}),
    # riscv32i, larger: wires long enough for antennas, more than 1000 registers. Its published SDC has a real fault
    # (input delays never applied): build.py repairs it for every chip, and "inputs" removes the delays again.
    # First exam, wrong: at 8 ns the two chips meant to be sound fail by 0.25 and 0.44 ns. A path from an input to an output has
    # 60 % of the period, 4.8 ns, and needs about 5.05. So their real problem is the clock, and the others have two problems.
    *(Case(f"rv-{name}", fault, clock_ns=clock, design="riscv32i", also=also, **changes) for name, fault, clock, also, changes in [
        ("healthy-a", "clock_too_fast", 8.0, "", {}),
        ("healthy-b", "clock_too_fast", 8.0, "", {"settings": {"CORE_UTILIZATION": "42"}}),
        ("clock", "clock_too_fast", 5.0, "", {}),
        *((name, fault, 8.0, "clock_too_fast", changes) for name, fault, changes in RISCV32I_FAULTS),
        ("full", "core_too_full", 8.0, "clock_too_fast", {"settings": {"CORE_UTILIZATION": "70"}}),
    ]),
    # Second exam, at 9 ns: only the three sound chips were built, and they fail by 0.02 to 0.09 ns. The tool repairs until the
    # estimated slack is just above zero, then the real wires cost a little more. Neither sound nor clearly a clock problem.
    *(Case(f"rv9-healthy-{name}", "none", clock_ns=9.0, settings=settings, design="riscv32i", also="no_reserve") for name, settings in [
        ("a", {}), ("b", {"CORE_UTILIZATION": "42"}), ("c", {"CORE_UTILIZATION": "40"})]),
    # Third exam, 9 ns and a reserve of 0.2 ns: again only the sound chips. a and b are valid, c fails by 0.04 ns. The tool could not
    # reach the reserve (0.12 to 0.16 ns), and the real wires cost up to 0.16 ns.
    *(Case(f"rvm-healthy-{name}", "none", clock_ns=9.0, design="riscv32i", also=also, settings={"SETUP_SLACK_MARGIN": "0.2", **settings})
      for name, also, settings in [("a", "", {}), ("b", "", {"CORE_UTILIZATION": "42"}), ("c", "no_reserve", {"CORE_UTILIZATION": "40"})]),
    # Fourth exam: 10 ns and a reserve of 0.3 ns, for every chip. The three sound chips are built and checked first.
    *(Case(f"rvx-{name}", fault, clock_ns=10.0, design="riscv32i", drop_sdc=changes.get("drop_sdc", ""),
           settings={"SETUP_SLACK_MARGIN": "0.3", **changes.get("settings", {})}) for name, fault, changes in [
        ("healthy-a", "none", {}),
        ("healthy-b", "none", {"settings": {"CORE_UTILIZATION": "42"}}),
        ("healthy-c", "none", {"settings": {"CORE_UTILIZATION": "40"}}),
        *RISCV32I_FAULTS,
        ("full", "core_too_full", {"settings": {"CORE_UTILIZATION": "60"}}),
    ]),
]
