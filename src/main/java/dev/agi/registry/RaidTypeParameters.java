package dev.agi.registry;

import java.util.function.Supplier;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.raid.Raid;
import net.minecraft.world.entity.raid.Raider;
import net.neoforged.fml.common.asm.enumextension.EnumProxy;

/**
 * Parameters for the Anti-Golem Illager's entry in the extensible
 * {@link Raid.RaiderType} enum.
 *
 * <p>The enum entry itself is injected by FML using
 * {@code META-INF/enumextensions.json}. The entity type is kept behind a lazy
 * supplier because the enum is transformed during startup, before the deferred
 * entity registry is populated.</p>
 *
 * <p>The count array is indexed by wave (index 0 is unused). The entries below
 * add archers starting with wave 5: one in waves 5 and 6, two in wave 7, and
 * the ominous "bonus wave" reuses the count for the final normal wave.</p>
 */
public final class RaidTypeParameters {
    /**
     * The constructor descriptor is
     * {@code (Ljava/util/function/Supplier;[I)V}; the hidden enum name and
     * ordinal parameters are supplied by the enum extension runtime.
     */
    public static final EnumProxy<Raid.RaiderType> ANTI_GOLEM_ILLAGER_RAIDER_TYPE =
            new EnumProxy<>(
                    Raid.RaiderType.class,
                    (Supplier<EntityType<? extends Raider>>) () -> ModEntities.ANTI_GOLEM_ILLAGER.get(),
                    new int[]{0, 0, 0, 0, 0, 1, 1, 2});

    private RaidTypeParameters() {
    }
}
