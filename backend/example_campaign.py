"""A fictional campaign for trying the planner before opening an Aurora save."""


DEMO_SELECTION = {"systemId": 1, "starId": 11, "bodyId": 101}
GAME_DATE = "2248-05-12"


def _gas(identity, name, freezing, boiling, *, warming=False, cooling=False):
    return {
        "gasId": identity, "name": name,
        "freezingPointC": freezing, "boilingPointC": boiling,
        "greenhouse": warming, "antiGreenhouse": cooling,
        "toxicity": {"10": {"rating": 0, "cutoffPercent": None}},
    }


def _terrain(identity, name, **limits):
    # The example uses a small fictional catalogue, just as a real save supplies
    # its own catalogue. The planner applies the same eligibility rules to both.
    rules = {
        "BaseTerrainType": 1, "MinimumHydro": 0, "MaximumHydro": 100,
        "MinimumOxygen": 0, "MinimumTemperature": -273, "MaximumTemperature": 400,
        "MinimumTectonics": 0, "MaximumTectonics": 6, "MinTempRange": 0,
        "AtmosphereRequired": 1, "FrozenGas": 0, "AtmosphericGas": 0,
    }
    return {"id": identity, "name": name, "eligibility": rules | limits}


def _atmosphere(gases):
    return {"gases": [{"gasId": identity, "partialPressureAtm": pressure, "frozenOut": False}
                      for identity, pressure in gases.items()]}


def sample_record():
    """Return a fresh example in the same shape as a read-only import."""
    orbit = {"periapsisAu": 0.97, "apoapsisAu": 1.03,
             "starLuminositySolar": 1, "periodYears": 1}
    morrow = {
        "bodyId": 101, "systemId": 1, "starId": 11, "name": "Morrow", "planetNumber": 1, "orbitNumber": 1,
        "bodyClass": 1, "bodyTypeId": 2, "bodyType": "Terrestrial",
        "radiusKm": 6080, "gravityEarth": 0.94,
        "baseTemperatureC": -18.15, "surfaceTemperatureC": 0.21,
        "albedo": 1, "dustLevel": 0, "atmospherePressureAtm": 0.72,
        "atmosphere": _atmosphere({7: 0.704, 10: 0.015, 5: 0.001}),
        "hydrospherePercent": 17.4, "hydrosphereType": "Liquid",
        "tidallyLocked": False, "eccentricity": 0.03, "orbitalPeriodHours": 8760,
        "orbitalTemperatureContext": orbit, "tectonicActivityCode": 3,
        "dominantTerrainId": 1, "dominantTerrain": "Barren",
    }
    rime = {
        "bodyId": 102, "systemId": 1, "starId": 11, "parentBodyId": 101, "name": "Rime",
        "planetNumber": 1, "orbitNumber": 1,
        "bodyClass": 2, "bodyTypeId": 8, "bodyType": "Moon",
        "radiusKm": 2790, "gravityEarth": 0.31,
        "baseTemperatureC": -18.15, "surfaceTemperatureC": -50.42,
        "albedo": 0.87, "dustLevel": 0, "atmospherePressureAtm": 0.04,
        "atmosphere": _atmosphere({7: 0.04}), "hydrospherePercent": 8,
        "hydrosphereType": "Ice sheet", "tidallyLocked": True, "eccentricity": 0.03,
        "orbitalPeriodHours": 652, "parentOrbitalPeriodHours": 8760,
        "orbitalTemperatureContext": orbit.copy(), "tectonicActivityCode": 2,
        "dominantTerrainId": 1, "dominantTerrain": "Barren",
    }
    species = {
        "speciesId": 1, "name": "Humans", "breathingGasId": 10,
        "breathingTargetAtm": 0.2, "breathingToleranceAtm": 0.1, "maxPressureAtm": 4,
        "temperatureC": 14, "temperatureToleranceC": 24, "gravityG": 1,
        "gravityToleranceG": 0.7, "populationDensityModifier": 1,
    }
    anchorage = {
        "colonyId": 51, "name": "Tern Anchorage", "speciesId": 1, "bodyId": 101,
        "colonyCost": 2, "infrastructure": 1600, "lowGravityInfrastructure": 0,
        "groundUnits": 96, "groundFacilityCount": 96, "groundEffectiveUnits": 96,
        "orbitalUnits": 12, "orbitalEffectiveUnits": 12, "efficiency": 1,
        "groundInstallations": [{
            "name": "Terraforming Installation", "count": 96, "unitWeight": 1,
            "workersMillionsPerUnit": 0.05, "workersDemandMillions": 4.8,
            "staffedWorkersMillions": 4.8,
        }],
        "workforce": {
            "availableMillions": 8.2, "demandMillions": 6, "installationDemandMillions": 6,
            "shipyardDemandMillions": 0, "terraformingDemandMillions": 4.8,
            "terraformingStaffedMillions": 4.8,
        },
        "governor": {"name": "Iona Reed", "bonus": 1}, "governorBonus": 1,
        "sectorGovernorBonus": 1, "sectorGovernorModifier": 1,
        "radiationLevel": 0, "radiationModifier": 1, "unrest": 0, "stability": 1,
        "politicalStatus": "Imperial population", "politicalProductionModifier": 1,
        "orbitalShips": [{
            "shipId": 81, "name": "LCS Rainmaker", "fleetName": "Morrow Climate Service",
            "modules": 12, "workingModules": 12, "damagedModules": 0, "crew": 180,
            "requiredCrew": 180, "crewModifier": 1, "commander": {"name": "Ari Vale", "bonus": 1},
            "navalAdminModifier": 1, "effectiveModules": 12, "assignment": "assigned",
        }],
    }
    observatory = {
        "colonyId": 52, "name": "Rime Observatory", "speciesId": 1, "bodyId": 102,
        "colonyCost": 2, "infrastructure": 160, "lowGravityInfrastructure": 0,
        "groundUnits": 0, "groundFacilityCount": 0, "groundEffectiveUnits": 0,
        "groundInstallations": [], "orbitalUnits": 8, "orbitalEffectiveUnits": 8,
        "workforce": {
            "availableMillions": 0.2, "demandMillions": 0, "installationDemandMillions": 0,
            "shipyardDemandMillions": 0, "terraformingDemandMillions": 0,
            "terraformingStaffedMillions": 0,
        },
        "efficiency": 1, "governorBonus": 1, "sectorGovernorBonus": 1, "sectorGovernorModifier": 1,
        "radiationLevel": 0, "radiationModifier": 1, "unrest": 0, "stability": 1,
        "politicalStatus": "Imperial population", "politicalProductionModifier": 1,
        "orbitalShips": [{
            "shipId": 82, "name": "LCS Meltwater", "fleetName": "Rime Orbital Survey",
            "modules": 8, "workingModules": 8, "damagedModules": 0, "crew": 120,
            "requiredCrew": 120, "crewModifier": 1, "commander": {"name": "Sol Chen", "bonus": 1},
            "navalAdminModifier": 1, "effectiveModules": 8, "assignment": "assigned",
        }],
    }
    data = {
        "version": 2, "available": True, "gameDate": GAME_DATE, "missing": [],
        "gameSpeed": 1, "gameSpeedPercent": 100, "rateAtmPerUnitYear": 0.00048, "standardGroundFacilityWeight": 1,
        "constructionCycleSeconds": 5 * 86400, "constructionElapsedSeconds": 0,
        "actualConstructionTurnSeconds": 30 * 86400, "recentIncrementSeconds": 30 * 86400,
        "colonizationSkill": 1, "species": species, "colonies": {"51": anchorage, "52": observatory},
        "gases": [
            _gas(5, "Water Vapour", -28, 96), _gas(7, "Nitrogen", -210, -196),
            _gas(10, "Oxygen", -219, -183), _gas(12, "Argon", -189, -186),
            _gas(2, "Helium", -272, -269), _gas(20, "Aestusium", -272, -270, warming=True),
            _gas(22, "Frigusium", -272, -270, cooling=True),
        ],
        "terrainCatalogue": {
            "gasRules": True,
            "terrains": [
                _terrain(1, "Barren", AtmosphereRequired=3),
                _terrain(2, "Steppe", MinimumHydro=10, MaximumHydro=45,
                         MinimumOxygen=0.08, MinimumTemperature=-10, MaximumTemperature=35),
                _terrain(3, "Prairie", MinimumHydro=18, MaximumHydro=55,
                         MinimumOxygen=0.08, MinimumTemperature=-8, MaximumTemperature=36),
                _terrain(4, "Temperate Forest", MinimumHydro=30, MaximumHydro=80,
                         MinimumOxygen=0.09, MinimumTemperature=5, MaximumTemperature=30),
                _terrain(5, "Tundra", MinimumHydro=5, MinimumTemperature=-45,
                         MaximumTemperature=-10, MinimumOxygen=0.05),
                _terrain(6, "Archipelago", MinimumHydro=70, MinimumTemperature=2,
                         MaximumTemperature=55, MinimumOxygen=0.08),
            ],
        },
    }
    return {"campaign": {
        "gameId": 1, "gameName": "Lumen example", "identity": {"raceId": 1, "raceName": "Lumen Survey"},
        "gameDate": GAME_DATE, "systems": {"1": {"systemId": 1, "name": "Lumen"}},
        "stars": {"11": {"starId": 11, "systemId": 1, "name": "Lumen A"}},
        "bodies": {"101": morrow, "102": rime}, "terraforming": data,
    }}
