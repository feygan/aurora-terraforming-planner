"""Explain the selected save-catalogue row using the inputs and achieved environment."""


def fmt(value):
    return f"{value:.9g}"


def band(low, high, unit):
    if abs(high - low) < 1e-9:
        return f"{fmt(low)}{unit}"
    return f"{fmt(low)} to {fmt(high)}{unit}"


def reading(value, places):
    rounded = round(value, places)
    # A value very close to a cutoff should stay visibly on the correct side.
    return fmt(value) if rounded == 0 and value else fmt(rounded)


def check(label, required, forecast):
    return {"label": label, "required": required, "forecast": forecast}


def setting(label, value, detail):
    return {"label": label, "value": value, "detail": detail}


TECTONICS = {1: "Dead", 2: "Hot Spot", 3: "Plastic", 4: "Plate Tectonics", 5: "Platelet Tectonics", 6: "Extreme"}


def narrower_water(row, hydro, possible):
    """Hold the route's other conditions fixed and examine every distinct water interval."""
    def active(candidate, amount):
        rule = candidate["eligibility"]
        return rule["MinimumHydro"] <= amount <= rule["MaximumHydro"]

    original = sum(active(candidate, hydro) for candidate in possible)
    if original <= 1:
        return None
    boundaries = {0, 100}
    for candidate in possible:
        rule = candidate["eligibility"]
        boundaries.update(value for value in (rule["MinimumHydro"], rule["MaximumHydro"]) if 0 <= value <= 100)
    boundaries = sorted(boundaries)
    proposals = []
    for low, high in zip(boundaries, boundaries[1:]):
        if high - low < 1:  # Leave room on both sides for water transfer at construction updates.
            continue
        value = round((low + high) / 2, 2)
        if active(row, value):
            count = sum(active(candidate, value) for candidate in possible)
            if count < original:
                proposals.append((count, abs(value - hydro), value))
    return min(proposals) if proposals else None


def make_guidance(row, climate, state, targets, *, rules, endpoint, limits, orbit_bounds,
                  family_name, choices, water_candidates, complete, modern, legacy_gate):
    body = climate.body
    base = row["id"] == rules["BaseTerrainType"]
    temperature, pressure, atmospheric = endpoint
    hydro = state.hydro
    desired_water = targets.get("hydroPercent")
    desired_temp = targets.get("temperatureC")
    water_value = "Automatic (leave blank)" if targets.get("hydroAutomatic") else f"{fmt(desired_water if desired_water is not None else hydro)}%"
    temp_value = "Leave blank" if desired_temp is None else f"{fmt(desired_temp)} °C"
    settings = [
        setting("Target water coverage (%)", water_value, f"This plan finishes at {fmt(round(hydro, 4))}% coverage."),
        setting("Ideal final temperature (°C)", temp_value,
                f"The forecast at the planning position is {fmt(round(temperature, 3))} °C."),
    ]
    checks = []
    gas_ids = set()
    if legacy_gate:
        checks.append(check("Legacy base-terrain rule", *legacy_gate))
        return {"settings": settings, "checks": checks, "gasIds": [],
                "trigger": "The legacy rules fall back to this body's base terrain under these conditions.",
                "orbit": "The normal catalogue thresholds for this terrain do not control this fallback."}

    water_min, water_max = rules["MinimumHydro"], rules["MaximumHydro"]
    tmin, tmax = rules["MinimumTemperature"], rules["MaximumTemperature"]
    oxygen = atmospheric.get(10, 0)
    checks.append(check("Water coverage", band(water_min, water_max, "%"), f"{fmt(round(hydro, 4))}%"))
    if (water_min > 0 or water_max < 100) and climate.water is not None:
        gas_ids.add(climate.water)
    # Compare Kelvin with the same offset used by Aurora's terrain catalogue.
    checks.append(check("Temperature", band(tmin, tmax, " °C") + " in Aurora",
                        band(round(limits[0], 4), round(limits[1], 4), " °C") + " on Aurora’s scale"))
    if tmin > -273 or tmax < 2000:
        settings[1]["detail"] += " Aurora's terrain scale reads 0.15 °C higher than the planner."
        gas_ids.update(climate.thermal_gases)
    if rules["MinTempRange"] > 0:
        checks.append(check("Seasonal temperature swing", f"At least {fmt(rules['MinTempRange'])} °C",
                            f"{fmt(limits[1] - limits[0])} °C"))
    if rules["MinimumOxygen"] > 0:
        checks.append(check("Oxygen partial pressure", f"At least {fmt(rules['MinimumOxygen'])} atm",
                            f"{fmt(oxygen)} atm"))
        gas_ids.add(10)
    if modern:
        requirement = {0: "Below 0.005 atm", 1: "At least 0.005 atm",
                       2: "Any pressure", 3: "Any pressure (base terrain)"}[rules["AtmosphereRequired"]]
        checks.append(check("Total atmospheric pressure", requirement, f"{fmt(pressure)} atm" if abs(pressure - 0.005) < 0.00001 else f"{reading(pressure, 6)} atm"))
        for key, phase in (("FrozenGas", "frozen"), ("AtmosphericGas", "in the atmosphere")):
            gas = rules[key]
            if gas:
                gas_ids.add(gas)
                name = climate.gases.get(gas, {}).get("name") or f"Gas #{gas:g}"
                amount = state.gases[gas] if key == "FrozenGas" else atmospheric[gas]
                checks.append(check(name, "Present and " + phase, f"{fmt(amount)} atm equivalent, {phase}"))
    else:
        checks.append(check("Legacy pressure range", "Above 0 and at most 10 atm", f"{fmt(pressure)} atm" if abs(pressure - 0.005) < 0.00001 else f"{reading(pressure, 6)} atm"))
    code = body["tectonicActivityCode"]
    checks.append(check("Fixed geology", f"{family_name} family · tectonic levels " +
                        band(rules["MinimumTectonics"], rules["MaximumTectonics"], ""),
                        f"{family_name} · {TECTONICS.get(code, 'level')} ({fmt(code)})"))

    if base:
        orbit = "Base terrains do not enter the additional whole-orbit draw in Aurora 3.3.1." if modern else ""
    elif orbit_bounds is None:
        orbit = "The save lacks the orbital temperatures needed to confirm year-round eligibility."
    else:
        fits = orbit_bounds[0] >= tmin - 1e-9 and orbit_bounds[1] <= tmax + 1e-9
        span = band(round(orbit_bounds[0], 3), round(orbit_bounds[1], 3), " °C")
        orbit = (f"Whole-orbit temperature check: {span} on Aurora’s scale. The modelled temperatures fit. "
                 "Check gas and pressure readings when Aurora processes the order."
                 if fits else f"Whole-orbit temperature check: {span} on Aurora’s scale. This terrain fits the "
                              "planning position but misses the temperature limits for a whole-orbit draw.")
    others = sorted(candidate["name"] for candidate in choices if candidate["id"] != row["id"])
    if modern and pressure >= 0.005 and not base and complete:
        proposal = narrower_water(row, hydro, water_candidates)
        if proposal:
            count, _, value = proposal
            outcome = ("only this terrain fits" if count == 1 else f"{count} terrains fit, including this one")
            settings.append(setting("Alternative water target", f"{fmt(value)}%",
                                    f"At the same temperature and gas mix, {outcome}. "
                                    "Recalculate to check the new climate and colony cost."))

    if body["dominantTerrainId"] == row["id"]:
        trigger = "The save already records this terrain. Keep the listed conditions to maintain eligibility."
    elif base:
        trigger = ("Below 0.005 atm a base terrain can enter the replacement draw if the current terrain needs an "
                   "atmosphere or leaves its water or temperature limits." if modern and pressure < 0.005 else
                   "This is the family's fallback when its specialised terrains cease to qualify.")
    elif modern and pressure < 0.005:
        trigger = ("Below 0.005 atm the ordinary refresh replaces the current terrain only if it needs an atmosphere "
                   "or its water or temperature limits are crossed.")
    elif body["dominantTerrainId"] == rules["BaseTerrainType"]:
        trigger = "The saved terrain is the base type. A climate update can replace it once a specialised terrain qualifies."
    else:
        trigger = "A normal climate refresh keeps the current terrain while it qualifies and draws a replacement when it falls outside its limits."
    saved_hydro = body.get("hydrospherePercent")
    if saved_hydro is not None and (saved_hydro < water_min or saved_hydro > water_max):
        limit = water_min if saved_hydro < water_min else water_max
        action = "raise" if saved_hydro < water_min else "lower"
        trigger += f" From the saved {fmt(saved_hydro)}%, {action} water coverage to the {fmt(limit)}% boundary to enter its range."
    oxygen_min = rules["MinimumOxygen"]
    saved_rows = (body.get("atmosphere") or {}).get("gases")
    if oxygen_min > 0 and saved_rows is not None:
        saved_o2 = next((g for g in saved_rows if g["gasId"] == 10), None)
        saved_atm = 0 if saved_o2 is None or saved_o2.get("frozenOut") is True else saved_o2.get("partialPressureAtm")
        if saved_atm is not None and saved_atm < oxygen_min and (saved_o2 is None or saved_o2.get("frozenOut") is not None):
            trigger += f" Gaseous oxygen must rise from {fmt(saved_atm)} to at least {fmt(oxygen_min)} atm."
    if modern and not base:
        trigger += (" In Aurora 3.3.1 a gas update that adds a year-round candidate can trigger another draw if the "
                    "ordinary refresh keeps a non-base terrain. Dropping competitors alone does not trigger that draw.")
    if others:
        trigger += " Other matches at this forecast: " + ", ".join(others) + "."
    if not complete:
        trigger += " Incomplete family records may hide other matches."
    return {"settings": settings, "checks": checks, "trigger": trigger, "orbit": orbit, "gasIds": sorted(gas_ids)}
