package dev.agi.event;

import dev.agi.Agi;
import dev.agi.entity.AntiGolemIllager;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.raid.Raider;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;

@EventBusSubscriber(modid = Agi.MODID, bus = EventBusSubscriber.Bus.GAME)
public final class CombatEvents {
    private CombatEvents() {
    }

    /**
     * The ward only spends a charge when the hit would actually have taken
     * health after armour, enchantments, resistance and absorption. This is
     * NeoForge's final-damage event; armour and resistance are already
     * applied, while absorption is applied after this event. Subtract the
     * target's current absorption before deciding, so a hit that is fully
     * absorbed does not touch the ward.
     *
     * <p>The ward never affects knockback. All ordinary knockback is left
     * exactly as vanilla produces it.</p>
     */
    @SubscribeEvent
    public static void onLivingDamage(LivingDamageEvent.Pre event) {
        if (!(event.getEntity() instanceof AntiGolemIllager illager) || illager.level().isClientSide) {
            return;
        }
        if (event.getNewDamage() <= 0.0F) {
            return;
        }
        // Absorption is handled after this event. A hit that cannot reach
        // health even after absorption is a zero-damage hit for the ward.
        if (event.getNewDamage() - illager.getAbsorptionAmount() <= 0.0F) {
            return;
        }

        DamageSource source = event.getSource();
        if (source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return;
        }

        // Only actual hits feed the ward. Ongoing fire, poison, drowning etc.
        // do not drain a charge.
        Entity direct = source.getDirectEntity();
        if (direct == null || direct == illager) {
            return;
        }

        int charges = illager.getShieldCharges();
        if (charges <= 0) {
            return;
        }

        int remaining = charges - 1;
        illager.setShieldCharges(remaining);
        event.setNewDamage(0.0F);

        if (illager.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ParticleTypes.ELECTRIC_SPARK,
                    illager.getX(), illager.getY() + illager.getBbHeight() * 0.6D, illager.getZ(),
                    remaining > 0 ? 18 : 30, 0.35D, 0.5D, 0.35D, 0.04D);
            serverLevel.playSound(null, illager.blockPosition(),
                    remaining > 0 ? SoundEvents.SHIELD_BLOCK : SoundEvents.SHIELD_BREAK,
                    SoundSource.HOSTILE, 1.0F, 1.25F);
        }
    }

    /**
     * No infighting. The first branch stops any raider (including another
     * Anti-Golem Illager, a pillager, a vindicator, an evoker, a witch or a
     * ravager) from damaging one of these archers. The second stops any of
     * these archers from damaging any raider, friendly fire included. Vanilla
     * raider-vs-raider behavior is left alone.
     */
    @SubscribeEvent
    public static void onLivingIncomingDamage(LivingIncomingDamageEvent event) {
        if (event.getEntity().level().isClientSide) {
            return;
        }
        DamageSource source = event.getSource();
        if (event.getEntity() instanceof AntiGolemIllager && isRaiderAttacker(source)) {
            event.setCanceled(true);
            return;
        }
        if (event.getEntity() instanceof Raider && isAgiAttacker(source)) {
            event.setCanceled(true);
        }
    }

    private static boolean isAgiAttacker(DamageSource source) {
        return source.getEntity() instanceof AntiGolemIllager
                || source.getDirectEntity() instanceof AntiGolemIllager;
    }

    private static boolean isRaiderAttacker(DamageSource source) {
        return source.getEntity() instanceof Raider
                || source.getDirectEntity() instanceof Raider;
    }
}
