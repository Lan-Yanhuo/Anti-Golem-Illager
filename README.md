# Anti-Golem Illager (AGI)

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

> “I've completely solved JEPA. I will open source it later.”

A purely satirical Minecraft mod, because every good joke deserves an acronym.
Forge **1.20.1**, Forge **47.x**, current version **1.0.0**.

## What is it

The Anti-Golem Illager is a pillager-derived ranged unit with a very specific
specialty, an extremely bad temper around golems of all sizes, and no interest
in saying the quiet part out loud about its main quarry.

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
| Hitbox | **0.6 × 1.0** blocks (copper-golem-like footprint, one block tall) |
| Model | Illager model scaled so it stands one block tall; idle pose uses `NEUTRAL` so the outer arms stay visible |
| Typical range | 18 blocks (targeting radius 24) |

The ward is deliberately a *hit-count* ward with some extra conditionals:

- It only spends a charge on a hit with a direct entity (melee, arrows, thrown
  things) **and** only if that hit would still deal more than zero health
  damage after armour, enchantments, resistance and absorption. A zero-damage
  snowball cannot scratch the paint, let alone a charge.
- Fire ticks, poison ticks, starvation and other ambient damage have no direct
  entity, so they are not warded at all.
- The ward is **damage-only**. It no longer has any knockback resistance,
  knockback cancellation or attacker exceptions: every hit that connects keeps
  its ordinary vanilla knockback, shielded or not. A snowball can therefore
  shove the archer, but it still cannot spend a charge.
- The blow that spends the **last** charge is still zeroed for damage; the
  following hit is normal.
- Void damage and sources that bypass invulnerability ignore the ward.
- **No infighting:** every `Raider` (other Anti-Golem Illagers, pillagers,
  vindicators, evokers, illusioners, witches, ravagers and modded raiders) is an
  ally. Target goals and `HurtByTargetGoal` ignore raiders, and damage in either
  direction between these archers and any raider is cancelled before the ward
  is even consulted. Stray arrows cannot spark a raider civil war; vanilla
  raider-vs-raider behavior is left untouched.

The texture has four states: dull steel at zero charges, then one, two and
three progressively brighter cyan sigils on the forehead, chest and bracers.

While genuinely windborne, the archer also renders two low, counter-rotating
wind rings under its feet using the 1.21.1 Breeze wind sheet
(`breeze_wind.png`). Vanilla 1.20.1 Slow Falling ignores amplifier, so the
stronger fall is a custom terminal-speed cap, not a higher potion level.

## How it is played (and why it is like this)

The main quarry is still recognized purely from its build, with its type name
absent from the shipped JAR:

- A non-monster, non-raider, non-player, non-villager with 60–150 max health,
  at least 1.2 blocks of width, at least 2.4 blocks of height and at least 7
  attack damage is the primary target. There is exactly one vanilla mob that
  fits, and it is famous for being very sturdy and hitting things into the air.
- **Explicit grudge list:** snow golems (`SnowGolem`) and anything whose
  registry path is a copper golem (`copper_golem`, `/copper_golem` or
  `_copper_golem`; this covers the common `friendsandfoes:copper_golem` backport
  id and future namespaced variants). These are targeted before players and
  villagers, but after the primary quarry.
- Priority order: primary quarry → snow/copper golems → whoever hurt it
  (non-raiders only) → players → villagers.
- With no knockback modifications, the primary quarry's normal hit knockback
  plus its direct upward slam is the full launch on every hit, shielded or not.
  That launch plus the stronger windfall is the entry point to the air-stack
  loop.
- In free air it applies Slow Falling and the custom 0.05 blocks/tick
  windfall cap, and every arrow it releases adds +2 to the stack for following
  arrows. Landing preserves that stack. The first shot it releases from the
  ground uses the whole bank, then clears it. Merely riding another entity
  (even one hovering under NoGravity) never counts as windborne.
- Against players and villagers it is a fragile, easily interrupted archer
  with a two-second bow, a one-shot hit and a small ward.

Whether a lone archer wins its preferred duel is still not guaranteed. The
2-second draw, 3 health and short ward are exactly as requested; getting real
value out of the full windfall launch (or bringing friends) is the player's
problem, as is responsible golem ownership.

## Spawning

- Creative tab **Spawn Eggs** → *Anti-Golem Illager Spawn Egg*
- `/summon agi:anti_golem_illager`
- It uses pillager ambient/hurt/death sounds and vanilla arrow sounds.
- It does not currently have a natural spawn entry, patrol integration, or raid
  wave integration. This is a showcase mob, not a world-gen overhaul.
- Its bow is not a drop; the rest is the normal SpawnEgg/`/summon` experience.

## Build and test

```sh
# Windows, JDK 17
gradlew.bat build
# product: build/libs/agi-1.0.0.jar
```

Requirements: JDK 17, Gradle wrapper 8.8 (included), ForgeGradle 6.0.54,
official 1.20.1 mappings. The jar is reobfuscated by `reobfJar`.

Local behavior tests live in [`tools/rcon_smoke_test.py`](tools/rcon_smoke_test.py).
They talk to a force-loaded test arena on a dev server with RCON enabled and
assert, among other things:

- 3 health, 3 ward charges, zeroed starting air bonus
- armor-stand hits while charges remain counting down 3→2→1→0, still doing
  no health damage but each one applying ordinary knockback (no resistance of
  any kind)
- a real primary-quarry golem's full hit knockback launching the archer on
  **every** warded hit, with all three hits still absorbed; on the ground the
  combined normal + slam launch clears `Motion.y` above 0.55
- the bow's draw reduced to 40 ticks: the first shot lands in about 2 seconds
- zero-final-damage direct hits (via Resistance and via real snow golems) not
  spending charges; actual snowballs also not spending a charge
- ambient, non-direct damage bypassing the ward
- no infighting: AGI→AGI, AGI→pillager and pillager→AGI damage (melee and
  arrow-shaped sources) is cancelled; two live AGIs and a live pillager left
  together for 3.5 s stay untouched
- a 3-block fall under the custom windfall taking ~3.3 s, well beyond vanilla
  Slow Falling's ~1.5 s
- airborne shots dealing `damage: 2.0d`, then `4.0d`, with `NextArrowBonus`
  climbing `0 → 2 → 4`; after the target is removed, landing preserves the
  banked `4`, the first ground-released arrow deals `6.0d` and only then clears
  to `0`, and the next ground shot is `2.0d`
- the primary quarry being shot before a closer villager
- a snow golem (health raised for the test) being shot before a closer
  villager, while its snowballs never break the ward
- an archer riding an off-ground NoGravity minecart still shooting, but taking
  no Slow Falling and adding no air stack
- the copper-golem branch is a registry-path check; vanilla 1.20.1 has no
  copper golem, so that branch can only be exercised with a 1.20.1 backport mod
  such as Friends & Foes installed.

The harness is intentionally just an RCON client; it does not modify the mod.
See [`docs/verification.md`](docs/verification.md) for the latest run and
known gaps.

To set up a fresh server for the harness, put `eula=true` in `run/eula.txt`,
start `gradlew runServer` once, then set these keys in `run/server.properties`
and restart it:

```properties
enable-rcon=true
rcon.password=agitest
rcon.port=25575
spawn-animals=true
spawn-npcs=true
```

(The last two matter: with them disabled, vanilla itself discards passive mobs
and NPCs, which would make the priority tests meaningless.) The test script
force-loads its own chunks and builds its own stone platform high in the air,
so no manual arena setup is needed.

## Project layout

- `src/main/java/dev/agi/entity` — the entity, prey classifier, longbow goal
- `src/main/java/dev/agi/event` — ward/damage/knockback handling, attributes,
  spawn placement, creative-tab entry
- `src/main/java/dev/agi/client` — illager renderer, height scaling,
  shield-state texture choice and the Breeze-style wind-ring layer
- `src/main/resources/assets/agi` — four ward-state textures, the 1.21.1
  Breeze wind sheet, and lang files
- `tools/make_textures.py` — reproducible texture generation from a 64×64
  illager UV sheet (reference copy under `tools/reference/`)

## License

Original AGI code is licensed under the [MIT + NO CLAUDE License
(MITNC-1.0)](https://github.com/the-shop/mitnc/blob/main/LICENSE); see
[`LICENSE`](LICENSE). This is a source-available license, not an OSI-approved
open-source license. The license excludes Anthropic, PBC and its affiliates as
defined in Section 2.

The Mojang-derived texture noted below is not relicensed by MITNC.

## Credits / legal

The texture generator starts from the vanilla 64×64 pillager UV layout and
remaps/overlays it; it does not reuse any code. The wind rings reuse Mojang's
1.21.1
`textures/entity/breeze/breeze_wind.png` (copied from the 1.21.1 installation
in the workspace) because that is the requested Breeze wind look. “Anti-Golem
Illager” is not affiliated with anyone who has fully solved JEPA.
