"""Tests for finding machines. Run: python3 -m unittest discover tests"""

import importlib.util
import unittest
from pathlib import Path

# Load machines.py directly: the package __init__ needs Home Assistant.
_path = Path(__file__).parent.parent / "custom_components" / "bcrs_availability" / "machines.py"
_spec = importlib.util.spec_from_file_location("bcrs_machines", _path)
machines = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(machines)

SUN_PLAZA = {"place": "FairPrice Sun Plaza", "lat": 1.44826, "long": 103.8197}


class TidyPointsTest(unittest.TestCase):
    def test_drops_a_machine_listed_twice(self):
        twice = dict(SUN_PLAZA, place="FAIRPRICE  Sun Plaza")
        self.assertEqual(machines.tidy_points([SUN_PLAZA, twice]), [SUN_PLAZA])

    def test_drops_points_without_a_name_or_position(self):
        broken = [
            "not a point",
            {"place": "", "lat": 1.3, "long": 103.8},
            {"place": "No position", "lat": None, "long": 103.8},
            {"place": "Text position", "lat": "1.3", "long": "103.8"},
            {"lat": 1.3, "long": 103.8},
        ]
        self.assertEqual(machines.tidy_points(broken + [SUN_PLAZA]), [SUN_PLAZA])


class FindMachineTest(unittest.TestCase):
    def test_ignores_case_and_spacing(self):
        self.assertIs(machines.find_machine([SUN_PLAZA], "  fairprice   SUN plaza "), SUN_PLAZA)

    def test_not_listed(self):
        self.assertIsNone(machines.find_machine([SUN_PLAZA], "FairPrice Sun Plaza Lobby"))


class FindSuccessorTest(unittest.TestCase):
    def test_words_are_runs_of_letters_and_digits(self):
        renamed = {"place": "SCARLETT@SUN PLAZA", "lat": 1.44827, "long": 103.8197}
        other = {"place": "Kiosk B1", "lat": 1.44826, "long": 103.8197}
        found = machines.find_successor([other, renamed], "Scarlett @ Sun Plaza (old)", 1.44826, 103.8197, set())
        self.assertIs(found, renamed)


if __name__ == "__main__":
    unittest.main()
