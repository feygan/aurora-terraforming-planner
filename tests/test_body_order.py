"""Body choices follow the saved planetary hierarchy independently of labels and colony cost."""

from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from fixture import make_forecast_save
from planner_api import dispatch
from terraforming import system_layout


class BodyOrderTest(unittest.TestCase):
    def test_chooser_follows_numbered_planets_moons_and_minor_bodies_across_stars(self):
        with TemporaryDirectory() as directory:
            save = Path(directory) / "AuroraDB.db"
            make_forecast_save(save)
            with closing(sqlite3.connect(save)) as db, db:
                db.executescript("""
                    ALTER TABLE FCT_SystemBody ADD COLUMN ParentBodyID INTEGER;
                    ALTER TABLE FCT_SystemBody ADD COLUMN PlanetNumber INTEGER;
                    ALTER TABLE FCT_SystemBody ADD COLUMN OrbitNumber INTEGER;
                    UPDATE FCT_SystemBody SET PlanetNumber=2 WHERE SystemBodyID=100;
                    UPDATE FCT_SystemBody SET PlanetNumber=1 WHERE SystemBodyID=101;
                    INSERT INTO FCT_Star VALUES (8,1,11,2,0.6,500,500);
                    INSERT INTO FCT_SystemBody
                        (GameID,SystemID,SystemBodyID,StarID,BodyClass,ParentBodyID,PlanetNumber,OrbitNumber)
                    VALUES
                        (8,1,25,11,1,NULL,1,1),
                        (8,1,99,51,2,101,1,10),
                        (8,1,201,NULL,2,101,1,2),
                        (8,1,202,51,2,NULL,2,1),
                        (8,1,22,51,3,NULL,0,10),
                        (8,1,198,51,3,NULL,0,2),
                        (8,1,19,11,3,NULL,0,1),
                        (8,1,12,51,5,NULL,0,10),
                        (8,1,111,51,5,NULL,0,2);
                    INSERT INTO FCT_SystemBodyName VALUES (8,123,1,201,'Zenith'),(8,123,1,99,'Alpha');
                """)
            dispatch("sync", {"path": str(save), "gameId": 8, "raceId": 123})

            def bodies(**selection):
                return dispatch("terraforming", {"systemId": 1, **selection})["bodies"]

            self.assertEqual([b["bodyId"] for b in bodies()], [101, 201, 99, 100, 202, 25, 198, 22, 19, 111, 12])
            first_star = bodies(starId=51)
            self.assertEqual([b["bodyId"] for b in first_star], [101, 201, 99, 100, 202, 198, 22, 111, 12])
            self.assertEqual([b["name"] for b in first_star[:4]], ["Rime", "Zenith", "Alpha", "Aster"])
            self.assertGreater(first_star[0]["colonyCost"], first_star[3]["colonyCost"])

    def test_legacy_bodies_without_ordinals_use_distance_and_still_keep_moons_together(self):
        rows = [
            {"bodyId": 12, "bodyClass": 2, "parentBodyId": 4, "orbitalDistance": 50},
            {"bodyId": 23, "bodyClass": 1, "orbitalDistance": 2},
            {"bodyId": 3, "bodyClass": 2, "parentBodyId": 4, "orbitalDistance": 900},
            {"bodyId": 4, "bodyClass": 1, "orbitalDistance": 1},
            {"bodyId": 1, "bodyClass": 5},
            {"bodyId": 2, "bodyClass": 3},
        ]
        self.assertEqual([body["bodyId"] for body in system_layout(rows, {})], [4, 12, 3, 23, 2, 1])
