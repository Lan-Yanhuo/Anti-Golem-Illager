package dev.agi.registry;

import dev.agi.Agi;
import dev.agi.entity.AntiGolemIllager;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModEntities {
    public static final DeferredRegister<EntityType<?>> ENTITY_TYPES =
            DeferredRegister.create(Registries.ENTITY_TYPE, Agi.MODID);

    public static final DeferredHolder<EntityType<?>, EntityType<AntiGolemIllager>> ANTI_GOLEM_ILLAGER =
            ENTITY_TYPES.register("anti_golem_illager", () -> EntityType.Builder
                    .of(AntiGolemIllager::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.0F)
                    .clientTrackingRange(10)
                    .build(ResourceLocation.fromNamespaceAndPath(Agi.MODID, "anti_golem_illager").toString()));

    private ModEntities() {
    }
}
