"""python3 -m unittest tests.test_diagnosis      no run and no Docker needed"""
import unittest

from diagnosis.evidence import check, last_block, sections
from diagnosis.faults import CASES
from diagnosis.quiz import CAUSES, SYSTEM, grade

CLOCK = next(c for c in CASES if c.id == "clock-a")
SHAPE = next(c for c in CASES if c.id == "shape-c")


class Diagnosis(unittest.TestCase):
    def test_every_fault_can_be_answered(self):
        self.assertEqual({c.fault for c in CASES}, set(CAUSES))

    def test_case_names_are_unique(self):
        self.assertEqual(len({c.id for c in CASES}), len(CASES))

    def test_text_with_a_setting_is_refused(self):
        for leak in ("initialize_floorplan -aspect_ratio 3", "read_db /work/results", "CORE_ASPECT_RATIO=3", "Max routing layer: met4"):
            with self.assertRaises(ValueError, msg=leak):
                check(leak, SHAPE)
        check("Core BBox: ( 1.380 2.720 )", SHAPE)

    def test_invented_quote_does_not_count(self):
        shown = "worst slack max  -1.24\ntns max -40"
        self.assertEqual(grade(CLOCK, shown, "clock_too_fast", ["worst slack max -1.24", "worst slack max -9.99", " "]),
                         {"right": True, "quotes_real": 1, "quotes_given": 3})
        self.assertFalse(grade(CLOCK, shown, "none", [])["right"])

    def test_sections_and_last_block(self):
        report = "\n=====\nfinish report_tns\n-----\ntns max -1\n\n=====\nfinish report_wns\n-----\nwns max -2\n"
        self.assertEqual(sections(report), {"report_tns": "tns max -1", "report_wns": "wns max -2"})
        self.assertEqual(last_block("a 1\nz\na 2\nb\nz\nc", "^a", "^z"), ["a 2", "b", "z"])

    def test_prompt_does_not_say_that_faults_were_added(self):
        self.assertNotRegex(SYSTEM.lower(), r"inject|added on purpose|benchmark|test case")


if __name__ == "__main__":
    unittest.main()
