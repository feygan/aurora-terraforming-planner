"""Future ground capacity uses full staffing and the ordinary forecast engine."""

from contextlib import closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from fixture import make_forecast_save
from planner_api import dispatch
from source import ArchiveError
from terraforming_plan import capacity, plan
from test_terraforming_plan import SECONDS_PER_YEAR, snapshot, world


class PlannedGroundFacilitiesTest(unittest.TestCase):
    def test_imported_facility_weight_and_nonworkforce_modifiers(self):
        with TemporaryDirectory() as temp:
            database = Path(temp) / "future.db"
            make_forecast_save(database)
            with closing(sqlite3.connect(database)) as db, db:
                db.execute("UPDATE FCT_Population SET Efficiency = 0")
                db.execute("UPDATE FCT_SystemBody SET RadiationLevel = 5000 WHERE SystemBodyID = 100")
            before = sha256(database.read_bytes()).hexdigest()
            dispatch("sync", {"path": str(database), "gameId": 8, "raceId": 123})
            default = dispatch("calculateTerraforming", {"bodyId": 100})["plan"]["capacity"]
            self.assertEqual(default["groundEffectiveUnits"], 0)
            result = dispatch("calculateTerraforming", {"bodyId": 100, "plannedGroundFacilities": 20})
            self.assertEqual(result["scenario"]["plannedGroundFacilities"], 20)
            planned = result["plan"]["capacity"]
            self.assertAlmostEqual(planned["groundEffectiveUnits"], 20 * 1.5 * 1.25 * 1.05 * 0.5 * 0.8 * 0.75)
            self.assertFalse(planned["groundEstimate"])
            self.assertEqual(planned["orbitalRateAtmPerYear"], default["orbitalRateAtmPerYear"])
            self.assertEqual(planned["syncedRateAtmPerYear"], default["rate"])
            self.assertAlmostEqual(planned["rate"], planned["groundRateAtmPerYear"] + planned["orbitalRateAtmPerYear"])
            self.assertEqual(planned["colonies"], default["colonies"])
            self.assertEqual(dispatch("terraforming", {"bodyId": 100})["capacity"], default)
            self.assertEqual(sha256(database.read_bytes()).hexdigest(), before)

    def test_zero_replaces_only_selected_colony_ground_output(self):
        data = snapshot()
        data["colonies"]["32"] = dict(data["colonies"]["31"], colonyId=32, groundEffectiveUnits=50,
                                      orbitalEffectiveUnits=9, orbitalUnits=9)
        original = deepcopy(data)
        request = {"operatingColonyId": 32, "plannedGroundFacilities": 0}
        proposed = capacity(world(), data, request)
        self.assertEqual(proposed["groundEffectiveUnits"], 0)
        self.assertEqual(proposed["orbitalEffectiveUnits"], 9)
        self.assertEqual(proposed["rate"], proposed["orbitalRateAtmPerYear"])
        self.assertEqual(proposed["colonies"], capacity(world(), data, {"operatingColonyId": 32})["colonies"])
        self.assertEqual(original, data)

    def test_uncolonised_world_and_missing_modifiers(self):
        data = snapshot() | {"colonies": {}, "standardGroundFacilityWeight": 1, "sectorGovernorModifiers": {"7": 1.1}}
        body = world() | {"systemId": 7, "radiationLevel": 5000}
        self.assertEqual(plan(body, data, {})["capacity"]["rate"], 0)
        future = plan(body, data, {"plannedGroundFacilities": 100, "fleetAlarms": True})
        self.assertTrue(future["reached"])
        self.assertAlmostEqual(future["capacity"]["groundEffectiveUnits"], 55)
        self.assertEqual(future["capacity"]["syncedRateAtmPerYear"], 0)
        self.assertTrue(future["capacity"]["groundEstimate"])
        self.assertTrue(any("future colony" in note for note in future["assumptions"]))
        future = plan(world(), snapshot(), {"plannedGroundFacilities": 20})
        self.assertTrue(future["capacity"]["groundEstimate"])
        self.assertTrue(any("one terraforming unit" in note for note in future["assumptions"]))
        self.assertTrue(any("radiation" in note for note in future["capacity"]["planningAssumptions"]))

    def test_full_staffing_applies_to_order_times_and_fleet_alarm(self):
        data = snapshot()
        data["colonies"]["31"].update(efficiency=0, groundEffectiveUnits=0, orbitalEffectiveUnits=0, orbitalUnits=0)
        data["standardGroundFacilityWeight"] = 1
        def forecast(count):
            return plan(world(), data, {"plannedGroundFacilities": count, "fleetAlarms": True})
        slow, fast = forecast(80), forecast(200)
        for planned in (slow, fast):
            self.assertTrue(planned["reached"])
            self.assertAlmostEqual(planned["effectiveRateAtmPerYear"], planned["capacity"]["rate"], places=9)
            stage = next(step for step in planned["steps"] if step.get("fleetMessage"))
            self.assertAlmostEqual(stage["fleetMessage"]["delaySeconds"],
                                   stage["waterTransferAtm"] * SECONDS_PER_YEAR / planned["capacity"]["rate"], delta=8)
        self.assertLess(fast["years"], slow["years"])
        self.assertEqual(forecast(0)["status"], "unavailable")

    def test_blank_and_invalid_entries(self):
        default = plan(world(), snapshot(), {})
        for empty in ("", None):
            self.assertEqual(plan(world(), snapshot(), {"plannedGroundFacilities": empty}), default)
        for invalid in (-1, 0.5, True, "4", 2**53, float("nan")):
            with self.subTest(value=invalid), self.assertRaises(ArchiveError):
                plan(world(), snapshot(), {"plannedGroundFacilities": invalid})

    def test_zero_output_explains_whether_the_facility_override_can_help(self):
        data = snapshot() | {"colonies": {}}
        body = world()
        for request in ({}, {"plannedGroundFacilities": 0}):
            terrain = plan(body, data, request)["terrain"]
            self.assertFalse(terrain["options"])
            self.assertIn("output is zero", terrain["reason"])
            self.assertIn("Planned ground facilities", terrain["action"])
        for request in ({}, {"plannedGroundFacilities": 100}):
            terrain = plan(body | {"radiationLevel": 10000}, data, request)["terrain"]
            self.assertIn("site's modifiers", terrain["action"])
            self.assertNotIn("Enter a positive count", terrain["action"])
        self.assertIn("technology", plan(body, data | {"rateAtmPerUnitYear": 0}, {})["terrain"]["action"])
