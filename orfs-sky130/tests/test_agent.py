"""Run: .venv/bin/python -m unittest tests.test_agent (no Docker, no network)"""
import json
import unittest
from pathlib import Path

from pydantic import ValidationError

from agent.models import Parameters

FIXTURES = Path(__file__).parent / "fixtures"


class ParametersTest(unittest.TestCase):
    def test_bounds_are_the_published_ones(self):
        published = json.loads((FIXTURES / "gcd_autotuner.json").read_text())
        for name in Parameters.model_fields:
            low, high = published[name]["minmax"]
            kind = {"int": int, "float": float}[published[name]["type"]]
            step = 1 if kind is int else 0.001
            for good in (low, high):
                self.assertEqual(getattr(Parameters(**{name: kind(good)}), name), good)
            for bad in (kind(low - step), kind(high + step)):
                with self.assertRaises(ValidationError, msg=f"{name}={bad}"):
                    Parameters(**{name: bad})

    def test_refuses_anything_else(self):
        for bad in ({"SDC_FILE": "/tmp/easy.sdc"}, {"clock_ns": 10.0}, {"CORE_UTILIZATION": "40"}, {"CORE_UTILIZATION": True},
                    {"CORE_UTILIZATION": 40.5}, {"PLACE_DENSITY_LB_ADDON": float("nan")}, {"PLACE_DENSITY_LB_ADDON": "0.1; rm -rf /"}):
            with self.assertRaises(ValidationError, msg=str(bad)):
                Parameters(**bad)

    def test_cannot_change_after_validation(self):
        with self.assertRaises(ValidationError):
            Parameters(CORE_UTILIZATION=40).CORE_UTILIZATION = 99

    def test_only_chosen_settings_reach_make(self):
        self.assertEqual(Parameters().make_args(), [])
        self.assertEqual(Parameters(CORE_UTILIZATION=40, PLACE_DENSITY_LB_ADDON=0.0).make_args(), ["CORE_UTILIZATION=40", "PLACE_DENSITY_LB_ADDON=0.0"])


if __name__ == "__main__":
    unittest.main()
