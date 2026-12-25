# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nosimo-SN. Part of Frostfall Awareness.
"""Writes the Cold Shiver OAR configs and copies the Shiver Alpha clips (distar66, GPL v3) beside them.

Usage: python -I gen_oar.py <shiver mod folder> <output root>
The output root receives meshes/actors/character/animations/OpenAnimationReplacer/Frostfall Awareness/...
"""
import json
import shutil
import sys
from pathlib import Path

shiver_root = Path(sys.argv[1])
out_root = Path(sys.argv[2])

OAR = out_root / "meshes/actors/character/animations/OpenAnimationReplacer/Frostfall Awareness"
SUB = OAR / "Cold Shiver"
SRC = shiver_root / "meshes/actors/character/animations/DynamicAnimationReplacer/_CustomConditions/4000"

# Above Smooth Moveset (83030003), Drunk (6002107), the OSL aroused walk (6002103) and Aroused Sexy Idles
# (9001000+); below Dynamic Sprint Stop (94040000), BFCO, DD (2100000001+), DFFMA modesty (2123100970+).
PRIORITY = 90000100

V = "1.0.0.0"


def form(plugin, fid):
    return {"pluginName": plugin, "formID": fid}


def cond(name, negated=False, version=V, **params):
    c = {"condition": name, "requiredVersion": version}
    if negated:
        c["negated"] = True
    c.update(params)
    return c


def multi(name, *children, negated=False):
    c = cond(name, negated)
    c["Conditions"] = list(children)
    return c


def global_cmp(plugin, fid, op, value):
    return cond("CompareValues", **{"Value A": {"form": form(plugin, fid)}, "Comparison": op, "Value B": {"value": float(value)}})


def exposure_level(op, value):  # Update.esm FrostfallExposureLevelReadOnly, the player's exposure level (-1..6)
    return global_cmp("Update.esm", "CC0E06", op, value)


def air(op, value):  # Update.esm FrostfallCurrentTemperatureReadOnly, Weathersense temperature where the player is
    return global_cmp("Update.esm", "CC0E07", op, value)


def frost_resist(op, value):  # actor value 43 = ResistFrost
    return cond("CompareValues", **{"Value A": {"actorValue": 43, "actorValueType": "Value"}, "Comparison": op, "Value B": {"value": float(value)}})


def is_player(negated=False):
    return cond("IsActorBase", negated, **{"Actor base": form("Skyrim.esm", "7")})


def rainy():  # CurrentWeatherHasFlag: 0 pleasant, 1 cloudy, 2 rainy, 3 snow
    return cond("CurrentWeatherHasFlag", version="1.2.0.0", Flag={"value": 2.0})


AND_REVEALING = [  # Advanced Nudity Detection.esp factions, rank 1 = showing
    ("831", "AND_NudeActorFaction"),
    ("832", "AND_ToplessFaction"),
    ("833", "AND_BottomlessFaction"),
    ("82F", "AND_ShowingChestFaction"),
    ("834", "AND_ShowingBraFaction"),
    ("830", "AND_ShowingGenitalsFaction"),
    ("82E", "AND_ShowingAssFaction"),
    ("835", "AND_ShowingUnderwearFaction"),
]


def revealing():
    return multi("OR", *[
        cond("FactionRank", Faction=form("Advanced Nudity Detection.esp", fid), Comparison="==", **{"Numeric value": {"value": 1.0}})
        for fid, _ in AND_REVEALING
    ])


# Weathersense air tiers: tier n is air below these bounds (1 chilly < 6, 2 cold < 1, 3 biting < -4, 4 bone-chilling
# < -9, 5 frigid < -14). Nothing is colder than tier 5.
AIR_BELOW = {1: 6, 2: 1, 3: -4, 4: -9, 5: -14}


def tier_at_least(n):
    return air("<", AIR_BELOW[n]) if n in AIR_BELOW else None


def npc_cold(warmth):
    """Air cold enough for an NPC wearing clothing that holds off `warmth` steps (the DLL's NpcFeelsCold at shift 0):
    revealing clothing from tier 2 (tier 1 in rain), anyone from tier 4, 50+ frost resistance one tier later."""
    branches = []
    if wet := tier_at_least(1 + warmth):
        dry = tier_at_least(2 + warmth)
        in_rain = multi("AND", rainy(), wet)
        branches.append(multi("AND", revealing(), frost_resist("<", 50), multi("OR", dry, in_rain) if dry else in_rain))
    if t := tier_at_least(4 + warmth):
        branches.append(multi("AND", revealing(), t))
        branches.append(multi("AND", frost_resist("<", 50), t))
    if t := tier_at_least(5 + warmth):
        branches.append(t)
    return multi("OR", *branches)


def worn(keyword, negated=False):  # keywords the optional Warm Clothing KID file adds (created at runtime by KID)
    return cond("IsWornHasKeyword", negated, Keyword={"editorID": keyword})


player_branch = multi("AND",
    is_player(),
    exposure_level(">=", 3),  # Very Cold or worse
)

# NPCs: Frostfall only tracks the player, so their cold is estimated from the same air, outdoors, while the player
# is at least Chilly (the party feels the cold together; matches the prompt's cap). Revealing clothing (A.N.D.)
# shivers sooner; 50+ frost resistance shifts everyone one band colder.
npc_branch = multi("AND",
    is_player(negated=True),
    cond("IsChild", negated=True),
    # Vampires and the undead feel no cold (the DLL and prompt make this switchable; OAR can't read settings).
    cond("HasKeyword", negated=True, Keyword={"form": form("Skyrim.esm", "A82BB")}),   # Vampire
    cond("HasKeyword", negated=True, Keyword={"form": form("Skyrim.esm", "13796")}),   # ActorTypeUndead
    # Vampires without the keyword: the vampire factions, and Serana and Valerica (plain Nords in the records).
    cond("IsInFaction", negated=True, Faction=form("Skyrim.esm", "27242")),             # VampireFaction
    cond("IsInFaction", negated=True, Faction=form("Dawnguard.esm", "3376")),           # DLC1VampireFaction
    cond("IsActorBase", negated=True, **{"Actor base": form("Dawnguard.esm", "2B6C")}),  # Serana
    cond("IsActorBase", negated=True, **{"Actor base": form("Dawnguard.esm", "3B8B")}),  # Valerica
    cond("IsInInterior", negated=True),
    exposure_level(">=", 2),
    # Warm clothing (FFA_WarmClothing / FFA_VeryWarmClothing) holds the cold off by one or two tiers.
    multi("OR",
        multi("AND", worn("FFA_WarmClothing", True), worn("FFA_VeryWarmClothing", True), npc_cold(0)),
        multi("AND", worn("FFA_WarmClothing"), worn("FFA_VeryWarmClothing", True), npc_cold(1)),
        multi("AND", worn("FFA_VeryWarmClothing"), npc_cold(2)),
    ),
)

submod = {
    "name": "Cold Shiver",
    "description": (
        "Shivering idle and walk while cold. The player shivers from Frostfall's Very Cold on; NPCs outdoors shiver "
        "while the player is at least Chilly and the air is cold enough for what they wear: revealing clothing "
        "(A.N.D.) below 1 (below 6 in rain), anyone below -9, and 50+ frost resistance one band colder. Clothing tagged as warm "
        "(FFA_WarmClothing, FFA_VeryWarmClothing) holds the cold off one or two bands. Vampires and the undead never shiver. "
        "Animations: (DMC) Shiver Alpha by distar66, GPL v3."
    ),
    "priority": PRIORITY,
    "interruptible": True,
    "conditions": [
        # FrostfallRunning: 2 = running. The ESL-compacted Frostfall.esp (2026 edition) renumbers it to A9A; OAR treats
        # a condition whose form doesn't exist as false, so either edition passes.
        multi("OR", global_cmp("Frostfall.esp", "6DCFB", "==", 2), global_cmp("Frostfall.esp", "A9A", "==", 2)),
        cond("IsInCombat", negated=True),
        multi("OR", player_branch, npc_branch),
    ],
}

mod = {
    "name": "Frostfall Awareness",
    "author": "nosimo",
    "description": "Cold animations driven by Frostfall. Animations from (DMC) Shiver Alpha by distar66 (GPL v3).",
}

if OAR.exists():
    shutil.rmtree(OAR)
count = 0
for gender in ("female", "male"):
    (SUB / gender).mkdir(parents=True, exist_ok=True)
    for hkx in sorted((SRC / gender).glob("*.hkx")):
        shutil.copy2(hkx, SUB / gender / hkx.name.lower())
        count += 1
(OAR / "config.json").write_text(json.dumps(mod, indent=4) + "\n", encoding="utf-8")
(SUB / "config.json").write_text(json.dumps(submod, indent=4) + "\n", encoding="utf-8")
print(f"{count} clips, priority {PRIORITY}")
