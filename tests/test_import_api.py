"""Exercise the offline planner's public command interface using real SQLite files."""

from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from fixture import make_forecast_save
from planner_api import dispatch
from source import ArchiveError


class PlannerImportTest(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.save = Path(self.directory.name) / "Aurora database with spaces.db"
        make_forecast_save(self.save)
        self.connection = {"path": str(self.save), "gameId": 8, "raceId": 123}

    def test_select_sync_calculate_without_changing_aurora(self):
        before = sha256(self.save.read_bytes()).digest()
        campaigns = dispatch("campaigns", {"path": str(self.save)})["campaigns"]
        self.assertEqual([(x["gameId"], x["name"]) for x in campaigns], [(8, "Survey expedition")])
        self.assertEqual(campaigns[0]["civilisations"], [{"raceId": 123, "name": "Meridian Directorate"}])

        self.assertEqual(dispatch("sync", self.connection)["gameDate"], "2050-01-04")
        view = dispatch("terraforming", {})
        self.assertEqual(view["systems"], [{"systemId": 1, "name": "Lumen"}])
        planet = dispatch("terraforming", {"bodyId": 100})
        self.assertEqual((planet["body"]["name"], planet["body"]["installations"], planet["body"]["orbitalModules"]),
                         ("Aster", 16, 4))
        expected = [(32, "Grassland"), (33, "Temperate Forest")]
        plan = dispatch("calculateTerraforming", {"bodyId": 100, "targetCost": 0})["plan"]
        self.assertTrue(plan["reached"])
        self.assertEqual(expected, [(t["id"], t["label"]) for t in plan["terrain"]["options"]])
        self.assertTrue(all(t["description"] for t in plan["terrain"]["options"]))
        cold = dispatch("calculateTerraforming", {"bodyId": 101, "targetCost": 0, "fleetAlarms": False})["plan"]
        self.assertEqual(cold["status"], "ready")
        self.assertTrue(cold["steps"])
        self.assertEqual(cold["terrain"]["options"][0]["label"], "Grassland")
        self.assertEqual(before, sha256(self.save.read_bytes()).digest())
        self.assertEqual(list(self.save.parent.iterdir()), [self.save])

    def test_refresh_replaces_prior_snapshot_only_after_success(self):
        dispatch("sync", self.connection)
        with closing(sqlite3.connect(self.save)) as db, db:
            db.execute("UPDATE FCT_Game SET GameTime = GameTime + 86400 WHERE GameID = 8")
        self.assertEqual(dispatch("terraforming", {})["gameDate"], "2050-01-04")
        self.assertEqual(dispatch("sync", self.connection)["gameDate"], "2050-01-05")
        invalid = dict(self.connection, path=str(self.save.with_name("missing.db")))
        with self.assertRaises(ArchiveError):
            dispatch("sync", invalid)
        self.assertFalse(Path(invalid["path"]).exists())
        self.assertEqual(dispatch("terraforming", {})["gameDate"], "2050-01-05")

    def test_unavailable_source_and_wrong_civilisation(self):
        wrong = self.save.with_name("unrelated.db")
        with closing(sqlite3.connect(wrong)) as db, db:
            db.execute("CREATE TABLE unrelated (value INTEGER)")
        with self.assertRaises(ArchiveError):
            dispatch("campaigns", {"path": str(wrong)})
        with self.assertRaises(ArchiveError):
            dispatch("sync", dict(self.connection, raceId=456))
        dispatch("sync", self.connection)
        with self.assertRaises(ArchiveError):
            dispatch("terraforming", {"bodyId": 102})


if __name__ == "__main__":
    unittest.main()
