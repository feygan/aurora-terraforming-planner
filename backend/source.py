"""Read a consistent, read-only Aurora snapshot for the standalone Terraforming Planner.

Save parsing and planning are adapted from Galactic Exploration Archive v2.23.0.
"""

from contextlib import closing, contextmanager
from datetime import date, datetime, timedelta
from math import hypot, isfinite
from pathlib import Path
import sqlite3
from time import monotonic


BODY_TYPES = {
    1: "Asteroid", 2: "Terrestrial", 3: "Dwarf planet", 4: "Gas giant", 5: "Superjovian",
    7: "Small moon", 8: "Moon", 9: "Large moon", 10: "Small terrestrial",
    11: "Terrestrial moon", 14: "Comet",
}
HYDRO_TYPES = {1: "None", 2: "Vapour", 3: "Liquid", 4: "Ice sheet"}
BODY_ORBIT_UNITS = {1: "AU", 2: "km", 3: "AU", 5: "AU"}
KILOMETRES_PER_AU = 149_597_870.7


class ArchiveError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


CORE = {
    "FCT_Game": "GameID GameName StartYear GameTime",
    "FCT_Race": "GameID RaceID RaceName NPR",
    "FCT_System": "GameID SystemID",
    "FCT_RaceSysSurvey": "GameID RaceID SystemID Name Discovered DiscoveredTime",
    "FCT_SystemBody": "GameID SystemID SystemBodyID BodyClass",
}


def clean_text(value):
    return value.strip() if isinstance(value, str) else ""


def finite_number(value):
    return value if isinstance(value, (int, float)) and isfinite(value) else None


def celsius_from_kelvin(value):
    number = finite_number(value)
    return number - 273.15 if number is not None and number >= 0 else None


def component_label(value):
    if not isinstance(value, int) or value <= 0:
        return None
    letters = []
    while value:
        value, offset = divmod(value - 1, 26)
        letters.append(chr(ord("A") + offset))
    return "".join(reversed(letters))


def roman_number(value):
    if not isinstance(value, int) or not 1 <= value <= 3999:
        return str(value) if value is not None else None
    units = (
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
        (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    )
    result = []
    for number, label in units:
        count, value = divmod(value, number)
        result.append(label * count)
    return "".join(result)


def game_day(start_year, seconds):
    if not isinstance(start_year, int) or finite_number(seconds) is None:
        return None
    if seconds < 0:
        return None
    try:
        return (date(start_year, 1, 1) + timedelta(seconds=seconds)).isoformat()
    except (ValueError, OverflowError):
        return None


def discovery_day(row, start_year):
    value = clean_text(row["Discovered"])
    for format_string in ("%d %B %Y", "%d %b %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, format_string).date().isoformat()
        except ValueError:
            pass
    if isinstance(row["DiscoveredTime"], (int, float)) and row["DiscoveredTime"] > 0:
        return game_day(start_year, row["DiscoveredTime"])
    return None


def database_path(value):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ArchiveError("database_unavailable", "Select Aurora's saved-game database to continue.")
    try:
        path = Path(value).expanduser().resolve(strict=True)
        with path.open("rb") as source:
            header = source.read(100)
    except (OSError, RuntimeError) as exc:
        raise ArchiveError("database_unavailable", "The selected database could not be opened. Check its location and permissions.") from exc
    if not header.startswith(b"SQLite format 3\x00") or len(header) < 100:
        raise ArchiveError("database_incompatible", "The selected file is not a readable SQLite database.")
    if 2 in header[18:20]:
        raise ArchiveError(
            "database_incompatible",
            "This database uses SQLite write-ahead logging (WAL). This build reads Aurora's rollback-journal saves. Select a compatible saved-game database.",
        )
    return path


@contextmanager
def open_snapshot(value):
    path = database_path(value)
    with closing(sqlite3.connect(":memory:")) as snapshot:
        try:
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.25)) as source:
                source.execute("PRAGMA query_only = ON")
                source.execute("PRAGMA trusted_schema = OFF")
                deadline = monotonic() + 5

                def limit_backup(_status, _remaining, _total):
                    if monotonic() >= deadline:
                        raise ArchiveError("database_busy", "Aurora's save remained busy. Try Sync again after the game finishes saving.")

                source.backup(snapshot, pages=256, progress=limit_backup, sleep=0.05)
        except sqlite3.Error as exc:
            code = getattr(exc, "sqlite_errorcode", 0) & 0xFF
            reason = str(exc).casefold()
            if code in (5, 6, 8) or any(word in reason for word in ("locked", "busy", "readonly")):
                raise ArchiveError("database_busy", "Aurora's save is locked or needs recovery. Try again after Aurora finishes saving.") from exc
            if code in (11, 26) or "malformed" in reason or "not a database" in reason:
                raise ArchiveError("database_incompatible", "The saved-game database is damaged or unreadable.") from exc
            raise ArchiveError("database_unavailable", "SQLite could not read the selected Aurora database.") from exc
        snapshot.execute("PRAGMA trusted_schema = OFF")
        snapshot.execute("PRAGMA query_only = ON")
        snapshot.row_factory = sqlite3.Row
        yield AuroraSnapshot(path, snapshot)


class AuroraSnapshot:
    def __init__(self, path, connection):
        self.path = path
        self.db = connection
        self.schema = {}
        tables = self.db.execute("SELECT name FROM sqlite_schema WHERE type = 'table'").fetchall()
        for row in tables:
            table = row["name"]
            cols = self.db.execute("SELECT name FROM pragma_table_info(?)", (table,))
            self.schema[table.casefold()] = {col["name"].casefold() for col in cols}
        missing = [table for table, cols in CORE.items() if not self.supports(table, cols)]
        if missing:
            raise ArchiveError(
                "database_incompatible",
                "The selected file does not have the required Aurora save schema: " + ", ".join(missing) + ".",
            )

    def supports(self, table, columns):
        available = self.schema.get(table.casefold(), set())
        return set(columns.casefold().split()) <= available

    def optional_columns(self, table, alias, names):
        available = self.schema.get(table.casefold(), set())
        return ", ".join(
            f"{alias}.{name} AS {name}" if name.casefold() in available else f"NULL AS {name}"
            for name in names.split()
        )

    def game_cards(self):
        game_rows = self.db.execute("SELECT GameID, GameName, StartYear, GameTime FROM FCT_Game ORDER BY GameName, GameID")
        cards = []
        for row in game_rows:
            card = self.game_card(row)
            players = self.human_players(row["GameID"])
            if players and card["gameDate"]:
                cards.append(card | {"players": players})
        if not cards:
            raise ArchiveError("selection_invalid", "The save contains no supported player-controlled campaign.")
        return cards

    @staticmethod
    def game_card(row):
        return {
            "gameId": row["GameID"],
            "gameName": clean_text(row["GameName"]) or f"Campaign {row['GameID']}",
            "gameDate": game_day(row["StartYear"], row["GameTime"]),
        }

    def human_players(self, game_id):
        optional = self.optional_columns("FCT_Race", "r", "RaceTitle FlagPic Red Green Blue")
        races = self.db.execute(
            f"""SELECT r.RaceID, r.RaceName, {optional}
                  FROM FCT_Race r WHERE r.GameID = ? AND r.NPR = 0
                 ORDER BY r.RaceName, r.RaceID""",
            (game_id,),
        )
        players = []
        for race in races:
            rgb = [race[key] for key in ("Red", "Green", "Blue")]
            accent = ""
            if all(isinstance(n, int) and 0 <= n <= 255 for n in rgb) and any(rgb):
                accent = "#" + "".join(f"{n:02x}" for n in rgb)
            flag = clean_text(race["FlagPic"])
            if any(char in flag for char in "\\/:\0") or flag in {".", ".."}:
                flag = ""
            players.append({
                "raceId": race["RaceID"],
                "raceName": clean_text(race["RaceName"]),
                "raceTitle": clean_text(race["RaceTitle"]),
                "species": self.capital_species(game_id, race["RaceID"]),
                "flagFile": flag,
                "accentColor": accent,
            })
        return players

    def capital_species(self, game_id, race_id):
        if not (
            self.supports("FCT_Population", "GameID RaceID SpeciesID Capital")
            and self.supports("FCT_Species", "GameID SpeciesID SpeciesName")
        ):
            return ""
        rows = self.db.execute(
            """SELECT DISTINCT s.SpeciesName
                 FROM FCT_Population p
                 JOIN FCT_Species s ON s.GameID = p.GameID AND s.SpeciesID = p.SpeciesID
                WHERE p.GameID = ? AND p.RaceID = ? AND p.Capital <> 0""",
            (game_id, race_id),
        )
        names = {clean_text(row["SpeciesName"]) for row in rows} - {""}
        return names.pop() if len(names) == 1 else ""

    def selection(self, game_id, race_id):
        game = self.db.execute(
            "SELECT GameID, GameName, StartYear, GameTime FROM FCT_Game WHERE GameID = ?", (game_id,)
        ).fetchone()
        players = self.human_players(game_id) if game else []
        found = [player for player in players if player["raceId"] == race_id]
        if len(found) != 1:
            raise ArchiveError("selection_invalid", "Select a player-controlled civilisation that exists in the selected campaign.")
        if not self.game_card(game)["gameDate"]:
            raise ArchiveError("database_incompatible", "The selected campaign's game clock could not be read.")
        return game, found[0]

    def discover_systems(self, game, race_id, warnings):
        fields = self.optional_columns("FCT_RaceSysSurvey", "r", "Xcor Ycor SurveyDone")
        physical = self.optional_columns("FCT_System", "s", "Age SolSystem")
        rows = self.db.execute(
            f"""SELECT r.SystemID, r.Name, r.Discovered, r.DiscoveredTime, {fields}, {physical}
                  FROM FCT_RaceSysSurvey r
                  JOIN FCT_System s ON s.GameID = r.GameID AND s.SystemID = r.SystemID
                 WHERE r.GameID = ? AND r.RaceID = ?
                 ORDER BY r.SystemID""",
            (game["GameID"], race_id),
        )
        systems = {}
        omitted = 0
        for row in rows:
            name = clean_text(row["Name"])
            day = discovery_day(row, game["StartYear"])
            if not name or not day:
                omitted += 1
                continue
            if row["SystemID"] in systems:
                raise ArchiveError("database_incompatible", "Duplicate discovery entries prevented a safe import.")
            systems[row["SystemID"]] = {
                "systemId": row["SystemID"], "name": name, "gameDate": day,
                "discoveredTime": finite_number(row["DiscoveredTime"]),
                "ageGyr": finite_number(row["Age"]),
                "isSol": None if row["SolSystem"] is None else row["SolSystem"] == 1,
                "x": finite_number(row["Xcor"]), "y": finite_number(row["Ycor"]),
                "gravitationalSurveyComplete": None if row["SurveyDone"] is None else row["SurveyDone"] == 1,
            }
        if omitted:
            warnings.append(f"{omitted} system entries had no confirmed discovery date or player-visible name.")
        return systems

    def visible_stars(self, game_id, systems, warnings):
        if not self.supports("FCT_Star", "GameID SystemID StarID"):
            warnings.append("The save does not expose compatible stellar records.")
            return {}
        fields = self.optional_columns(
            "FCT_Star", "s",
            "ComponentNumber OrbitingComponent StarTypeID Xcor Ycor Luminosity Eccentricity OrbitalDistance OrbitalPeriod",
        )
        types = {}
        if self.supports("DIM_StellarType", "StellarTypeID"):
            type_fields = self.optional_columns("DIM_StellarType", "t", "SpectralClass SpectralNumber SizeText Mass Radius Temperature")
            for row in self.db.execute(f"SELECT t.StellarTypeID, {type_fields} FROM DIM_StellarType t"):
                spectral_type = None
                if clean_text(row["SpectralClass"]):
                    spectral_type = "".join(str(row[col]) for col in (
                        "SpectralClass", "SpectralNumber", "SizeText",
                    ) if row[col] is not None)
                types[row["StellarTypeID"]] = {
                    "spectralType": spectral_type, "massSolar": finite_number(row["Mass"]),
                    "radiusSolar": finite_number(row["Radius"]), "effectiveTemperatureK": finite_number(row["Temperature"]),
                }
        stars = {}
        for system_id in systems:
            rows = self.db.execute(
                f"SELECT s.StarID, {fields} FROM FCT_Star s WHERE s.GameID = ? AND s.SystemID = ? ORDER BY s.StarID",
                (game_id, system_id),
            )
            for row in rows:
                star_id = row["StarID"]
                if star_id in stars:
                    raise ArchiveError("database_incompatible", "Duplicate stellar identities prevented a safe import.")
                component = component_label(row["ComponentNumber"])
                stars[star_id] = {
                    "starId": star_id, "systemId": system_id, "componentNumber": row["ComponentNumber"],
                    "component": component, "orbitingComponent": row["OrbitingComponent"] or None,
                    "name": f"Star {component}" if component else f"Star ID {star_id}",
                    "xKm": finite_number(row["Xcor"]), "yKm": finite_number(row["Ycor"]),
                    "luminositySolar": finite_number(row["Luminosity"]),
                    "eccentricity": finite_number(row["Eccentricity"]),
                    "orbitalDistance": finite_number(row["OrbitalDistance"]), "orbitalDistanceUnit": None,
                    "orbitalPeriod": finite_number(row["OrbitalPeriod"]), "orbitalPeriodUnit": None,
                    **types.get(row["StarTypeID"], {"spectralType": None, "massSolar": None, "radiusSolar": None, "effectiveTemperatureK": None}),
                }
        groups = {}
        for star in stars.values():
            key = (star["systemId"], star["componentNumber"])
            groups.setdefault(key, []).append(star["starId"])
        for star in stars.values():
            parents = groups.get((star["systemId"], star["orbitingComponent"]), [])
            star["parentStarId"] = parents[0] if (
                star["orbitingComponent"] is not None and len(parents) == 1 and parents[0] != star["starId"]
            ) else None
        return stars

    @staticmethod
    def label_bodies(bodies, systems, stars):
        star_counts = {}
        for star in stars.values():
            system_id = star["systemId"]
            star_counts[system_id] = star_counts.get(system_id, 0) + 1
        for body in bodies.values():
            parent = bodies.get(body["parentBodyId"])
            if parent is None or parent["systemId"] != body["systemId"] or parent["bodyId"] == body["bodyId"]:
                body["parentBodyId"] = None
            star = stars.get(body["starId"])
            if star is None or star["systemId"] != body["systemId"]:
                body["starId"] = None

        # Some saves identify a moon's host through its planet alone.
        for body in bodies.values():
            if body["bodyClass"] == 2 and body["starId"] is None:
                parent = bodies.get(body["parentBodyId"])
                if parent and parent["bodyClass"] == 1:
                    body["starId"] = parent["starId"]

        def orbital_name(body, ancestors):
            if body["name"]:
                return body["name"]
            body_id = body["bodyId"]
            system_id = body["systemId"]
            star = stars.get(body["starId"])
            system_name = systems[system_id]["name"]
            orbit = body["orbitNumber"]
            body_class = body["bodyClass"]
            planet = roman_number(body["planetNumber"])
            prefix = system_name
            if star and star_counts[system_id] > 1:
                prefix += "-" + (star["component"] or f"StarID{star['starId']}")

            if body_id in ancestors:
                return f"Body #{body_id}"
            if body_class == 1 and planet is not None:
                return f"{prefix} {planet}"
            if body_class == 2 and orbit is not None:
                parent = bodies.get(body["parentBodyId"])
                parent_name = orbital_name(parent, ancestors | {body_id}) if parent else None
                if parent_name is None and planet is not None:
                    parent_name = f"{prefix} {planet}"
                return f"{parent_name} - Moon {orbit}" if parent_name else f"Moon {orbit}"
            if body_class == 3 and orbit is not None:
                return f"Asteroid #{orbit}"
            if body_class == 5 and orbit is not None:
                return f"Comet #{orbit}"
            return f"Body #{body_id}"

        for body in bodies.values():
            body["name"] = orbital_name(body, set())

    def terrain_definitions(self):
        terrain = {}
        if self.supports("DIM_PlanetaryTerrain", "TerrainID Name"):
            terrain_fields = self.optional_columns(
                "DIM_PlanetaryTerrain", "t",
                "Abbreviation BaseTerrainType MinimumHydro MaximumHydro MinimumOxygen MinimumTemperature MaximumTemperature "
                "MinimumTectonics MaximumTectonics FrozenGas AtmosphericGas AtmosphereRequired MinTempRange",
            )
            for row in self.db.execute(f"SELECT t.TerrainID, t.Name, {terrain_fields} FROM DIM_PlanetaryTerrain t"):
                terrain[row["TerrainID"]] = {
                    "id": row["TerrainID"], "name": clean_text(row["Name"]), "abbreviation": clean_text(row["Abbreviation"]) or None,
                    "eligibility": {key: finite_number(row[key]) for key in row.keys() if key not in ("TerrainID", "Name", "Abbreviation")},
                }
        return terrain

    def visible_bodies(self, game_id, race_id, systems, stars, coverage, warnings, terrain):
        known_names = self.supports("FCT_SystemBodyName", "GameID RaceID SystemID SystemBodyID Name")
        fields = self.optional_columns(
            "FCT_SystemBody", "b",
            "StarID PlanetNumber OrbitNumber ParentBodyID BodyTypeID Xcor Ycor Radius Gravity SurfaceTemp AtmosPress "
            "HydroExt HydroID OrbitalDistance Eccentricity Year DayValue Mass Density TidalLock DominantTerrain "
            "Tilt MagneticField RadiationLevel DustLevel BaseTemp GHFactor AGHFactor "
            "Albedo TectonicActivity Name ParentBodyType DistanceToParent Ring FixedBody",
        )
        names = {}
        if known_names:
            rows = self.db.execute(
                "SELECT SystemID, SystemBodyID, Name FROM FCT_SystemBodyName WHERE GameID = ? AND RaceID = ?",
                (game_id, race_id),
            )
            for row in rows:
                if row["SystemID"] not in systems:
                    continue
                key = (row["SystemID"], row["SystemBodyID"])
                name = clean_text(row["Name"])
                if key in names and names[key] != name:
                    raise ArchiveError("database_incompatible", "Conflicting body names prevented a safe import.")
                names[key] = name
        bodies, direct_star_distances = {}, {}
        for system_id in systems:
            rows = self.db.execute(
                f"""SELECT b.SystemBodyID, b.BodyClass, {fields}
                      FROM FCT_SystemBody b WHERE b.GameID = ? AND b.SystemID = ?""",
                (game_id, system_id),
            )
            for row in rows:
                body_id = row["SystemBodyID"]
                if body_id in bodies:
                    raise ArchiveError("database_incompatible", "Duplicate celestial body identities prevented a safe import.")
                eligible = terrain.get(row["DominantTerrain"])
                bodies[body_id] = {
                    "bodyId": body_id, "systemId": system_id, "bodyClass": row["BodyClass"],
                    "name": names.get((system_id, body_id)) or None,
                    "starId": row["StarID"], "parentBodyId": row["ParentBodyID"],
                    "planetNumber": row["PlanetNumber"], "orbitNumber": row["OrbitNumber"],
                    "bodyTypeId": row["BodyTypeID"], "bodyType": BODY_TYPES.get(row["BodyTypeID"]),
                    "hasRings": bool(row["Ring"]) if row["Ring"] in (0, 1) else None,
                    "xKm": finite_number(row["Xcor"]), "yKm": finite_number(row["Ycor"]),
                    "radiusKm": finite_number(row["Radius"]), "gravityEarth": finite_number(row["Gravity"]),
                    "surfaceTemperatureC": celsius_from_kelvin(row["SurfaceTemp"]),
                    "surfaceTemperatureK": finite_number(row["SurfaceTemp"]),
                    "atmospherePressureAtm": finite_number(row["AtmosPress"]),
                    "hydrospherePercent": finite_number(row["HydroExt"]),
                    "hydrosphereTypeCode": row["HydroID"],
                    "hydrosphereType": HYDRO_TYPES.get(row["HydroID"]),
                    "orbitalDistance": finite_number(row["OrbitalDistance"]),
                    "orbitalDistanceUnit": BODY_ORBIT_UNITS.get(row["BodyClass"]),
                    "eccentricity": finite_number(row["Eccentricity"]),
                    "orbitalPeriodHours": finite_number(row["Year"]),
                    "rotationHours": finite_number(row["DayValue"]),
                    "massEarth": finite_number(row["Mass"]), "densityEarth": finite_number(row["Density"]),
                    "tidallyLocked": None if row["TidalLock"] is None else row["TidalLock"] == 1,
                    "dominantTerrain": eligible["name"] if eligible else None,
                    "dominantTerrainId": row["DominantTerrain"] if eligible else None,
                    "terrainDefinition": eligible,
                    "axialTiltDegrees": finite_number(row["Tilt"]), "magneticFieldEarth": finite_number(row["MagneticField"]),
                    "radiationLevel": finite_number(row["RadiationLevel"]), "dustLevel": finite_number(row["DustLevel"]),
                    "baseTemperatureC": celsius_from_kelvin(row["BaseTemp"]),
                    "baseTemperatureK": finite_number(row["BaseTemp"]),
                    "fixedBody": None if row["FixedBody"] is None else row["FixedBody"] == 1,
                    "greenhouseFactor": finite_number(row["GHFactor"]), "antiGreenhouseFactor": finite_number(row["AGHFactor"]),
                    "albedo": finite_number(row["Albedo"]), "tectonicActivityCode": row["TectonicActivity"],
                }
                if row["ParentBodyType"] == 0 and row["BodyClass"] in (1, 3, 5):
                    distance_au = finite_number(row["DistanceToParent"])
                    if distance_au is not None and distance_au > 0:
                        direct_star_distances[body_id] = finite_number(distance_au * KILOMETRES_PER_AU)
        self.label_bodies(bodies, systems, stars)
        for body in bodies.values():
            star = stars.get(body["starId"])
            distance = None
            if star:
                coordinates = (body["xKm"], body["yKm"], star["xKm"], star["yKm"])
                if None not in coordinates:
                    x, y, star_x, star_y = coordinates
                    distance = finite_number(hypot(x - star_x, y - star_y)) or None
                if distance is None:
                    distance = direct_star_distances.get(body["bodyId"])
            body["distanceToStarKm"] = distance
        self.visible_atmospheres(game_id, bodies, warnings)
        return bodies

    def visible_atmospheres(self, game_id, bodies, warnings):
        compatible = (
            self.supports("FCT_AtmosphericGas", "GameID SystemBodyID AtmosGasID")
            and self.supports("DIM_Gases", "GasID Name")
        )
        fields = self.schema.get("fct_atmosphericgas", set())
        pressure = next((name for name in ("GasAtm", "GasPressureAtm", "PartialPressureAtm", "PartialPressure", "GasPressure", "AtmosGasAtm")
                         if name.casefold() in fields), None)
        percentage = next((name for name in ("AtmosGasPercentage", "AtmosphericGasPercentage", "GasPercentage", "AtmosPercentage",
                                             "Percentage", "GasPercent", "AtmosPercent", "Percent") if name.casefold() in fields), None)
        for body in bodies.values():
            body["atmosphere"] = {"pressureAtm": body["atmospherePressureAtm"], "gases": [] if compatible and (pressure or percentage) else None}
        if not compatible or not (pressure or percentage):
            if bodies:
                warnings.append("Gas composition is unavailable in the selected save.")
            return
        gas_symbol = self.optional_columns("DIM_Gases", "g", "Symbol")
        p = f"a.{pressure}" if pressure else "NULL"
        pc = f"a.{percentage}" if percentage else "NULL"
        frozen = next((name for name in ("FrozenOut", "IsFrozenOut") if name.casefold() in fields), None)
        f = f"a.{frozen}" if frozen else "NULL"
        rows = self.db.execute(
            f"""SELECT a.SystemBodyID, a.AtmosGasID, g.Name, {gas_symbol}, {p} AS Partial, {pc} AS Percentage, {f} AS Frozen
                  FROM FCT_AtmosphericGas a JOIN DIM_Gases g ON g.GasID = a.AtmosGasID
                 WHERE a.GameID = ? ORDER BY a.SystemBodyID, a.AtmosGasID""",
            (game_id,),
        )
        for row in rows:
            body = bodies.get(row["SystemBodyID"])
            name = clean_text(row["Name"])
            if body is None or not name:
                continue
            total = body["atmospherePressureAtm"]
            partial, percent = finite_number(row["Partial"]), finite_number(row["Percentage"])
            if percent is None and partial is not None and total and total > 0:
                percent = round(100 * partial / total, 8)
            if partial is None and percent is not None and total is not None:
                partial = round(percent * total / 100, 10)
            body["atmosphere"]["gases"].append({
                "gasId": row["AtmosGasID"],
                "name": name, "symbol": clean_text(row["Symbol"]) or None, "percentage": percent,
                "partialPressureAtm": partial, "frozenOut": None if row["Frozen"] is None else row["Frozen"] == 1,
            })


    def known_jumps(self, game_id, race_id, systems, coverage, warnings):
        compatible = (
            self.supports("FCT_JumpPoint", "GameID WarpPointID SystemID WPLink")
            and self.supports("FCT_RaceJumpPointSurvey", "GameID RaceID WarpPointID Charted Explored")
        )
        coverage["jumps"] = compatible
        if not compatible:
            warnings.append("This save does not provide compatible player-specific jump-point records.")
            return {}, {}
        positions = self.supports("FCT_JumpPoint", "Xcor Ycor")
        local_xy = "j.Xcor, j.Ycor" if positions else "NULL AS Xcor, NULL AS Ycor"
        target_xy = "t.Xcor AS targetX, t.Ycor AS targetY" if positions else "NULL AS targetX, NULL AS targetY"
        if not positions:
            warnings.append("Jump-point coordinates are unavailable. Jump links can be listed without travel distances.")
        rows = self.db.execute(
            f"""SELECT j.WarpPointID, j.SystemID, {local_xy}, r.Charted, r.Explored,
                       t.WarpPointID AS targetId, t.SystemID AS targetSystemId, {target_xy}
                  FROM FCT_RaceJumpPointSurvey r
                  JOIN FCT_JumpPoint j ON j.GameID = r.GameID AND j.WarpPointID = r.WarpPointID
                  LEFT JOIN FCT_JumpPoint t ON r.Explored = 1 AND t.GameID = j.GameID
                       AND t.WarpPointID = j.WPLink AND t.WPLink = j.WarpPointID
                 WHERE r.GameID = ? AND r.RaceID = ? AND (r.Charted = 1 OR r.Explored = 1)
                 ORDER BY j.WarpPointID""",
            (game_id, race_id),
        ).fetchall()
        points = {}
        links = {}
        incomplete = 0
        for row in rows:
            here, there = row["SystemID"], row["targetSystemId"]
            if here not in systems:
                continue
            source, target = row["WarpPointID"], row["targetId"]
            points[source] = {
                "jumpPointId": source, "systemId": here, "xKm": finite_number(row["Xcor"]),
                "yKm": finite_number(row["Ycor"]), "charted": row["Charted"] == 1,
                "explored": row["Explored"] == 1, "name": f"Jump point #{source}",
            }
            if row["Explored"] != 1:
                continue
            if target is None or there not in systems:
                incomplete += 1
                continue
            points.setdefault(target, {
                "jumpPointId": target, "systemId": there, "xKm": finite_number(row["targetX"]),
                "yKm": finite_number(row["targetY"]), "charted": None, "explored": None,
                "name": f"Jump point #{target}",
            })
            links[f"{source}:{target}"] = {
                "fromJumpPointId": source, "toJumpPointId": target,
                "fromSystemId": here, "toSystemId": there,
                "fromName": systems[here]["name"], "toName": systems[there]["name"],
            }
        if incomplete:
            warnings.append(f"{incomplete} explored jump-point records lacked a verified player-known destination.")
        return points, links


    def read_campaign(self, game_id, race_id):
        from terraforming_data import read_terraforming

        game, identity = self.selection(game_id, race_id)
        warnings, coverage = [], {}
        systems = self.discover_systems(game, race_id, warnings)
        stars = self.visible_stars(game_id, systems, warnings)
        terrain = self.terrain_definitions()
        bodies = self.visible_bodies(game_id, race_id, systems, stars, coverage, warnings, terrain)
        # Naval HQ range affects orbital terraforming capacity across system boundaries.
        _, links = self.known_jumps(game_id, race_id, systems, coverage, warnings)
        campaign = {
            **self.game_card(game), "identity": identity, "warnings": warnings, "coverage": coverage,
            "systems": {str(k): v for k, v in systems.items()},
            "stars": {str(k): v for k, v in stars.items()},
            "bodies": {str(k): v for k, v in bodies.items()},
            "jumps": links,
        }
        campaign["terraforming"] = read_terraforming(self, game_id, race_id, campaign)
        gas_rules = ("FrozenGas", "AtmosphericGas", "AtmosphereRequired")
        available = [self.supports("DIM_PlanetaryTerrain", column) for column in gas_rules]
        campaign["terraforming"]["terrainCatalogue"] = {
            "gasRules": True if all(available) else (None if any(available) else False),
            "terrains": list(terrain.values()),
        }
        return campaign
