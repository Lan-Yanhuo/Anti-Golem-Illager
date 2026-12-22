#!/usr/bin/env python3
"""RCON regression tests for the Anti-Golem Illager (NeoForge 1.21.1 port).

Run against a local NeoForge 1.21.1 dev server with RCON enabled.  The harness
force-loads its own chunks, builds its own arena and drives vanilla commands;
it does not change the mod.

Run this suite with no players connected.  The arena is deliberately far from
the world spawn, so command-summoned mobs would despawn immediately when the
only player is elsewhere.  For checks that specifically need a connected
player (raid waves and natural outpost spawns), use natural_spawn_test.py.
"""
from __future__ import annotations

import re
import socket
import struct
import sys
import time

HOST = "127.0.0.1"
PORT = 25575
PASSWORD = "agitest"

NUMBER_RE = re.compile(r"(-?\d+(?:\.\d+)?)[fd]?")
VECTOR_RE = re.compile(
    r"\[\s*(-?[\d.eE+-]+)[fd]?,\s*(-?[\d.eE+-]+)[fd]?,\s*(-?[\d.eE+-]+)[fd]?\s*\]"
)


class RconError(RuntimeError):
    pass


class Rcon:
    def __init__(self, host: str = HOST, port: int = PORT, password: str = PASSWORD, timeout: float = 10.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self._id = 0
        request_id = self._send(3, password)
        while True:
            rid, _kind, _data = self._read_packet()
            if rid == -1:
                raise RconError("RCON login failed")
            if rid == request_id:
                break

    def _send(self, kind: int, payload: str) -> int:
        self._id += 1
        raw = payload.encode("utf-8") + b"\x00\x00"
        self.sock.sendall(struct.pack("<iii", len(raw) + 8, self._id, kind) + raw)
        return self._id

    def _read_packet(self) -> tuple[int, int, bytes]:
        header = b""
        while len(header) < 4:
            chunk = self.sock.recv(4 - len(header))
            if not chunk:
                raise ConnectionError("RCON socket closed")
            header += chunk
        (length,) = struct.unpack("<i", header)
        body = b""
        while len(body) < length:
            chunk = self.sock.recv(length - len(body))
            if not chunk:
                raise ConnectionError("RCON socket closed")
            body += chunk
        request_id, kind = struct.unpack("<ii", body[:8])
        return request_id, kind, body[8:-2]

    def cmd(self, command: str) -> str:
        request_id = self._send(2, command)
        collected = bytearray()
        while True:
            rid, _kind, data = self._read_packet()
            if rid != request_id:
                continue
            collected += data
            if len(data) < 4096:
                break
        return collected.decode("utf-8", "replace")

    def close(self) -> None:
        self.sock.close()


def wait_for_rcon(seconds: float = 90.0) -> Rcon:
    until = time.monotonic() + seconds
    last: Exception | None = None
    while time.monotonic() < until:
        try:
            return Rcon()
        except Exception as exc:  # the dev server may still be booting
            last = exc
            time.sleep(0.5)
    raise RconError(f"RCON not reachable: {last}")


def number_after(response: str) -> float | None:
    part = response.split("entity data:", 1)[-1].strip()
    match = NUMBER_RE.search(part)
    return float(match.group(1)) if match else None


def vector_after(response: str) -> tuple[float, float, float] | None:
    match = VECTOR_RE.search(response)
    return tuple(float(part) for part in match.groups()) if match else None


def arrow_damage(response: str) -> float | None:
    match = re.search(r"damage:\s*([0-9.]+)d", response)
    return float(match.group(1)) if match else None


def expect(name: str, condition: bool, detail: object) -> None:
    print(f"[{'PASS' if condition else 'FAIL'}] {name}: {detail}")
    if not condition:
        raise AssertionError(f"{name}: {detail}")


def main() -> None:
    rcon = wait_for_rcon()
    online = rcon.cmd("list")
    if "There are 0 of" not in online:
        rcon.close()
        raise RconError(
            "Disconnect all players before running this suite; the arena is far from "
            "spawn and command-summoned mobs would despawn. Use natural_spawn_test.py "
            "for player-dependent spawn checks."
        )
    log: list[tuple[str, str]] = []

    def run(command: str) -> str:
        response = rcon.cmd(command)
        print(f"$ {command}\n  {response.strip()}")
        log.append((command, response))
        return response

    def quiet(command: str) -> str:
        return rcon.cmd(command)

    def field(tag: str, name: str) -> str:
        return run(f"data get entity @e[tag={tag},limit=1] {name}")

    def quiet_field(tag: str, name: str) -> str:
        return quiet(f"data get entity @e[tag={tag},limit=1] {name}")

    def motion(tag: str) -> tuple[float, float, float] | None:
        return vector_after(quiet_field(tag, "Motion"))

    def wait_for_arrow(timeout: float, since: float | None = None) -> tuple[str | None, float | None]:
        started = time.monotonic()
        reference = started if since is None else since
        while time.monotonic() - started < timeout:
            answer = quiet("execute if entity @e[type=minecraft:arrow]")
            if "Test passed" in answer:
                nbt = quiet("data get entity @e[type=minecraft:arrow,limit=1]")
                return nbt, time.monotonic() - reference
            time.sleep(0.05)
        return None, None

    def wait_for_landing(tag: str, timeout: float) -> float | None:
        started = time.monotonic()
        while time.monotonic() - started < timeout:
            if number_after(quiet(f"data get entity @e[tag={tag},limit=1] OnGround")) == 1.0:
                return time.monotonic() - started
            time.sleep(0.25)
        return None

    try:
        # A clean, controlled arena high above the freshly generated flat world.
        run("gamerule doMobSpawning false")
        run("gamerule doFireTick false")
        run("gamerule doWeatherCycle false")
        run("gamerule doDaylightCycle false")
        run("gamerule mobGriefing false")
        run("time set noon")
        run("weather clear")
        run("forceload add -32 -32 64 64")
        run("kill @e[type=!minecraft:player]")
        run("fill -6 200 -6 34 200 12 minecraft:stone")
        run("fill 34 201 -6 34 204 12 minecraft:stone")
        run("fill -6 201 12 34 204 12 minecraft:stone")
        run("kill @e[type=!minecraft:player]")

        # 1. Baseline and ward: three charges, normal knockback (no resistance
        #    of any kind), and the final-charge blow is still fully warded.
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["base"],NoAI:1b,Silent:1b}')
        run('summon minecraft:armor_stand 2 201 0 {Tags:["punch"],NoAI:1b,Invulnerable:1b}')
        time.sleep(0.3)

        attribute = run("attribute @e[tag=base,limit=1] minecraft:generic.max_health get")
        expect("max health is 3", number_after(attribute) == 3.0, attribute)
        expect("starts at 3 health", number_after(field("base", "Health")) == 3.0, "health")
        expect("starts with a three-hit ward", number_after(field("base", "ShieldCharges")) == 3.0, "charges")
        expect("air bonus starts at zero", number_after(field("base", "NextArrowBonus")) == 0.0, "bonus")

        run("damage @e[tag=base,limit=1] 5 minecraft:mob_attack by @e[tag=punch,limit=1]")
        first_motion = motion("base")
        expect("a warded hit is not knockback-immune",
               first_motion is not None and max(abs(value) for value in first_motion) > 0.1,
               first_motion)
        time.sleep(1.1)
        expect("first hit absorbed", number_after(field("base", "Health")) == 3.0, "health")
        expect("two charges remain", number_after(field("base", "ShieldCharges")) == 2.0, "charges")

        run("damage @e[tag=base,limit=1] 5 minecraft:mob_attack by @e[tag=punch,limit=1]")
        second_motion = motion("base")
        expect("the second warded hit also has ordinary knockback",
               second_motion is not None and max(abs(value) for value in second_motion) > 0.1,
               second_motion)
        time.sleep(1.1)
        expect("second hit absorbed", number_after(field("base", "Health")) == 3.0, "health")
        expect("one charge remains", number_after(field("base", "ShieldCharges")) == 1.0, "charges")

        run("damage @e[tag=base,limit=1] 5 minecraft:mob_attack by @e[tag=punch,limit=1]")
        third_motion = motion("base")
        expect("the last-charge blow is still warded for damage (no health lost yet)",
               number_after(field("base", "Health")) == 3.0, "health")
        expect("the last charge is spent", number_after(field("base", "ShieldCharges")) == 0.0, "charges")
        expect("the last-charge blow keeps its ordinary knockback too",
               third_motion is not None and max(abs(value) for value in third_motion) > 0.1, third_motion)

        time.sleep(1.1)
        run("damage @e[tag=base,limit=1] 1 minecraft:mob_attack by @e[tag=punch,limit=1]")
        time.sleep(1.1)
        expect("the next unwarded hit lands", number_after(field("base", "Health")) == 2.0, "health")

        # 2. A hit that deals zero final damage must not spend a charge.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["zero_damage"],NoAI:1b,Silent:1b}')
        run('summon minecraft:armor_stand 2 201 0 {Tags:["punch"],NoAI:1b,Invulnerable:1b}')
        run("effect give @e[tag=zero_damage,limit=1] minecraft:resistance 60 4")
        time.sleep(0.2)
        run("damage @e[tag=zero_damage,limit=1] 5 minecraft:mob_attack by @e[tag=punch,limit=1]")
        time.sleep(0.3)
        expect("zero final damage does not consume a charge",
               number_after(field("zero_damage", "ShieldCharges")) == 3.0, "charges")
        expect("zero final damage does not hurt",
               number_after(field("zero_damage", "Health")) == 3.0, "health")

        run("effect clear @e[tag=zero_damage,limit=1] minecraft:resistance")
        time.sleep(1.1)
        run("damage @e[tag=zero_damage,limit=1] 5 minecraft:mob_attack by @e[tag=punch,limit=1]")
        time.sleep(0.3)
        expect("the same hit consumes a charge once it can deal damage",
               number_after(field("zero_damage", "ShieldCharges")) == 2.0, "charges")

        # 2b. Absorbed damage is still "zero final damage" for the ward.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["absorbed"],NoAI:1b,Silent:1b}')
        run('summon minecraft:armor_stand 2 201 0 {Tags:["punch"],NoAI:1b,Invulnerable:1b}')
        run('data merge entity @e[tag=absorbed,limit=1] {AbsorptionAmount:5.0f}')
        run("damage @e[tag=absorbed,limit=1] 5 minecraft:mob_attack by @e[tag=punch,limit=1]")
        time.sleep(1.1)
        expect("a hit fully absorbed by the target does not consume a charge",
               number_after(field("absorbed", "ShieldCharges")) == 3.0, "charges")
        expect("a fully absorbed hit does not hurt the archer",
               number_after(field("absorbed", "Health")) == 3.0, "health")
        run("damage @e[tag=absorbed,limit=1] 6 minecraft:mob_attack by @e[tag=punch,limit=1]")
        time.sleep(0.3)
        expect("a hit that would reach health through absorption consumes a charge",
               number_after(field("absorbed", "ShieldCharges")) == 2.0, "charges")

        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["ambient"],NoAI:1b,Silent:1b}')
        run("damage @e[tag=ambient,limit=1] 1 minecraft:generic")
        time.sleep(1.1)
        expect("ambient damage ignores the ward", number_after(field("ambient", "ShieldCharges")) == 3.0, "charges")
        expect("ambient damage still hurts", number_after(field("ambient", "Health")) == 2.0, "health")

        # 3. Actual snowball hits from a snow golem must not break the ward.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["snow_dummy"],NoAI:1b,Silent:1b}')
        run('summon minecraft:snow_golem 5 201 0 {Tags:["snow_source"],PersistenceRequired:1b}')
        saw_snowball = False
        started = time.monotonic()
        while time.monotonic() - started < 6.0:
            if "Test passed" in quiet("execute if entity @e[type=minecraft:snowball]"):
                saw_snowball = True
                break
            time.sleep(0.05)
        time.sleep(0.5)
        expect("a snow golem actually throws snowballs at the archer", saw_snowball, "snowball observed")
        expect("snowballs do not spend a ward charge",
               number_after(field("snow_dummy", "ShieldCharges")) == 3.0, "charges")
        expect("snowballs do not hurt through the ward",
               number_after(field("snow_dummy", "Health")) == 3.0, "health")

        # 3b. Real-quarry launch: the ward no longer touches knockback at all,
        #     so the saturating slam plus the normal hit knockback both pass.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["slam"],NoAI:1b,Silent:1b}')
        run('summon minecraft:iron_golem 3 201 0 {Tags:["slammer"],Silent:1b,PersistenceRequired:1b}')
        slam_states: dict[int, tuple[tuple[float, float, float] | None, float | None]] = {}
        last_charges = 3
        deadline = time.monotonic() + 18.0
        while time.monotonic() < deadline:
            charges_now = number_after(quiet_field("slam", "ShieldCharges"))
            if charges_now is not None and charges_now < last_charges:
                slam_motion = vector_after(quiet_field("slam", "Motion"))
                slam_health = number_after(quiet_field("slam", "Health"))
                slam_states[int(charges_now)] = (slam_motion, slam_health)
                last_charges = charges_now
                if charges_now <= 0:
                    break
            time.sleep(0.05)
        expect("the live quarry lands three warded hits",
               all(key in slam_states for key in (2, 1, 0)), slam_states)
        for remaining_after_hit in (2, 1, 0):
            slam_motion, slam_health = slam_states[remaining_after_hit]
            expect(f"remaining charges {remaining_after_hit}: the real quarry's direct slam launches normally",
                   slam_motion is not None and slam_motion[1] > 0.1, slam_motion)
            expect(f"remaining charges {remaining_after_hit}: that blow was still fully warded for damage",
                   slam_health == 3.0, slam_health)

        # 3c. Expected-launch test on the ground: a live archer (bow removed so
        #     it does not simply shoot the golem first) takes a real golem hit
        #     while its ward still has charges. With no knockback resistance,
        #     the quarry's normal hit knockback plus its direct upward slam must
        #     both pass, roughly doubling the old 0.4 vertical launch.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["full_slam"],Silent:1b,PersistenceRequired:1b}')
        run('summon minecraft:iron_golem 3 201 0 {Tags:["full_slammer"],Silent:1b,PersistenceRequired:1b}')
        run("item replace entity @e[tag=full_slam,limit=1] weapon.mainhand with minecraft:air")
        time.sleep(0.3)
        full_motion = None
        full_health = None
        full_charges = None
        deadline = time.monotonic() + 18.0
        while time.monotonic() < deadline:
            charges_now = number_after(quiet_field("full_slam", "ShieldCharges"))
            if charges_now is not None and charges_now < 3:
                full_motion = vector_after(quiet_field("full_slam", "Motion"))
                full_health = number_after(quiet_field("full_slam", "Health"))
                full_charges = charges_now
                break
            time.sleep(0.05)
        expect("the on-ground archer is struck while the ward still has 2 charges",
               full_charges == 2.0, str(full_charges))
        expect("the real quarry's complete hit knockback launches it hard",
               full_motion is not None and full_motion[1] > 0.55
                       and (full_motion[0] ** 2 + full_motion[2] ** 2) ** 0.5 > 0.1,
               full_motion)
        expect("that larger launch is still fully warded for damage", full_health == 3.0, str(full_health))

        # 4. Air shots stack with the reduced 2-second draw; landing preserves
        #    the stack; only a ground-released arrow spends-and-clears it.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 204 0 {Tags:["air"],NoGravity:1b,Silent:1b}')
        run('summon minecraft:iron_golem 18 204 0 {Tags:["air_target"],NoAI:1b,NoGravity:1b,Silent:1b,PersistenceRequired:1b}')
        combat_start = time.monotonic()
        time.sleep(0.6)

        effects = field("air", "active_effects")
        effects_value = effects.split("entity data:", 1)[-1].strip()
        expect("Slow Falling is active while airborne",
               "minecraft:slow_falling" in effects_value, effects)
        expect("air bonus starts at zero", number_after(field("air", "NextArrowBonus")) == 0.0, "bonus")

        first_arrow, elapsed = wait_for_arrow(4.5, combat_start)
        expect("first shot is drawn in about two seconds", elapsed is not None and 1.6 <= elapsed <= 3.5,
               f"after {elapsed}")
        expect("first air shot uses base damage 2", first_arrow is not None and arrow_damage(first_arrow) == 2.0,
               arrow_damage(first_arrow))
        time.sleep(0.35)
        expect("first air shot starts the stack at +2", number_after(field("air", "NextArrowBonus")) == 2.0, "bonus")

        run("kill @e[type=minecraft:arrow]")
        second_arrow, _ = wait_for_arrow(4.0)
        expect("second air shot exists", second_arrow is not None, arrow_damage(second_arrow))
        expect("second air shot uses base damage 4", arrow_damage(second_arrow) == 4.0, arrow_damage(second_arrow))
        time.sleep(0.35)
        expect("second air shot stacks the bonus to +4",
               number_after(field("air", "NextArrowBonus")) == 4.0, "bonus")
        expect("the air shots find the bulk target",
               (number_after(field("air_target", "Health")) or 100.0) < 100.0,
               number_after(field("air_target", "Health")))

        # Remove the target before a third air shot can happen, then let the
        # archer fall. Killing the target stops its current draw, so the banked
        # +4 survives the descent untouched.
        run("kill @e[type=minecraft:arrow]")
        run("kill @e[tag=air_target]")
        run('data merge entity @e[tag=air,limit=1] {NoGravity:0b}')
        landed_after = wait_for_landing("air", 20.0)
        expect("lands after gravity returns", landed_after is not None, f"after {landed_after}s")
        expect("custom windfall is much slower than vanilla Slow Falling",
               landed_after is not None and landed_after > 2.4, f"fall took {landed_after}s")
        expect("landing preserves the +4 stack (it is not spent on touchdown)",
               number_after(field("air", "NextArrowBonus")) == 4.0, "bonus")

        run('summon minecraft:iron_golem 12 201 0 {Tags:["ground_target"],NoAI:1b,Silent:1b,PersistenceRequired:1b}')
        run("kill @e[type=minecraft:arrow]")
        ground_arrow, _ = wait_for_arrow(5.0)
        expect("the first ground-released arrow exists", ground_arrow is not None, arrow_damage(ground_arrow))
        expect("the ground shot carries the banked +4 (base damage 6)",
               arrow_damage(ground_arrow) == 6.0, arrow_damage(ground_arrow))
        time.sleep(0.35)
        expect("only after a ground-released arrow is the stack cleared",
               number_after(field("air", "NextArrowBonus")) == 0.0, "bonus")

        run("kill @e[type=minecraft:arrow]")
        clean_ground_arrow, _ = wait_for_arrow(4.0)
        expect("the next ground shot is back to base damage 2",
               arrow_damage(clean_ground_arrow) == 2.0, arrow_damage(clean_ground_arrow))
        time.sleep(0.35)
        expect("a clean ground shot leaves the bonus at zero",
               number_after(field("air", "NextArrowBonus")) == 0.0, "bonus")

        # 5. Primary quarry still outranks a much closer ordinary target.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["hunter"],Silent:1b}')
        run('summon minecraft:villager 3 201 3 {Tags:["near_villager"],NoAI:1b,Silent:1b,PersistenceRequired:1b}')
        run('summon minecraft:iron_golem 14 201 0 {Tags:["bulk"],NoAI:1b,Silent:1b,PersistenceRequired:1b}')
        golem_start = number_after(field("bulk", "Health"))
        time.sleep(7.0)
        golem_now = number_after(field("bulk", "Health"))
        villager_now = number_after(field("near_villager", "Health"))
        expect("bulk quarry is shot first",
               golem_start is not None and golem_now is not None and golem_now < golem_start,
               f"bulk {golem_start} -> {golem_now}")
        expect("a nearby villager is left alone while the bulk quarry is in reach",
               villager_now == 20.0, str(villager_now))

        # 6. Snow golems are on the default grudge list and outrank a nearby villager.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["snow_hunter"],Silent:1b}')
        run('summon minecraft:villager 3 201 3 {Tags:["snow_villager"],NoAI:1b,Silent:1b,PersistenceRequired:1b}')
        run('summon minecraft:snow_golem 9 201 0 {Tags:["snow_target"],PersistenceRequired:1b}')
        run("attribute @e[tag=snow_target,limit=1] minecraft:generic.max_health base set 100")
        run('data merge entity @e[tag=snow_target,limit=1] {Health:100f}')
        time.sleep(7.0)
        snow_now = number_after(field("snow_target", "Health"))
        expect("a snow golem is attacked before a closer villager",
               snow_now is not None and snow_now < 100.0, str(snow_now))
        expect("that villager is still untouched",
               number_after(field("snow_villager", "Health")) == 20.0, "villager health")
        expect("snowballs from it still have not broken the ward",
               number_after(field("snow_hunter", "ShieldCharges")) == 3.0, "hunter charges")

        # 7. Sitting in/on an off-ground mount is not "windborne": no Slow
        #    Falling, no air stack. The archer should still be able to shoot.
        run("kill @e[type=!minecraft:player]")
        run('summon minecraft:minecart 0 204 0 {Tags:["ride_mount"],NoGravity:1b}')
        run('summon agi:anti_golem_illager 0 204 0 {Tags:["rider"],NoGravity:1b,Silent:1b}')
        mount_result = run("ride @e[tag=rider,limit=1] mount @e[tag=ride_mount,limit=1]")
        passengers = field("ride_mount", "Passengers")
        expect("the archer is actually riding the off-ground mount",
               "agi:anti_golem_illager" in passengers, passengers)
        run('summon minecraft:villager 6 204 0 {Tags:["ride_target"],NoAI:1b,NoGravity:1b,Silent:1b,PersistenceRequired:1b}')
        run("effect clear @e[tag=rider,limit=1] minecraft:slow_falling")
        time.sleep(0.7)

        ride_effects = field("rider", "active_effects")
        ride_effects_value = ride_effects.split("entity data:", 1)[-1].strip()
        expect("riding an off-ground mount does not apply Slow Falling",
               "minecraft:slow_falling" not in ride_effects_value, ride_effects)

        ride_arrow, _ = wait_for_arrow(6.5)
        expect("a mounted archer can still release an arrow", ride_arrow is not None, arrow_damage(ride_arrow))
        time.sleep(0.35)
        expect("a shot released while mounted does not add to the air stack",
               number_after(field("rider", "NextArrowBonus")) == 0.0, "bonus")

        # 8. No infighting: raiders are allies of this mob and of each other's
        #    illager kin. Damage going either way (including arrow-shaped
        #    sources) must be cancelled before the ward is even consulted.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["ally_a"],NoAI:1b,Silent:1b}')
        run('summon agi:anti_golem_illager 2 201 0 {Tags:["ally_b"],NoAI:1b,Silent:1b}')
        run('summon minecraft:pillager 4 201 0 {Tags:["vanilla_raider"],NoAI:1b,Silent:1b,PersistenceRequired:1b}')
        run("damage @e[tag=ally_a,limit=1] 2 minecraft:mob_attack by @e[tag=ally_b,limit=1]")
        run("damage @e[tag=ally_a,limit=1] 2 minecraft:mob_attack by @e[tag=vanilla_raider,limit=1]")
        run("damage @e[tag=ally_a,limit=1] 2 minecraft:arrow by @e[tag=vanilla_raider,limit=1]")
        run("damage @e[tag=vanilla_raider,limit=1] 2 minecraft:arrow by @e[tag=ally_b,limit=1]")
        time.sleep(0.3)
        expect("an Anti-Golem Illager does not hurt another one",
               number_after(field("ally_a", "Health")) == 3.0
                       and number_after(field("ally_a", "ShieldCharges")) == 3.0,
               "ally_a")
        expect("a vanilla raider's melee and arrow damage cannot hurt an Anti-Golem Illager",
               number_after(field("ally_a", "Health")) == 3.0
                       and number_after(field("ally_a", "ShieldCharges")) == 3.0,
               "ally_a")
        expect("an Anti-Golem Illager's arrow cannot hurt a vanilla raider",
               number_after(field("vanilla_raider", "Health")) == 24.0, "pillager health")

        # 8b. Same setup with live AI: raiders left with no shared enemy must
        #     not spontaneously start a raid-civil-war.
        run("kill @e[type=!minecraft:player]")
        run('summon agi:anti_golem_illager 0 201 0 {Tags:["live_ally_a"],Silent:1b,PersistenceRequired:1b}')
        run('summon agi:anti_golem_illager 2 201 0 {Tags:["live_ally_b"],Silent:1b,PersistenceRequired:1b}')
        run('summon minecraft:pillager 4 201 0 {Tags:["live_vanilla"],Silent:1b,PersistenceRequired:1b}')
        time.sleep(3.5)
        expect("two live Anti-Golem Illagers do not come to blows",
               number_after(field("live_ally_a", "Health")) == 3.0
                       and number_after(field("live_ally_a", "ShieldCharges")) == 3.0
                       and number_after(field("live_ally_b", "Health")) == 3.0
                       and number_after(field("live_ally_b", "ShieldCharges")) == 3.0,
               "live AGI pair unchanged")
        expect("a live vanilla pillager and live Anti-Golem Illagers leave each other alone",
               number_after(field("live_vanilla", "Health")) == 24.0,
               "live pillager health")

        print("\nALL REGRESSION CHECKS PASSED")
    finally:
        rcon.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # CLI harness
        print(f"\nTEST ABORTED: {exc}", file=sys.stderr)
        raise
