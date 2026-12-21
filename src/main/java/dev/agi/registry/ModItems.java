package dev.agi.registry;

import dev.agi.Agi;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.minecraftforge.common.ForgeSpawnEggItem;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModItems {
    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(ForgeRegistries.ITEMS, Agi.MODID);

    public static final RegistryObject<Item> ANTI_GOLEM_ILLAGER_SPAWN_EGG =
            ITEMS.register("anti_golem_illager_spawn_egg", () -> new ForgeSpawnEggItem(
                    ModEntities.ANTI_GOLEM_ILLAGER,
                    0x2A203A,
                    0x9DE6F0,
                    new Item.Properties().rarity(Rarity.UNCOMMON)));

    private ModItems() {
    }
}
