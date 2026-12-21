# Verification — 2026-12-21 (v1.0.0)

Environment: Minecraft 1.20.1, Forge 47.3.0, ForgeGradle 6.0.54, Gradle 8.8,
official mappings, JDK 17.0.15 (Microsoft build). The 1.21.1 NeoForge client
installation in the workspace supplied the Breeze wind texture and served as
a rendering reference.

## Build

```text
gradlew clean build
BUILD SUCCESSFUL
```

Artifact: `build/libs/agi-1.0.0.jar` (reobfuscated). It contains the entity and
renderer classes, four ward-state textures, the 1.21.1 Breeze wind texture,
spawn-egg model, both lang files, `mods.toml`, and `pack.mcmeta`. The main
quarry's type name is still absent from the JAR.

## Behavior harness

`tools/rcon_smoke_test.py` was run against a force-loaded stone arena on the
dev server. **All 63 checks passed.** Key results:

1. Max health is 3, starting health is 3, starting ward charges are 3, and the
   starting air bonus is 0.
2. **No knockback resistance remains.** Armor-stand hits while the ward still
   has charges drove `Motion.x` to about `-0.40`, `-0.53` and `-0.57` on the
   three shielded hits, while each hit was still fully absorbed and the ward
   counted down 3→2→1→0. The fourth hit reduced health. The ward no longer
   listens to or modifies knockback events at all.
3. Full primary-quarry launch still works, now purely from normal vanilla
   knockback plus the quarry's direct upward slam. A live on-ground archer
   (bow removed for the test) took a real golem hit and showed
   `Motion ≈ (-0.371, 0.761, -0.149)` with health still 3 and the ward at 2.
   A NoAI specimen recorded its three warded golem hits launching on charges
   3→2, 2→1 and 1→0, with health 3 each time.
4. Zero-final-damage direct hits from Resistance and actual snowballs from a
   real snow golem still spend no charge and deal no damage. Removing
   Resistance makes the same hit spend a charge. Ambient/non-direct damage
   bypasses the ward.
5. The bow draws in 40 ticks: the first airborne shot arrived about **2.1 s**
   after setup. Air shots still stack (`damage: 2.0d`, then `4.0d`;
   `NextArrowBonus` `0 → 2 → 4`); landing preserves the banked `4`, the first
   ground-released arrow has `damage: 6.0d` and only then clears, and the next
   ground shot is `2.0d`.
6. The custom windfall still slows a 3-block fall to measured ~**3.25 s**
   (vanilla Slow Falling amplifier would not change speed).
7. **No infighting.** Direct tests with an Anti-Golem Illager attacker and a
   pillager victim, a pillager attacker and an AGI victim (melee and
   arrow-shaped sources), and AGI-vs-AGI attacks all left the victims at full
   health with all three ward charges intact. A live setup with two AGIs and a
   live pillager left together for 3.5 s ended with both AGIs at 3 health /
   3 charges and the pillager at 24 health.
8. Target priority still holds: main quarry before a closer villager, snow
   golem before a closer villager; snowballs never break the ward. A mounted
   archer still shoots without being considered windborne and adds no air
   stack.

## Client-side status

The last renderer/client smoke test was v0.3.0: the dev client joined, rendered
a showcase with standing archers at 3/2/1/0 charges, a golem, a snow golem and
a floating NoGravity archer, and ran for about two minutes with no mod-related
exception, shader failure or missing-texture warning. v0.4.0 and v1.0.0 change
only server-side behavior; the renderer, model and textures are unchanged, and
the client was not re-launched for them.

This environment cannot consume images as model input, so the NEUTRAL arm pose,
one-block proportions and wind-ring appearance were not visually judged, and
no screenshot was captured. Those still need a human visual pass.

## Copper-golem coverage

Vanilla 1.20.1 has no copper golem, so that half of the grudge predicate was
not exercised as a live entity. The selector matches registry paths
`copper_golem`, `.../copper_golem` and `*_copper_golem` in any namespace
(e.g. the 1.20.1 Friends & Foes id `friendsandfoes:copper_golem`). The
snow-golem half was tested live.
