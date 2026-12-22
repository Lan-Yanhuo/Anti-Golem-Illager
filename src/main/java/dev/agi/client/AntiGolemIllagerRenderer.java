package dev.agi.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.agi.Agi;
import dev.agi.entity.AntiGolemIllager;
import net.minecraft.client.model.IllagerModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.IllagerRenderer;
import net.minecraft.client.renderer.entity.layers.ItemInHandLayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

public class AntiGolemIllagerRenderer extends IllagerRenderer<AntiGolemIllager> {
    /** Old illager hitbox height; the vanilla renderer's 0.9375 scale fits it. */
    private static final float OLD_ENTITY_HEIGHT = 1.95F;
    private static final float VANILLA_ILLAGER_SCALE = 0.9375F;
    private static final float HEIGHT_SCALE = 1.0F / OLD_ENTITY_HEIGHT;
    /** Total scale the renderer applies to the model. */
    public static final float TOTAL_SCALE = VANILLA_ILLAGER_SCALE * HEIGHT_SCALE;

    private static final ResourceLocation[] SHIELD_TEXTURES = {
            ResourceLocation.fromNamespaceAndPath(Agi.MODID, "textures/entity/anti_golem_illager.png"),
            ResourceLocation.fromNamespaceAndPath(Agi.MODID, "textures/entity/anti_golem_illager_shield1.png"),
            ResourceLocation.fromNamespaceAndPath(Agi.MODID, "textures/entity/anti_golem_illager_shield2.png"),
            ResourceLocation.fromNamespaceAndPath(Agi.MODID, "textures/entity/anti_golem_illager_shield3.png")
    };

    public AntiGolemIllagerRenderer(EntityRendererProvider.Context context) {
        super(context, new IllagerModel<>(context.bakeLayer(ModelLayers.PILLAGER)), 0.25F);
        this.addLayer(new ItemInHandLayer<>(this, context.getItemInHandRenderer()));
        this.addLayer(new WardWindLayer(this));
    }

    @Override
    public ResourceLocation getTextureLocation(AntiGolemIllager entity) {
        return SHIELD_TEXTURES[Mth.clamp(entity.getShieldCharges(), 0, AntiGolemIllager.MAX_SHIELD_CHARGES)];
    }

    @Override
    protected void scale(AntiGolemIllager entity, PoseStack poseStack, float partialTick) {
        super.scale(entity, poseStack, partialTick);
        poseStack.scale(HEIGHT_SCALE, HEIGHT_SCALE, HEIGHT_SCALE);
    }
}
