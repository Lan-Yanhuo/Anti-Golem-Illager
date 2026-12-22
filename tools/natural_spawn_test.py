#!/usr/bin/env python3
"""Integration checks for the AGI's natural raid and outpost spawns.

This test is deliberately separate from ``rcon_smoke_test.py``: starting a
raid and observing natural outpost spawns both require a connected player.

Prerequisites
-------------
* A dev server (or a server running the mod) with RCON enabled, the same
  settings as ``rcon_smoke_test.py`` (password/socket defaults).
* ``generate-structures=true`` and ``spawn-monsters=true`` in
  ``server.properties``.  ``spawn-monsters`` is a server property, not a
  gamerule; setting ``doMobSpawning`` alone cannot re-enable it.
* A connected player with a name matching the player argument.  The default
  player name is ``Dev``.  The server owner/RCON permission is used; the player
  does not need to be an operator.
* A non-peaceful difficulty.  The script selects ``hard`` for the raid test.

Run:
    python tools/natural_spawn_test.py [raid|outpost] [player]

With no mode argument both checks run.  The world is modified: the player is
teleported, nearby entities are removed, and a raid is started and stopped.
"""
from __future__ import annotations

import re
import sys
import time

from rcon_smoke_test import Rcon, expect, wait_for_rcon

REDUCED_TICK_RATE = "200"
RAID_RAIDERS = (
    "minecraft:pillager",
    "minecraft:vindicator",
    "minecraft:evoker",
    "minecraft:witch",
    "minecraft:ravager",
)
RAID_AGI = "agi:anti_golem_illager"
LOCATE_RE = re.compile(r"is at \[(-?\d+), ~, (-?\d+)\]")
GROUPS_RE = re.compile(r"Num groups spawned: (\d+)")


def action(rcon: Rcon, command: str) -> str:
    response = rcon.cmd(command)
    print(f"$ {command}\n  {response.strip()}")
    return response


def quiet(rcon: Rcon, command: str) -> str:
    return rcon.cmd(command)


def locate(rcon: Rcon, structure: str) -> tuple[int, int]:
    answer = action(rcon, f"locate structure {structure}")
    match = LOCATE_RE.search(answer)
    if match is None:
        raise AssertionError(
            f"could not locate {structure}; generate-structures must be true: {answer!r}"
        )
    return int(match.group(1)), int(match.group(2))


def forceload_and_teleport(rcon: Rcon, player: str, x: int, z: int) -> None:
    action(rcon, f"forceload add {x - 64} {z - 64} {x + 64} {z + 64}")
    action(rcon, f"spreadplayers {x} {z} 0 1 false {player}")
    # Let the newly generated chunks and POIs load.
    time.sleep(3.0)


def kill_raid_mobs(rcon: Rcon, include_agi: bool = True) -> None:
    for entity_type in RAID_RAIDERS:
        quiet(rcon, f"kill @e[type={entity_type}]")
    if include_agi:
        quiet(rcon, f"kill @e[type={RAID_AGI}]")
    # A village's iron golems (or player-built snow golems) can kill a freshly
    # spawned 3-health AGI between waves and make the wave-count check flaky.
    for entity_type in ("minecraft:iron_golem", "minecraft:snow_golem"):
        quiet(rcon, f"kill @e[type={entity_type}]")


def agi_count(rcon: Rcon) -> int:
    answer = quiet(rcon, f"execute if entity @e[type={RAID_AGI}]")
    match = re.search(r"count: (\d+)", answer)
    return int(match.group(1)) if match else 0


def test_raid(rcon: Rcon, player: str) -> None:
    print("\n--- raid test (hard, omen level 0) ---")
    action(rcon, "gamerule doMobSpawning false")
    action(rcon, "difficulty hard")
    action(rcon, "gamerule doPatrolSpawning false")
    action(rcon, f"execute as {player} at @s run raid stop")
    x, z = locate(rcon, "minecraft:village_plains")
    forceload_and_teleport(rcon, player, x, z)

    # If this village already has a raid from a previous run, cancel it here
    # (the player has now been moved into it).
    quiet(rcon, f"execute as {player} at @s run raid stop")
    kill_raid_mobs(rcon)
    # A stopped raid can linger for a tick or two. Clearing the raiders first
    # makes the next command start a fresh raid in the village.
    for _ in range(20):
        check = quiet(rcon, f"execute as {player} at @s run raid check")
        if "Found no started raids" in check:
            break
        time.sleep(0.25)
    kill_raid_mobs(rcon)
    time.sleep(0.5)

    started = action(rcon, f"execute as {player} at @s run raid start 0")
    expect("raid was created in the natural village", "Created a raid" in started, started)

    quiet(rcon, f"tick rate {REDUCED_TICK_RATE}")
    expected_counts = {5: 1, 6: 1, 7: 2}
    observed: dict[int, int] = {}
    deadline = time.monotonic() + 90.0
    try:
        while time.monotonic() < deadline:
            check = quiet(rcon, f"execute as {player} at @s run raid check")
            match = GROUPS_RE.search(check)
            if match is None:
                time.sleep(0.1)
                continue
            groups = int(match.group(1))
            if groups > 7:
                raise AssertionError(f"unexpected raid wave > 7: {check!r}")
            if groups not in observed:
                observed[groups] = agi_count(rcon)
                print(f"wave {groups}: AGI count {observed[groups]}")
            if groups == 7:
                break
            if groups > 0:
                # Upgrade to the next wave.  The hard raid has seven groups
                # and no bonus wave at omen level 0.
                kill_raid_mobs(rcon)
            time.sleep(0.1)
        else:
            raise AssertionError(f"raid did not reach wave 7; observed {observed}")

        for wave in range(1, 5):
            expect(f"wave {wave} has no AGI", observed.get(wave) == 0, observed)
        for wave, count in expected_counts.items():
            expect(f"wave {wave} has {count} AGI", observed.get(wave) == count, observed)
        expect("final raid group is part of the raid", action(
            rcon, f"execute as {player} at @s run raid check").find("Num mobs: 0") == -1,
            "raid has living raiders")
    finally:
        quiet(rcon, f"tick rate 20")
        quiet(rcon, f"execute as {player} at @s run raid stop")
        kill_raid_mobs(rcon)


def test_outpost(rcon: Rcon, player: str) -> None:
    print("\n--- outpost test (natural pillager outpost) ---")
    action(rcon, "difficulty normal")
    action(rcon, "gamerule doMobSpawning false")
    action(rcon, "gamerule doDaylightCycle false")
    action(rcon, "gamerule doPatrolSpawning false")
    action(rcon, "time set midnight")
    action(rcon, "weather clear")
    x, z = locate(rcon, "minecraft:pillager_outpost")
    forceload_and_teleport(rcon, player, x, z)

    # Remove all AGIs (including any leaked from an earlier run) and nearby
    # mobs.  The only remaining source of a new AGI is the outpost modifier.
    action(rcon, f"kill @e[type={RAID_AGI}]")
    action(rcon, f"execute at {player} run kill @e[type=!minecraft:player,distance=..200]")
    time.sleep(1.5)
    assert agi_count(rcon) == 0, "an AGI survived cleanup before the outpost test"

    action(rcon, "gamerule doMobSpawning true")
    quiet(rcon, f"tick rate {REDUCED_TICK_RATE}")
    started = time.monotonic()
    try:
        deadline = started + 45.0
        while time.monotonic() < deadline:
            if agi_count(rcon) > 0:
                break
            time.sleep(0.3)
        else:
            raise AssertionError(
                "no AGI spawned at the natural outpost; check spawn-monsters=true "
                "and that the natural outpost loaded correctly"
            )
        elapsed = time.monotonic() - started
        print(f"natural AGI appeared after {elapsed:.2f}s")
        nbt = action(rcon, f"data get entity @e[type={RAID_AGI},limit=1] \"neoforge:spawn_type\"")
        expect("AGI came from natural spawning", "NATURAL" in nbt, nbt)
    finally:
        quiet(rcon, "tick rate 20")
        quiet(rcon, "gamerule doMobSpawning false")


def main() -> None:
    args = sys.argv[1:]
    mode = "both"
    if args and args[0] in ("raid", "outpost", "both"):
        mode = args.pop(0)
    player = args.pop(0) if args else "Dev"
    if args:
        raise SystemExit("usage: natural_spawn_test.py [raid|outpost|both] [player]")

    rcon = wait_for_rcon()
    try:
        players = rcon.cmd("list")
        if player not in players:
            raise AssertionError(f"player {player!r} is not online: {players!r}")
        if mode in ("raid", "both"):
            test_raid(rcon, player)
        if mode in ("outpost", "both"):
            test_outpost(rcon, player)
        print("\nALL NATURAL SPAWN CHECKS PASSED")
    finally:
        rcon.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # CLI harness
        print(f"\nTEST ABORTED: {exc}", file=sys.stderr)
        raise
