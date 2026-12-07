"""Read-only and civilisation-scoped terraforming inputs."""

from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from source import open_snapshot
from fixture import add_terraforming_fixture, make_game_file


class TerraformingSyncTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "fixture.db"
        make_game_file(self.path)

    def campaign(self):
        original = self.path.read_bytes()
        with open_snapshot(str(self.path)) as source:
            campaign = source.read_campaign(8, 123)
        self.assertEqual(self.path.read_bytes(), original)
        return campaign

    def test_projects_saved_units_and_owned_assets(self):
        add_terraforming_fixture(self.path)
        campaign = self.campaign()
        inputs = campaign["terraforming"]
        self.assertTrue(inputs["available"])
        self.assertEqual(inputs["rateAtmPerUnitYear"], 0.00048)
        self.assertEqual(inputs["gameSpeed"], 0.75)
        self.assertEqual(inputs["gameSpeedPercent"], 75)
        self.assertEqual(inputs["constructionCycleSeconds"], 432000)
        self.assertEqual(inputs["colonizationSkill"], 0.8)
        self.assertEqual(inputs["species"]["speciesId"], 2)
        self.assertEqual(inputs["speciesSource"], "capital colony")
        self.assertEqual(inputs["speciesById"]["3"]["derivedFromSpeciesId"], 2)
        self.assertEqual([tech["techId"] for tech in inputs["researchedRates"]], [11])
        self.assertEqual(set(inputs["colonies"]), {"11", "12"})
        self.assertEqual(set(inputs["speciesById"]), {"2", "3"})
        active = inputs["colonies"]["11"]
        self.assertEqual((active["gasId"], active["action"], active["targetAtm"]), (13, "remove", 0))
        self.assertEqual((active["groundUnits"], active["infrastructure"]), (16, 4))
        self.assertNotIn("lowGravityInfrastructure", active)
        self.assertAlmostEqual(active["groundEffectiveUnits"], 16 * 1.25 * 1.05 * 0.8 * 0.5 * 0.8 * 0.75)
        self.assertEqual((active["orbitalUnits"], active["orbitalWorkingUnits"]), (4, 3))
        self.assertAlmostEqual(active["orbitalEffectiveUnits"], 1.8)
        idle = inputs["colonies"]["12"]
        self.assertEqual((idle["gasId"], idle["groundUnits"], idle["orbitalUnits"]), (None, 0, 0))
        gas = inputs["gases"][1]
        self.assertEqual(gas["gasId"], 13)
        self.assertTrue(gas["liquidWaterPossible"])
        self.assertEqual(gas["toxicity"]["10"], {"rating": 2, "ppm": 5000, "cutoffPercent": 0.5})
        self.assertEqual(campaign["bodies"]["100"]["atmosphere"]["gases"], [
            {"gasId": 13, "name": "Carbon dioxide", "symbol": "CO2", "percentage": 25.0,
             "partialPressureAtm": 0.1, "frozenOut": True},
        ])

    def test_sync_keeps_unchosen_terrain_and_detects_catalogue_generation(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                CREATE TABLE DIM_PlanetaryTerrain (TerrainID INTEGER, Name TEXT, BaseTerrainType INTEGER);
                INSERT INTO DIM_PlanetaryTerrain VALUES (1,'Barren',1),(32,'Grassland',1);
                ALTER TABLE FCT_SystemBody ADD COLUMN DominantTerrain INTEGER;
                UPDATE FCT_SystemBody SET DominantTerrain=1;
            """)
        legacy = self.campaign()["terraforming"]["terrainCatalogue"]
        self.assertFalse(legacy["gasRules"])
        self.assertEqual({row["name"] for row in legacy["terrains"]}, {"Grassland", "Barren"})
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("ALTER TABLE DIM_PlanetaryTerrain ADD COLUMN AtmosphericGas INTEGER")
        self.assertIsNone(self.campaign()["terraforming"]["terrainCatalogue"]["gasRules"])
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                ALTER TABLE DIM_PlanetaryTerrain ADD COLUMN FrozenGas INTEGER;
                ALTER TABLE DIM_PlanetaryTerrain ADD COLUMN AtmosphereRequired INTEGER;
                UPDATE DIM_PlanetaryTerrain SET FrozenGas=0, AtmosphericGas=0, AtmosphereRequired=0;
            """)
        modern = self.campaign()["terraforming"]["terrainCatalogue"]
        self.assertTrue(modern["gasRules"])
        self.assertEqual(modern["terrains"][0]["eligibility"]["AtmosphereRequired"], 0)

    def test_missing_tables_are_not_treated_as_zero_capacity(self):
        inputs = self.campaign()["terraforming"]
        self.assertFalse(inputs["available"])
        self.assertIsNone(inputs["rateAtmPerUnitYear"])
        self.assertIsNone(inputs["gameSpeed"])
        self.assertIsNone(inputs["species"])
        self.assertIsNone(inputs["gases"])
        self.assertEqual(inputs["colonies"], {})

    def test_projects_leaders_staffing_and_actual_construction_timing(self):
        add_terraforming_fixture(self.path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                ALTER TABLE FCT_Commander ADD COLUMN Name TEXT;
                UPDATE FCT_Commander SET Name = 'Planetary fixture' WHERE CommanderID = 1;
                UPDATE FCT_Commander SET Name = 'Sector fixture' WHERE CommanderID = 2;
                UPDATE FCT_Commander SET Name = 'Captain fixture' WHERE CommanderID = 3;
                CREATE TABLE FCT_Shipyard (GameID, RaceID, ShipyardID, PopulationID, ParentShipID, SYType, Slipways, Capacity);
                INSERT INTO FCT_Shipyard VALUES (8,123,1,11,0,1,2,4000), (8,123,2,11,0,2,1,10000),
                    (8,123,3,11,50,1,2,100000), (8,456,4,11,0,1,2,100000);
                ALTER TABLE FCT_Game ADD COLUMN LastGrowthTime REAL;
                UPDATE FCT_Game SET GameTime = 5529600, LastGrowthTime = 5184000 WHERE GameID = 8;
                CREATE TABLE FCT_Increments (GameID INTEGER, GameTime REAL, Length INTEGER);
                INSERT INTO FCT_Increments VALUES (8,0,2592000), (8,2592000,2592000), (8,5184000,345600),
                    (9,0,5529600);
            """)
        inputs = self.campaign()["terraforming"]
        self.assertEqual(inputs["recentIncrementSeconds"], 345600)
        self.assertEqual(inputs["actualConstructionTurnSeconds"], 2592000)
        self.assertEqual(inputs["constructionElapsedSeconds"], 345600)
        colony = inputs["colonies"]["11"]
        self.assertEqual(colony["name"], "Capital colony")
        self.assertEqual(colony["governor"]["name"], "Planetary fixture")
        self.assertEqual(colony["sectorGovernor"]["name"], "Sector fixture")
        self.assertAlmostEqual(colony["sectorGovernorModifier"], 1.05)
        self.assertEqual(colony["orbitalShips"][0]["commander"]["name"], "Captain fixture")
        self.assertAlmostEqual(colony["groundFacilityCount"], 12.5)
        self.assertAlmostEqual(colony["workforce"]["installationDemandMillions"], 1.7125)
        self.assertAlmostEqual(colony["workforce"]["shipyardDemandMillions"], 2.25)
        self.assertAlmostEqual(colony["workforce"]["availableMillions"], 3.17)
        self.assertAlmostEqual(colony["workforce"]["terraformingStaffedMillions"], 1.37)
        self.assertAlmostEqual(colony["groundInstallations"][0]["staffedWorkersMillions"], 1.05)

    def test_models_naval_admin_chain_and_next_cycle_fleet_assignment(self):
        add_terraforming_fixture(self.path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                ALTER TABLE FCT_Commander ADD COLUMN Name TEXT;
                ALTER TABLE FCT_Commander ADD COLUMN RankID INTEGER;
                UPDATE FCT_Commander SET RankID = 103 WHERE CommanderID = 3;
                INSERT INTO FCT_Commander VALUES (8,123,6,12,1007,0,0,'Local command',102),
                    (8,123,7,12,1008,0,0,'Parent command',101);
                INSERT INTO FCT_CommanderBonuses VALUES (8,6,9,1.4), (8,7,9,1.8);
                CREATE TABLE FCT_Ranks (GameID, RaceID, RankID, RankType, Priority);
                INSERT INTO FCT_Ranks VALUES (8,123,101,0,8), (8,123,102,0,9), (8,123,103,0,10);
                CREATE TABLE FCT_NavalAdminCommand (GameID, RaceID, NavalAdminCommandID, ParentAdminCommandID,
                    AdminCommandName, PopulationID, ShipID, AdminCommandTypeID, MinimumRankPriority);
                INSERT INTO FCT_NavalAdminCommand VALUES (8,123,1007,1008,'Child command',11,0,6,10),
                    (8,123,1008,0,'Root command',11,0,6,10);
                CREATE TABLE DIM_NavalAdminCommandType (CommandTypeID, Industrial, Radius);
                INSERT INTO DIM_NavalAdminCommandType VALUES (6,0.25,1);
                ALTER TABLE FCT_Fleet ADD COLUMN SystemID INTEGER DEFAULT 1;
                UPDATE FCT_Fleet SET ParentCommandID = 1007 WHERE FleetID = 7;
                INSERT INTO FCT_Fleet VALUES (8,123,20,0,100,500,200,0,1);
                INSERT INTO FCT_Ship VALUES (8,123,20,1,51,0,100);
            """)
        colony = self.campaign()["terraforming"]["colonies"]["11"]
        active, eligible = colony["orbitalShips"]
        self.assertEqual((active["shipId"], active["assignment"], active["damagedModules"]), (44, "assigned", 1))
        self.assertEqual((eligible["shipId"], eligible["assignment"]), (51, "eligible"))
        self.assertEqual([entry["status"] for entry in active["navalAdminCommands"]], ["applied", "applied"])
        self.assertEqual([entry["requiredRankPriority"] for entry in active["navalAdminCommands"]], [9, 8])
        self.assertAlmostEqual(active["navalAdminModifier"], 1.1 * 1.2)
        self.assertAlmostEqual(eligible["navalAdminModifier"], 1.2)
        self.assertAlmostEqual(colony["orbitalEffectiveUnits"], 1.8 * 1.1 * 1.2 + 4 * 1.2)

    def test_explicit_race_species_takes_precedence_when_present(self):
        add_terraforming_fixture(self.path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                ALTER TABLE FCT_Race ADD COLUMN PrimarySpeciesID INTEGER;
                UPDATE FCT_Race SET PrimarySpeciesID = 3 WHERE RaceID = 123;
            """)
        inputs = self.campaign()["terraforming"]
        self.assertEqual(inputs["species"]["speciesId"], 3)
        self.assertEqual(inputs["speciesSource"], "civilisation")

    def test_moon_uses_parent_stellar_orbit_and_period(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                CREATE TABLE FCT_Star (GameID INTEGER, SystemID INTEGER, StarID INTEGER, Luminosity REAL);
                INSERT INTO FCT_Star VALUES (8, 1, 41, 1);
                ALTER TABLE FCT_SystemBody ADD COLUMN StarID INTEGER;
                ALTER TABLE FCT_SystemBody ADD COLUMN ParentBodyID INTEGER;
                ALTER TABLE FCT_SystemBody ADD COLUMN OrbitalDistance REAL;
                ALTER TABLE FCT_SystemBody ADD COLUMN Eccentricity REAL;
                ALTER TABLE FCT_SystemBody ADD COLUMN Year REAL;
                UPDATE FCT_SystemBody SET StarID = 41, OrbitalDistance = 2, Eccentricity = 0.5,
                    Year = 26280 WHERE SystemBodyID = 100;
                UPDATE FCT_SystemBody SET StarID = 41, OrbitalDistance = 340000, Eccentricity = 0.012,
                    Year = 640, ParentBodyID = 100 WHERE SystemBodyID = 101;
            """)
        bodies = self.campaign()["bodies"]
        orbit = {"periapsisAu": 1, "apoapsisAu": 3, "starLuminositySolar": 1, "periodYears": 3}
        self.assertEqual(bodies["100"]["orbitalTemperatureContext"], orbit)
        self.assertEqual(bodies["101"]["orbitalTemperatureContext"], orbit)
        self.assertGreater(bodies["101"]["periapsisBaseTemperatureC"], bodies["101"]["apoapsisBaseTemperatureC"])
