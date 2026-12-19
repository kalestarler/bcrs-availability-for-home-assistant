"""The shared cases in cases.json. Run: python3 -m unittest discover tests"""

import importlib.util
import json
import unittest
from datetime import datetime
from pathlib import Path

_ROOT = Path(__file__).parent.parent / "custom_components" / "bcrs_availability"


def _load(name):
    # Load modules directly: the package __init__ needs Home Assistant.
    spec = importlib.util.spec_from_file_location(f"bcrs_{name}", _ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


status = _load("status")
machines = _load("machines")

CASES = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))
HOURS = CASES["hours"]


def parse(at):
    """An ISO time, with "Z" allowed on Python before 3.11."""
    return datetime.fromisoformat(at[:-1] + "+00:00" if at.endswith("Z") else at)


class SharedStatusCases(unittest.TestCase):
    def test_status(self):
        for case in CASES["status"]:
            point = {"machineStatus": case["machineStatus"], "openingHours": HOURS[case["hours"]]}
            if "updated" in case:
                point["openStatusUpdatedAt"] = case["updated"]
            with self.subTest(**{k: v for k, v in case.items() if k != "expected"}):
                self.assertEqual(status.machine_status(point, parse(case["at"])), case["expected"])

    def test_open(self):
        for case in CASES["open"]:
            with self.subTest(**case):
                self.assertEqual(status.is_open(HOURS[case["hours"]], parse(case["at"])), case["expected"])

    def test_hours_today(self):
        for case in CASES["hoursToday"]:
            with self.subTest(**case):
                point = {"openingHours": HOURS[case["hours"]]}
                self.assertEqual(status.hours_today(point, parse(case["at"])), case["expected"])

    def test_every_expected_status_is_one_the_sensor_offers(self):
        for case in CASES["status"]:
            self.assertIn(case["expected"], status.STATUSES)


class SharedRenameCases(unittest.TestCase):
    def test_renames(self):
        for case in CASES["renames"]:
            saved = case["saved"]
            taken = {machines.normalise(name) for name in case["otherSaved"]}
            with self.subTest(why=case["why"]):
                found = machines.find_successor(
                    machines.tidy_points(case["listed"]), saved["place"], saved["lat"], saved["lng"], taken
                )
                self.assertEqual(found["place"] if found else None, case["expected"])


if __name__ == "__main__":
    unittest.main()
