# Anti-Golem Illager (AGI) — NeoForge 1.21.1

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

> "I've completely solved JEPA. I will open source it later."

A purely satirical Minecraft mod, because every good joke deserves an acronym.
This is the NeoForge **1.21.1** port of the Forge **1.20.1**, version **1.0.0**
release. Port version: **1.2.1**.

This `neoforge-1.21.1` branch contains the NeoForge 1.21.1 port. The Forge
1.20.1 version remains on the repository's `main` branch.

## What is it

The Anti-Golem Illager is a pillager-derived ranged unit with an extremely bad
temper around golems of all sizes, a fragile body, and an unspoken grudge
against its main quarry.

| Trait | Value |
|---|---|
| Health | **3** (1.5 hearts) |
| Ward | **3 charges**; each direct hit that would deal damage spends one |
| Draw | **40 ticks (2 seconds)** per shot |
| Arrow base damage | **2**, plus whatever air stack is currently banked |
| Airborne state | Applies **Slow Falling** while in free air, plus a custom windfall descent cap of **0.05 blocks/tick** |
| Air stack | Every shot fired in the air adds **+2** to the stack carried by following arrows; landing keeps the stack |
| Clearing the stack | Only a shot released from the ground clears it (after that shot has used the banked value) |
| Not windborne | Riding any entity (even an airborne/NoGravity one), being in water/lava, or standing on the ground |
| Hitbox | **0.6 × 1.0** blocks (one block tall) |
| Typical range | 18 blocks (targeting radius 24) |

The ward is deliberately a hit-count ward with some extra conditionals:

- It only spends a charge on a hit with a direct entity (melee, arrows, thrown
  things) and only if that hit would still deal more than zero health damage
  after armour, enchantments, resistance and absorption. A zero-damage
  snowball cannot scratch the paint, let alone a charge.
- Fire ticks, poison ticks, starvation and other ambient damage have no direct
  entity, so they are not warded at all.
- The ward is damage-only. It has no knockback resistance, knockback
  cancellation or attacker exceptions: every hit that connects keeps its
  ordinary vanilla knockback, shielded or not. A snowball can therefore shove
  the archer, but it still cannot spend a charge.
- The blow that spends the last charge is still zeroed for damage; the
  following hit is normal.
- Void damage and sources that bypass invulnerability ignore the ward.
- No infighting: every `Raider` (other Anti-Golem Illagers, pillagers,
  vindicators, evokers, illusioners, witches, ravagers and modded raiders) is
  an ally. Target goals and `HurtByTargetGoal` ignore raiders, and damage in
  either direction between these archers and any raider is cancelled before
  the ward is even consulted. Vanilla raider-vs-raider behavior is left alone.

The texture has four states: dull steel at zero charges, then one, two and
three progressively brighter cyan sigils on the forehead, chest and bracers.

While genuinely windborne, the archer renders two low, counter-rotating wind
rings under its feet using a copy of the 1.21.1 Breeze wind sheet
(`breeze_wind.png`). Vanilla Slow Falling ignores amplifier level, so the
stronger fall is the custom terminal-speed cap rather than a higher potion
level.

## Target priority

The main quarry is recognized purely from its build; its type name is absent
from the shipped JAR:

- A non-monster, non-raider, non-player, non-villager with 60–250 max health,
  at least 1.2 blocks of width, at least 2.4 blocks of height and at least 7
  attack damage is the primary target.
- Explicit grudge list: snow golems (`SnowGolem`) and anything whose registry
  path is a copper golem (`copper_golem`, `/copper_golem` or `_copper_golem`).
  This covers the common `friendsandfoes:copper_golem` backport id and future
  namespaced variants. These are targeted before players and villagers, but
  after the primary quarry.
- Priority order: primary quarry → snow/copper golems → whoever hurt it
  (non-raiders only) → players → villagers.

## Spawning

- Creative tab **Spawn Eggs** → **Anti-Golem Illager Spawn Egg**
- `/summon agi:anti_golem_illager`
- It uses pillager ambient/hurt/death sounds and vanilla arrow sounds.
- Its bow is not a drop; it has a 0 drop chance. The rest is the normal
  SpawnEgg/`/summon` experience.
- It is a member of the `minecraft:raiders` entity type tag. In addition to
  raid integration, this makes bells highlight it as a raider.

### Pillager outposts

The archer is registered as an additional monster spawn in natural
`minecraft:pillager_outpost` structures through NeoForge's data-driven
`neoforge:add_spawns` structure modifier. Its entry has weight 1, min 1 and
max 1 alongside vanilla's weight-1 pillager entry, so outpost monster spawns
split roughly evenly between the two. It appears only inside outposts, through
normal monster spawning conditions; it is not added to any biome's spawn list.

### Raid waves

The archer is registered as a new extensible `Raid.RaiderType` entry, so it is
part of normal raid groups and raid bookkeeping (raid id, wave number, boss bar
counts, total raid health). It is added starting with **wave 5**:

| Difficulty | Wave 5 | Wave 6 | Wave 7 |
|---|---|---|---|
| Easy (3 groups) | — | — | — |
| Normal (5 groups) | 1 | — | — |
| Hard (7 groups) | 1 | 1 | 2 |

Waves 1–4 never contain it. The ominous bonus wave (raid omen level above 1)
reuses the count for the final normal wave. There is no pillager-patrol
integration, and it still does not appear in generic biome spawning.

## Advancements

- **Monster Hunter** (`minecraft:adventure/kill_a_mob`) includes an AGI
  criterion, so a player kill of an AGI can unlock it. The mod supplies a
  modified copy of the vanilla 1.21.1 advancement with the original 36
  hostile-mob criteria plus AGI, all in the same "any one" requirement group.
  This is a whole-file override at
  `data/minecraft/advancement/adventure/kill_a_mob.json`; another mod that
  replaces the same file will conflict, since advancement JSON does not merge.
- **Monsters Hunted / 资深怪物猎人** (`minecraft:adventure/kill_all_mobs`) is
  deliberately **not** modified. AGI is not required to complete it.
- The mod adds its own advancement, **AGI Era / AGI 时代** (`agi:agi_era`):
  "Kill an Anti-Golem Illager" / "击杀一只反魔像灾厄村民". It is a child of
  Monster Hunter, so it appears inside the existing Adventure tab; it is not a
  new root advancement and no dedicated tab is created. Its icon is the AGI
  spawn egg, and its trigger is the normal direct player-kill trigger.

## Build

Requirements: **JDK 21**, Gradle **9.2.1** (wrapper included), ModDevGradle
**2.0.144**, NeoForge **21.1.268** for Minecraft **1.21.1**.

```powershell
.\gradlew.bat clean build
```

Product: `build/libs/agi-1.2.1.jar`.

Two build-environment notes are baked into `build.gradle`:

- `maven.neoforged.net` was unreachable from the build network, so the
  repositories are cleared and replaced with the official ForgeCDN mirrors
  (`neoforged.forgecdn.net`) and the normal Mojang/Maven Central endpoints.
- With NFRT 2.0.24, the default JDK compiler kept failing while recompiling
  Minecraft's own sources with a null diagnostic at
  `net.minecraft.world.ticks.package-info`. The same build succeeds with
  NFRT's bundled Eclipse compiler, so `neoFormRuntime.useEclipseCompiler` is
  enabled. This affects only the Minecraft recompilation step; mod sources are
  still compiled by the normal Gradle Java compile task.

## Tests

Local behaviour tests live in
[`tools/rcon_smoke_test.py`](tools/rcon_smoke_test.py). They talk to a
force-loaded stone arena on a dev server with RCON enabled and assert the
health, ward, knockback, windfall, air-stack, targeting, no-infighting, riding,
and absorption behaviour. **All 66 checks passed** with the 1.2.1 final jar
loaded as the only AGI mod.

The advancement integration was verified with the final jar as well: after
revoking all of the test player's advancement progress, an AGI killed by that
player unlocked **Monster Hunter** using only the new AGI criterion and
unlocked **AGI Era**; **Monsters Hunted** was not involved. The saved player
progress is in
[`docs/verification-advancements-player-1.2.1.json`](docs/verification-advancements-player-1.2.1.json).

Natural spawn integration is checked by
[`tools/natural_spawn_test.py`](tools/natural_spawn_test.py): it locates a real
plains village and a real pillager outpost with `/locate`, starts a hard raid,
and confirms the AGI counts per wave, then teleports to the outpost, clears
all AGIs, re-enables monster spawning and waits for a natural AGI with
`neoforge:spawn_type = NATURAL`. All checks passed on the 1.2.0 jar-loaded
server; the spawn code and data are unchanged in 1.2.1. This test requires a
connected player and a world with structures; the normal behavior suite
requires no player online. The behavior suite also clears all non-player
entities globally, including villagers, so run the natural-spawn test before
it or use a separate world. See
[`docs/verification.md`](docs/verification.md) for the results, the full RCON
logs, and the client screenshot.

To set up a server for the harnesses, put `eula=true` in `run/eula.txt`, start
`gradlew runServer` once, then set these keys in `run/server.properties` and
restart:

```properties
enable-rcon=true
rcon.password=agitest
rcon.port=25575
spawn-monsters=true
spawn-animals=true
spawn-npcs=true
generate-structures=true
```

`generate-structures=true` and `spawn-monsters=true` are required for the
natural-spawn checks (and a player must be connected for that script). The
66-check behavior suite force-loads its own chunks and builds its own arena;
run it with no players connected.

## Client check

The 1.21.1 dev client was launched against the dev server and connected to a
test arena containing the four ward textures and a floating, NoGravity
windborne archer. No renderer or missing-texture exceptions were logged. The
captured screenshot is
[`docs/verification-client-1.21.1.png`](docs/verification-client-1.21.1.png).
That screenshot was captured during the 1.1.0 port; the renderer is unchanged
in 1.2.1. A 1.21.1 dev client was also connected for the 1.2.0 raid/outpost
checks and the 1.2.1 advancement check, and logged no renderer, shader or
missing-texture errors. In the advancement check the client log showed both
`[AGI Era]` and `[Monster Hunter]` unlocking.

## Project layout

- `src/main/java/dev/agi/entity` — the archer, prey classifier and longbow goal
- `src/main/java/dev/agi/event` — ward/damage/ally logic, attributes, spawn
  placement and creative-tab entry
- `src/main/java/dev/agi/client` — illager renderer, one-block model scaling,
  shield-state texture selection and the Breeze-style wind-ring layer
- `src/main/java/dev/agi/registry` — NeoForge deferred entity and item
  registries
- `src/main/resources/assets/agi` — the four ward-state textures, the Breeze
  wind sheet and translation files
- `src/main/resources/META-INF/enumextensions.json` — FML enum extension that
  adds the raid type
- `src/main/resources/data/agi/neoforge/structure_modifier` — the pillager
  outpost spawn modifier
- `src/main/resources/data/agi/advancement/agi_era.json` — the AGI Era child
  advancement in the Adventure tab
- `src/main/resources/data/minecraft/advancement/adventure/kill_a_mob.json` —
  the AGI-criterion override of Monster Hunter
- `src/main/resources/data/minecraft/tags/entity_type/raiders.json` — adds the
  archer to the vanilla raiders entity tag
- `tools/` — reproducible texture generation, the RCON behavior harness and the
  natural-spawn integration harness
- `docs/` — verification notes, test logs and client screenshot
- The original Forge 1.20.1 project is on the repository's `main` branch.

## License

Original AGI code is licensed under the [MIT + NO CLAUDE License
(MITNC-1.0)](https://github.com/the-shop/mitnc/blob/main/LICENSE); see
[`LICENSE`](LICENSE). This is a source-available license, not an OSI-approved
open-source license. The license excludes Anthropic, PBC and its affiliates as
defined in Section 2.

The Mojang-derived texture and advancement data noted below are not relicensed
by MITNC.

## Credits / legal

The texture generator starts from the vanilla 64×64 pillager UV layout and
remaps/overlays it; it does not reuse any code. The wind rings reuse Mojang's
1.21.1
`textures/entity/breeze/breeze_wind.png`; the copy is bundled under this mod's
namespace. The Monster Hunter advancement override is a modified copy of the
vanilla 1.21.1 advancement data with the original criteria retained. "Anti-Golem Illager" is not affiliated with anyone who has fully
solved JEPA.
