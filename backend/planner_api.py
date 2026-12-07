"""Local command interface for the Aurora Terraforming Planner.

The last successful snapshot stays in memory. A failed refresh leaves it available.
"""

from source import ArchiveError, open_snapshot
from terraforming import calculate, manifest


_active = None


def list_campaigns(path):
    with open_snapshot(path) as snapshot:
        cards = snapshot.game_cards()
    return {"campaigns": [
        {"gameId": card["gameId"], "name": card["gameName"], "gameDate": card["gameDate"],
         "civilisations": [
             {"raceId": player["raceId"], "name": player["raceName"] or player["raceTitle"] or f'Civilisation {player["raceId"]}'}
             for player in card["players"]
         ]}
        for card in cards
    ]}


def selection_info(record):
    campaign = record["campaign"]
    identity = campaign.get("identity") or {}
    return {
        "gameId": campaign.get("gameId"), "gameName": campaign.get("gameName"),
        "raceId": identity.get("raceId"), "raceName": identity.get("raceName") or identity.get("raceTitle"),
        "gameDate": campaign.get("gameDate"), "systemCount": len(campaign["systems"]),
        "bodyCount": len(campaign["bodies"]), "warnings": campaign.get("warnings", []),
    }


def dispatch(op, args):
    global _active
    if not isinstance(args, dict):
        raise ArchiveError("input_invalid", "The planner request is missing its settings.")
    if op == "campaigns":
        return list_campaigns(args.get("path"))
    if op == "sync":
        game_id, race_id = args.get("gameId"), args.get("raceId")
        if type(game_id) is not int or type(race_id) is not int:
            raise ArchiveError("selection_invalid", "Select a campaign and civilisation.")
        with open_snapshot(args.get("path")) as snapshot:
            record = {"campaign": snapshot.read_campaign(game_id, race_id)}
        result = selection_info(record)
        _active = record
        return result
    if op == "demo":
        from example_campaign import DEMO_SELECTION, sample_record

        record = sample_record()
        result = selection_info(record) | DEMO_SELECTION
        _active = record
        return result
    if op not in ("terraforming", "calculateTerraforming"):
        raise ArchiveError("input_invalid", "Unknown planner command.")
    if _active is None:
        raise ArchiveError("selection_required", "Open an Aurora save or try the example campaign first.")
    if op == "terraforming":
        return manifest(_active, args)
    return calculate(_active, args)
