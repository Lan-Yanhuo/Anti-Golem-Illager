package dev.agi.entity;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.SnowGolem;
import net.minecraft.world.entity.npc.AbstractVillager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.raid.Raider;

/**
 * The longbow's priority list.
 *
 * <p>The main quarry is recognized by build alone: large, very sturdy, hard
 * hitting and not a monster, raider, player or villager. The common name of
 * that entity type is deliberately not present in the shipped mod. On top of
 * that there is an explicitly requested short list: anything that is a
 * {@link SnowGolem}, or whose registry path is a copper golem. Copper golems
 * do not exist in vanilla 1.21.1, so the latter is a path check rather than a
 * hard class dependency; it matches {@code friendsandfoes:copper_golem} and
 * similar ids automatically.</p>
 */
public final class PreyClassifier {
    private static final double MIN_MAX_HEALTH = 60.0D;
    private static final double MAX_MAX_HEALTH = 150.0D;
    private static final float MIN_WIDTH = 1.2F;
    private static final float MIN_HEIGHT = 2.4F;
    private static final double MIN_ATTACK_DAMAGE = 7.0D;

    private PreyClassifier() {
    }

    public static boolean isPreferredPrey(LivingEntity candidate) {
        if (!isEligible(candidate)) {
            return false;
        }
        if (candidate.getType().getCategory() == MobCategory.MONSTER) {
            return false;
        }
        double health = candidate.getMaxHealth();
        return health >= MIN_MAX_HEALTH && health <= MAX_MAX_HEALTH
                && candidate.getBbWidth() >= MIN_WIDTH
                && candidate.getBbHeight() >= MIN_HEIGHT
                && candidate.getAttributeValue(Attributes.ATTACK_DAMAGE) >= MIN_ATTACK_DAMAGE;
    }

    public static boolean isMinorQuarry(LivingEntity candidate) {
        if (!isEligible(candidate)) {
            return false;
        }
        if (candidate instanceof SnowGolem) {
            return true;
        }

        ResourceLocation id = BuiltInRegistries.ENTITY_TYPE.getKey(candidate.getType());
        if (id == null) {
            return false;
        }
        String path = id.getPath();
        return path.equals("copper_golem")
                || path.endsWith("/copper_golem")
                || path.endsWith("_copper_golem");
    }

    private static boolean isEligible(LivingEntity candidate) {
        if (candidate == null || !candidate.isAlive() || candidate.isSpectator()
                || candidate.isInvulnerable() || candidate.level().isClientSide) {
            return false;
        }
        return !(candidate instanceof Player)
                && !(candidate instanceof Raider)
                && !(candidate instanceof AbstractVillager);
    }
}
