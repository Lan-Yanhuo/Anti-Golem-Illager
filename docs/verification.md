# Verification — 2026-12-22 (v1.2.1, NeoForge 1.21.1)

Environment: Minecraft **1.21.1**, NeoForge **21.1.268**, ModDevGradle
**2.0.144**, NFRT **2.0.24**, Gradle **9.2.1** (wrapper), Temurin JDK
**21.0.13.1+2**. NeoForge artifacts were resolved from the official
`neoforged.forgecdn.net` mirrors because `maven.neoforged.net` was unreachable.

## Build

```text
gradlew.bat build
BUILD SUCCESSFUL
```

Artifact: [`build/libs/agi-1.2.1.jar`](../build/libs/agi-1.2.1.jar)
(38,085 bytes, SHA-256
`6EAB23269235DFA322CE824A921812B0CDA464F396440D166F46C39BA8247067`).
It contains the existing v1.2.0 classes, spawn data and resources plus:

- `data/minecraft/advancement/adventure/kill_a_mob.json` — the vanilla Monster
  Hunter advancement with its original 36 hostile-mob criteria and one added
  AGI criterion; its single OR requirement group now has 37 entries.
- `data/agi/advancement/agi_era.json` — the AGI Era advancement.
- The two advancement language entries in the mod's `en_us` and `zh_cn` lang
  files.

The jar does **not** contain `kill_all_mobs.json`. The metadata expands to
version `1.2.1`. NFRT 2.0.24's default JDK recompile path still fails on this
JDK with a null diagnostic at `net.minecraft.world.ticks.package-info`;
`build.gradle` continues to use NFRT's bundled Eclipse compiler for that step.

## Advancement verification

The final 1.2.1 jar was loaded as the only AGI mod on a flat test server
(`loadedMods` empty, jar copied into `run/mods`). The server reported
`Anti-Golem Illager 1.2.1 (agi)` and loaded **1400 advancements**.

The custom advancement is a child of Monster Hunter:

```json
"parent": "minecraft:adventure/kill_a_mob"
```

It has no `background` and is not a root advancement, so it does not create an
advancement tab. The AGI Era display uses the AGI spawn egg icon. The runtime
criteria use the vanilla `minecraft:player_killed_entity` trigger with an
entity predicate for `agi:anti_golem_illager`.

With the test player connected, all progression was cleared with
`/advancement revoke Dev everything` (revoked 1400 advancements). Both
`advancements={minecraft:adventure/kill_a_mob=true}` and
`advancements={agi:agi_era=true}` selector checks then failed, confirming the
advancements were not already complete. A fresh AGI was summoned with
`NoAI:1b`, `Silent:1b` and `ShieldCharges:0`; the player then killed it with a
player-attributed attack (`execute as Dev at @s run damage ... 3
minecraft:player_attack by Dev`). The client log recorded:

```text
Dev has made the advancement [AGI Era]
Dev has made the advancement [Monster Hunter]
```

After the kill, both advancement selectors returned `Test passed, count: 1`;
the Monsters Hunted selector still returned `Test failed`. The player's saved
advancement progress is included as
[`verification-advancements-player-1.2.1.json`](verification-advancements-player-1.2.1.json):

```json
"minecraft:adventure/kill_a_mob": {
  "criteria": { "agi:anti_golem_illager": "2026-12-22 19:07:17 +0800" },
  "done": true
},
"agi:agi_era": {
  "criteria": { "killed_anti_golem_illager": "2026-12-22 19:07:17 +0800" },
  "done": true
}
```

No `minecraft:adventure/kill_all_mobs` entry exists in that saved progress, and
the jar does not override that advancement at all. Monster Hunter's saved
progress contains only the new AGI criterion, confirming the new criterion
alone satisfied it after the full progression reset.

## Jar-only behavior suite

The same final 1.2.1 jar server passed all **66** behavior checks:
[`verification-rcon-1.21.1.log`](verification-rcon-1.21.1.log). The client was
disconnected for this run; the suite requires no connected player because its
arena is far from spawn and command-summoned monsters would despawn.

The 66 checks cover health and ward values, normal knockback and full quarry
launch, zero-damage and absorption handling, ambient damage, snowball/golem
checks, draw time, windfall speed, air-stack/carry behavior, targeting
priority, mounted archer behavior, ally cancellation and live non-infighting.

## Natural spawning results (verified on 1.2.0)

The 1.2.1 changes are advancement/language resources only; the spawning code
and spawn data were not modified. The 1.2.0 jar received the full natural-spawn
integration test, whose log is
[`verification-natural-spawns-1.21.1.log`](verification-natural-spawns-1.21.1.log).
Both target structures were found with vanilla `/locate` in a normally
generated world, not placed with `/place structure`.

- Hard raid, omen level 0: AGI counts by wave were 0, 0, 0, 0, 1, 1, 2; the
  final raid check reported living raid members. The ominous bonus wave was not
  separately asserted.
- Natural pillager outpost: after clearing AGIs and re-enabling monster
  spawning at midnight, a new AGI appeared with
  `neoforge:spawn_type = "NATURAL"`.
- The `minecraft:raiders` entity tag matched AGIs alongside pillagers.

## Client

A 1.21.1 dev client (source mod) connected to the jar-only server for the
1.2.1 advancement run. It loaded the mod and displayed both advancement unlocks
in chat, with no renderer, shader or missing-texture error. The expected
server-side `Connection reset` appeared when the client was deliberately
disconnected.

The renderer-specific showcase screenshot was captured during the earlier
1.1.0 port and remains
[`verification-client-1.21.1.png`](verification-client-1.21.1.png). The renderer
and all four shield textures were unchanged in 1.2.1. This model cannot consume
images, so the one-block proportions, arm pose and wind-ring appearance still
need a human visual pass.

## Test harness notes and coverage gaps

- Run `tools/natural_spawn_test.py` with a connected player before running
  `tools/rcon_smoke_test.py`. The behavior suite's global cleanup kills all
  non-player entities (including villagers), and a far-away connected player
  makes its command-spawned monsters despawn; it now refuses to run while a
  player is online. The natural-spawn test expects living villagers and a
  normal world with `generate-structures=true` and `spawn-monsters=true`.
- Monster Hunter is supplied as a full-file override because NeoForge 21.1.268
  has no advancement-merge hook. Another mod that replaces
  `kill_a_mob.json` may conflict with this criterion. The custom AGI Era
  advancement itself is in the `agi` namespace.
- Vanilla 1.21.1 has no copper golem, so the copper-golem grudge branch remains
  a registry-path-only branch, not a live test. The snow-golem branch was
  tested.
- No player-independent test was added for the ominous raid bonus wave; the
  tested count path covers waves 5–7.
