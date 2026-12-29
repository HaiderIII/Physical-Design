"""The fixed tasks. The hashes were computed in the pinned image on 2026-12-29."""
from agent.models import Task

GCD = Task(design="gcd", platform="sky130hd", clock_ns=2.5, inputs={
    "rtl": "d3263310943af87a862e2a02990a763e15266aeabb1fdab6f57b0dab9145f4e5",
    "config": "30144ed21f0b23baafd9019db70dfbcb0a843f92e765192c6ecbe51d2763e29f",
    "pdk": "2e41d55f521abf694fa88913410b8a2e542e894764740f1e1a92af89e78d6b9d",
    "sdc": "b2cf9e5f5df46d7d7b8e599fa9b71e2a50359fcd9ef4906a63136658b3207cad",
})
TASKS = {"gcd": GCD}
