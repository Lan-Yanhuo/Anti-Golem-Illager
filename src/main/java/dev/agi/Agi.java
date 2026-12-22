package dev.agi;

import dev.agi.registry.ModEntities;
import dev.agi.registry.ModItems;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;

@Mod(Agi.MODID)
public class Agi {
    public static final String MODID = "agi";

    public Agi(IEventBus modEventBus) {
        ModEntities.ENTITY_TYPES.register(modEventBus);
        ModItems.ITEMS.register(modEventBus);
    }
}
