"""Synthetic save built from Galactic Exploration Archive v2.23.0 test fixtures."""

from contextlib import closing
from pathlib import Path
import sqlite3


def make_game_file(path):
    with closing(sqlite3.connect(path)) as source:
        source.executescript("""
            CREATE TABLE FCT_Game (GameID INTEGER, GameName TEXT, StartYear INTEGER, GameTime REAL);
            CREATE TABLE FCT_Race (GameID INTEGER, RaceID INTEGER, RaceName TEXT, NPR INTEGER);
            CREATE TABLE FCT_System (GameID INTEGER, SystemID INTEGER);
            CREATE TABLE FCT_RaceSysSurvey (
                GameID INTEGER, RaceID INTEGER, SystemID INTEGER, Name TEXT, Discovered TEXT, DiscoveredTime REAL);
            CREATE TABLE FCT_SystemBody (GameID INTEGER, SystemID INTEGER, SystemBodyID INTEGER, BodyClass INTEGER);
            CREATE TABLE FCT_SystemBodySurveys (GameID INTEGER, RaceID INTEGER, SystemBodyID INTEGER);
            CREATE TABLE FCT_MineralDeposit (
                GameID INTEGER, SystemID INTEGER, SystemBodyID INTEGER, MaterialID INTEGER, Amount REAL, Accessibility REAL);
            CREATE TABLE FCT_RaceJumpPointSurvey (
                GameID INTEGER, RaceID INTEGER, WarpPointID INTEGER, Charted INTEGER, Explored INTEGER);
            CREATE TABLE FCT_JumpPoint (GameID INTEGER, WarpPointID INTEGER, SystemID INTEGER, WPLink INTEGER, Xcor REAL, Ycor REAL);
            CREATE TABLE DIM_EventType (EventTypeID INTEGER, Description TEXT);
            CREATE TABLE FCT_GameLog (
                GameID INTEGER, RaceID INTEGER, SMOnly INTEGER, Time REAL, IncrementID INTEGER,
                EventType INTEGER, MessageText TEXT, SystemID INTEGER, PopulationID INTEGER);

            INSERT INTO FCT_Game VALUES (8, 'Fixture campaign', 2050, 259200);
            INSERT INTO FCT_Race VALUES (8, 123, 'Fixture player', 0), (8, 456, 'NPC', 1);
            INSERT INTO FCT_System VALUES (8, 1), (8, 2), (8, 3), (8, 4);
            INSERT INTO FCT_RaceSysSurvey VALUES
                (8, 123, 1, 'Home', '01 January 2050', 0),
                (8, 123, 2, 'Neighbour', '02 January 2050', 86400),
                (8, 456, 3, 'Hidden', '03 January 2050', 172800);
            INSERT INTO FCT_SystemBody VALUES (8, 1, 100, 1), (8, 1, 101, 2), (8, 3, 102, 2);
            INSERT INTO FCT_SystemBodySurveys VALUES (8, 123, 100), (8, 456, 101);
            INSERT INTO FCT_MineralDeposit VALUES (8, 1, 100, 1, 111, 0.4), (8, 1, 101, 1, 222, 0.8);
            INSERT INTO FCT_JumpPoint VALUES
                (8, 10, 1, 20, 0, 0), (8, 20, 2, 10, 0, 0),
                (8, 11, 1, 21, 4, 5), (8, 21, 2, 11, 6, 7),
                (8, 22, 2, 30, 1, 1), (8, 30, 3, 22, 1, 1);
            INSERT INTO FCT_RaceJumpPointSurvey VALUES (8, 123, 10, 1, 1), (8, 123, 11, 1, 0), (8, 123, 22, 1, 1);
            INSERT INTO DIM_EventType VALUES (60, 'Research Completed');
            INSERT INTO FCT_GameLog VALUES
                (8, 123, 0, 100, 1, 60, 'Player research', 1, 0),
                (8, 123, 0, 100, 1, 60, 'Player research', 1, 0),
                (8, 123, 1, 100, 1, 60, 'Spacemaster research', 1, 0),
                (8, 123, 0, 100, 1, 60, 'Undiscovered system research', 3, 0),
                (8, 456, 0, 100, 1, 60, 'NPC research', 1, 0);
        """)


def add_terraforming_fixture(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
          ALTER TABLE FCT_Game ADD COLUMN TerraformingSpeed REAL;
          ALTER TABLE FCT_Game ADD COLUMN MinConstructionPeriod INTEGER;
          ALTER TABLE FCT_Race ADD COLUMN TerraformingRate REAL;
          ALTER TABLE FCT_Race ADD COLUMN ColonizationSkill REAL;
          UPDATE FCT_Game SET TerraformingSpeed = 75, MinConstructionPeriod = 432000;
          UPDATE FCT_Race SET TerraformingRate = 0.00048, ColonizationSkill = 0.8 WHERE RaceID = 123;
          UPDATE FCT_Race SET TerraformingRate = 0.003, ColonizationSkill = 1 WHERE RaceID = 456;
          ALTER TABLE FCT_RaceSysSurvey ADD COLUMN SectorID INTEGER;
          UPDATE FCT_RaceSysSurvey SET SectorID = 7 WHERE RaceID = 123 AND SystemID = 1;
          ALTER TABLE FCT_SystemBody ADD COLUMN RadiationLevel REAL;
          ALTER TABLE FCT_SystemBody ADD COLUMN AtmosPress REAL;
          ALTER TABLE FCT_SystemBody ADD COLUMN FixedBody INTEGER;
          ALTER TABLE FCT_SystemBody ADD COLUMN SurfaceTemp REAL;
          ALTER TABLE FCT_SystemBody ADD COLUMN BaseTemp REAL;
          ALTER TABLE FCT_SystemBody ADD COLUMN Xcor REAL;
          ALTER TABLE FCT_SystemBody ADD COLUMN Ycor REAL;
          UPDATE FCT_SystemBody SET RadiationLevel = 5000, AtmosPress = 0.4, FixedBody = 0, SurfaceTemp = 280,
            BaseTemp = 255, Xcor = 500, Ycor = 200 WHERE SystemBodyID = 100;
          CREATE TABLE FCT_Species (GameID INTEGER, SpeciesID INTEGER, SpeciesName TEXT, DerivedSpeciesID INTEGER,
            BreatheID INTEGER, Oxygen REAL, OxyDev REAL, PressMax REAL, Temperature REAL, TempDev REAL,
            Gravity REAL, GravDev REAL, PopulationDensityModifier REAL);
          INSERT INTO FCT_Species VALUES
            (8,2,'Baseline fixture',0,10,0.2,0.1,4,287,24,1,0.9,1.5),
            (8,3,'Derived fixture',2,10,0.18,0.08,5,280,30,0.7,0.6,1.7),
            (8,4,'Foreign fixture',0,3,0.2,0.1,4,190,20,0.7,0.6,1.0),
            (9,2,'Other campaign fixture',0,4,0.2,0.1,4,240,20,0.7,0.6,1.0);
          CREATE TABLE FCT_Population (GameID INTEGER, RaceID INTEGER, PopulationID INTEGER, PopName TEXT,
            SystemID INTEGER, SystemBodyID INTEGER, Population REAL, SpeciesID INTEGER, Capital INTEGER,
            TerraformingGasID INTEGER, TerraformStatus INTEGER, MaxAtm REAL, Efficiency REAL,
            UnrestPoints REAL, PoliticalStatus INTEGER, LastColonyCost REAL);
          INSERT INTO FCT_Population VALUES
            (8,123,11,'Capital colony',1,100,20,2,1,13,0,0,0.8,20,1,2),
            (8,123,12,'Derived colony',1,101,40,3,0,0,1,0,1,0,1,3),
            (8,456,13,'Foreign colony',1,100,900,4,1,4,1,0.8,1,0,1,0);
          CREATE TABLE FCT_PopulationInstallations (GameID INTEGER, PopID INTEGER, PlanetaryInstallationID INTEGER, Amount REAL);
          INSERT INTO FCT_PopulationInstallations VALUES (8,11,6,10.5),(8,11,8,2),(8,13,6,200),(9,11,6,100);
          CREATE TABLE DIM_PlanetaryInstallation (PlanetaryInstallationID INTEGER, Name TEXT, TerraformValue REAL,
            Workers REAL, InfrastructureValue REAL, LGInfrastructureValue REAL);
          INSERT INTO DIM_PlanetaryInstallation VALUES
            (6,'Terraforming Installation',1.5,0.125,0,0),(8,'Hybrid Installation',0.5,0.2,2,1);
          CREATE TABLE FCT_Commander (GameID INTEGER, RaceID INTEGER, CommanderID INTEGER, CommandType INTEGER,
            CommandID INTEGER, Deceased INTEGER, RetireStatus INTEGER);
          INSERT INTO FCT_Commander VALUES (8,123,1,3,11,0,0),(8,123,2,4,7,0,0),(8,123,3,1,44,0,0),
            (8,456,4,3,11,0,0),(8,123,5,3,11,0,1);
          CREATE TABLE FCT_CommanderBonuses (GameID INTEGER, CommanderID INTEGER, BonusID INTEGER, BonusValue REAL);
          INSERT INTO FCT_CommanderBonuses VALUES (8,1,9,1.25),(8,2,9,1.2),(8,3,9,1.2),(8,4,9,4),(8,5,9,5);
          CREATE TABLE DIM_CommanderBonusType (BonusID INTEGER, Description TEXT);
          INSERT INTO DIM_CommanderBonusType VALUES (9,'Terraforming');
          CREATE TABLE DIM_PopPoliticalStatus (StatusID INTEGER, StatusName TEXT, ProductionMod REAL);
          INSERT INTO DIM_PopPoliticalStatus VALUES (1,'Fixture status',0.75);
          CREATE TABLE FCT_SectorCommand (GameID INTEGER, RaceID INTEGER, SectorCommandID INTEGER, SectorName TEXT);
          INSERT INTO FCT_SectorCommand VALUES (8,123,7,'Fixture sector');
          CREATE TABLE FCT_Fleet (GameID INTEGER, RaceID INTEGER, FleetID INTEGER, AssignedPopulationID INTEGER,
            OrbitBodyID INTEGER, Xcor REAL, Ycor REAL, ParentCommandID INTEGER);
          INSERT INTO FCT_Fleet VALUES (8,123,7,11,100,500,200,0),(8,456,8,11,100,500,200,0),(8,123,9,11,100,600,200,0);
          CREATE TABLE FCT_Ship (GameID INTEGER, RaceID INTEGER, FleetID INTEGER, ShipClassID INTEGER, ShipID INTEGER,
            Destroyed INTEGER, CurrentCrew INTEGER);
          INSERT INTO FCT_Ship VALUES (8,123,7,1,44,0,50),(8,123,7,1,45,1,100),
            (8,456,8,1,46,0,100),(8,123,9,1,47,0,100);
          CREATE TABLE FCT_ShipClass (GameID INTEGER, RaceID INTEGER, ShipClassID INTEGER, Terraformers INTEGER, Crew INTEGER);
          INSERT INTO FCT_ShipClass VALUES (8,123,1,4,100),(8,456,1,10,100);
          CREATE TABLE FCT_DamagedComponent (GameID INTEGER, ShipID INTEGER, ComponentID INTEGER, Number INTEGER);
          INSERT INTO FCT_DamagedComponent VALUES (8,44,90,1),(8,44,91,1),(9,44,90,2);
          CREATE TABLE FCT_ShipDesignComponents (GameID INTEGER, SDComponentID INTEGER, ComponentTypeID INTEGER);
          INSERT INTO FCT_ShipDesignComponents VALUES (0,90,33),(0,91,12);
          CREATE TABLE FCT_TechSystem (GameID INTEGER, RaceID INTEGER, TechSystemID INTEGER, Name TEXT,
            TechTypeID INTEGER, AdditionalInfo REAL);
          INSERT INTO FCT_TechSystem VALUES (0,0,11,'Terraforming fixture',57,0.00048),(0,0,12,'Future rate fixture',57,0.003);
          CREATE TABLE FCT_RaceTech (GameID INTEGER, RaceID INTEGER, TechID INTEGER);
          INSERT INTO FCT_RaceTech VALUES (8,123,11),(8,456,12),(9,123,12);
          CREATE TABLE DIM_Gases (GasID INTEGER, Name TEXT, Symbol TEXT, GHGas INTEGER, AntiGHGas INTEGER,
            BoilingPoint REAL, FreezingPoint REAL, BreathableGas INTEGER, LiquidWaterPossible TEXT, IceHydrospherePossible INTEGER,
            DangerousOxygen INTEGER, DangerousPPMOxygen REAL);
          INSERT INTO DIM_Gases VALUES
            (0,'None','',0,0,0,0,0,'FALSE',0,0,0),
            (10,'Oxygen','O2',0,0,90,54,1,'TRUE',1,0,0),(13,'Carbon dioxide','CO2',1,0,195,195,0,'true',1,2,5000);
          CREATE TABLE FCT_AtmosphericGas (GameID INTEGER, SystemBodyID INTEGER, AtmosGasID INTEGER,
            GasAtm REAL, AtmosGasPercentage REAL, FrozenOut INTEGER);
          INSERT INTO FCT_AtmosphericGas VALUES (8,100,13,0.1,25,1),(9,100,10,1,100,0);
        """)


def make_forecast_save(path):
    """Create a fresh invented Aurora campaign with a temperate and a cold world."""
    make_game_file(path)
    add_terraforming_fixture(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            UPDATE FCT_Game SET GameName = 'Survey expedition' WHERE GameID = 8;
            UPDATE FCT_Race SET RaceName = 'Meridian Directorate' WHERE RaceID = 123;
            UPDATE FCT_RaceSysSurvey SET Name = 'Lumen' WHERE RaceID = 123 AND SystemID = 1;
            CREATE TABLE FCT_Star (GameID INTEGER, SystemID INTEGER, StarID INTEGER, ComponentNumber INTEGER,
                Luminosity REAL, Xcor REAL, Ycor REAL);
            INSERT INTO FCT_Star VALUES (8, 1, 51, 1, 1, 0, 0);
            CREATE TABLE FCT_SystemBodyName (GameID INTEGER, RaceID INTEGER, SystemID INTEGER, SystemBodyID INTEGER, Name TEXT);
            INSERT INTO FCT_SystemBodyName VALUES (8,123,1,100,'Aster'),(8,123,1,101,'Rime');
            ALTER TABLE FCT_SystemBody ADD COLUMN StarID INTEGER;
            ALTER TABLE FCT_SystemBody ADD COLUMN Radius REAL;
            ALTER TABLE FCT_SystemBody ADD COLUMN Gravity REAL;
            ALTER TABLE FCT_SystemBody ADD COLUMN HydroExt REAL;
            ALTER TABLE FCT_SystemBody ADD COLUMN HydroID INTEGER;
            ALTER TABLE FCT_SystemBody ADD COLUMN BodyTypeID INTEGER;
            ALTER TABLE FCT_SystemBody ADD COLUMN Year REAL;
            ALTER TABLE FCT_SystemBody ADD COLUMN OrbitalDistance REAL;
            ALTER TABLE FCT_SystemBody ADD COLUMN Eccentricity REAL;
            ALTER TABLE FCT_SystemBody ADD COLUMN TectonicActivity INTEGER;
            ALTER TABLE FCT_SystemBody ADD COLUMN DominantTerrain INTEGER;
            ALTER TABLE FCT_SystemBody ADD COLUMN DustLevel REAL;
            ALTER TABLE FCT_SystemBody ADD COLUMN Albedo REAL;
            ALTER TABLE FCT_SystemBody ADD COLUMN TidalLock INTEGER;
            UPDATE FCT_SystemBody SET StarID=51, Radius=6378, Gravity=1, HydroExt=21, HydroID=3,
                Year=8766, OrbitalDistance=1, Eccentricity=0, BodyTypeID=2, BodyClass=1, TectonicActivity=3,
                DominantTerrain=1, DustLevel=0, Albedo=1, TidalLock=0, AtmosPress=0.8, SurfaceTemp=287,
                BaseTemp=266, RadiationLevel=0 WHERE SystemBodyID=100;
            UPDATE FCT_SystemBody SET StarID=51, Radius=5800, Gravity=0.89, HydroExt=8, HydroID=4,
                Year=13000, OrbitalDistance=1.3, Eccentricity=0, BodyTypeID=2, BodyClass=1, TectonicActivity=2,
                DominantTerrain=1, DustLevel=0, Albedo=1, TidalLock=0, AtmosPress=0.25, SurfaceTemp=231,
                BaseTemp=225, RadiationLevel=0 WHERE SystemBodyID=101;
            INSERT INTO DIM_Gases VALUES
                (5,'Water Vapour','H2O',0,0,246,245,0,'true',1,0,0),
                (7,'Nitrogen','N2',0,0,77,63,0,'true',1,0,0),
                (20,'Aestusium','Ae',1,0,1,1,0,'true',1,0,0),
                (22,'Frigusium','Fr',0,1,1,1,0,'true',1,0,0);
            DELETE FROM FCT_AtmosphericGas WHERE GameID=8;
            INSERT INTO FCT_AtmosphericGas VALUES
                (8,100,7,0.6,75,0),(8,100,10,0.2,25,0),(8,101,7,0.25,100,0);
            UPDATE FCT_Population SET TerraformingGasID=0 WHERE GameID=8 AND RaceID=123;
            INSERT INTO FCT_PopulationInstallations VALUES (8,12,6,60);
            CREATE TABLE DIM_PlanetaryTerrain (TerrainID INTEGER, Name TEXT, BaseTerrainType INTEGER,
                MinimumHydro REAL, MaximumHydro REAL, MinimumOxygen REAL, MinimumTemperature REAL,
                MaximumTemperature REAL, MinimumTectonics INTEGER, MaximumTectonics INTEGER, MinTempRange REAL,
                AtmosphereRequired INTEGER, FrozenGas INTEGER, AtmosphericGas INTEGER);
            INSERT INTO DIM_PlanetaryTerrain VALUES
                (1,'Barren',1,0,100,0,-273,500,0,6,0,3,0,0),
                (32,'Grassland',1,15,75,0.05,-40,50,0,6,0,1,0,0),
                (33,'Temperate Forest',1,20,100,0.1,-5,35,0,6,0,1,0,0);
        """)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Create a synthetic Aurora SQLite save for testing.")
    parser.add_argument("output", type=Path)
    location = parser.parse_args().output
    if location.exists():
        parser.error("Choose a new file path.")
    make_forecast_save(location)
    print(location.resolve())
