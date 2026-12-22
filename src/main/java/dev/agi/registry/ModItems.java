package dev.agi.registry;

import dev.agi.Agi;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.neoforged.neoforge.common.DeferredSpawnEggItem;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModItems {
    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(Registries.ITEM, Agi.MODID);

    public static final DeferredHolder<Item, Item> ANTI_GOLEM_ILLAGER_SPAWN_EGG =
            ITEMS.register("anti_golem_illager_spawn_egg", () -> new DeferredSpawnEggItem(
                    ModEntities.ANTI_GOLEM_ILLAGER,
                    0x2A203A,
                    0x9DE6F0,
                    new Item.Properties().rarity(Rarity.UNCOMMON)));

    private ModItems() {
    }
}
