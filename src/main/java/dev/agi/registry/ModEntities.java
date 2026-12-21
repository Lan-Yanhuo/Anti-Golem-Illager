package dev.agi.registry;

import dev.agi.Agi;
import dev.agi.entity.AntiGolemIllager;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModEntities {
    public static final DeferredRegister<EntityType<?>> ENTITY_TYPES =
            DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, Agi.MODID);

    public static final RegistryObject<EntityType<AntiGolemIllager>> ANTI_GOLEM_ILLAGER =
            ENTITY_TYPES.register("anti_golem_illager", () -> EntityType.Builder
                    .of(AntiGolemIllager::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.0F)
                    .clientTrackingRange(10)
                    .build(new ResourceLocation(Agi.MODID, "anti_golem_illager").toString()));

    private ModEntities() {
    }
}
