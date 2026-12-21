package dev.agi.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.agi.Agi;
import dev.agi.entity.AntiGolemIllager;
import net.minecraft.client.model.IllagerModel;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/**
 * Two low, counter-rotating wind rings under the feet while the archer is
 * windborne. The texture is the 1.21.1 Breeze wind sheet
 * (assets/minecraft/textures/entity/breeze/breeze_wind.png) copied into this
 * mod; the additive energy-swirl render type gives it the same translucent,
 * unlit look in 1.20.1 without needing the 1.21 render pipeline.
 *
 * <p>The layer first undoes the living-entity renderer's base flip / height
 * translation / model scale, then draws the rings in ordinary blocks around
 * the feet. That keeps the rings independent of the one-block model scale
 * while still inheriting the entity's yaw and hurt/death transforms.</p>
 */
public class WardWindLayer extends RenderLayer<AntiGolemIllager, IllagerModel<AntiGolemIllager>> {
    private static final ResourceLocation WIND_TEXTURE =
            new ResourceLocation(Agi.MODID, "textures/entity/anti_golem_illager_wind.png");

    private static final int SEGMENTS = 40;
    private static final float DOUBLE_PI = (float) (Math.PI * 2.0D);

    public WardWindLayer(RenderLayerParent<AntiGolemIllager, IllagerModel<AntiGolemIllager>> parent) {
        super(parent);
    }

    @Override
    public void render(PoseStack poseStack, MultiBufferSource bufferSource, int packedLight,
                       AntiGolemIllager entity, float limbSwing, float limbSwingAmount,
                       float partialTick, float ageInTicks, float netHeadYaw, float headPitch) {
        if (!entity.isWindborne()) {
            return;
        }

        poseStack.pushPose();
        // M = flip(-1,-1,1) * scale(TOTAL_SCALE) * translate(0,-1.501,0).
        // Applying M^-1 leaves R (entity yaw/hurt/death transform) and lets
        // us use block units relative to the entity's feet.
        poseStack.translate(0.0F, 1.501F, 0.0F);
        float inverseScale = 1.0F / AntiGolemIllagerRenderer.TOTAL_SCALE;
        poseStack.scale(inverseScale, inverseScale, inverseScale);
        poseStack.scale(-1.0F, -1.0F, 1.0F);

        VertexConsumer consumer = bufferSource.getBuffer(RenderType.energySwirl(WIND_TEXTURE, 0.0F, 0.0F));
        PoseStack.Pose pose = poseStack.last();

        // Lower, wider ring; then a higher, tighter one spinning the other way.
        drawRing(consumer, pose, 0.24F, 0.42F, 0.035F,
                (float) Math.toRadians(ageInTicks * 4.0F), 0.140625F, 0.203125F);
        drawRing(consumer, pose, 0.15F, 0.32F, 0.115F,
                (float) Math.toRadians(-ageInTicks * 6.0F), 0.3125F, 0.359375F);

        poseStack.popPose();
    }

    private static void drawRing(VertexConsumer consumer, PoseStack.Pose pose,
                                 float innerRadius, float outerRadius, float y,
                                 float rotation, float vOuter, float vInner) {
        for (int i = 0; i < SEGMENTS; i++) {
            float angle0 = rotation + (i * DOUBLE_PI / SEGMENTS);
            float angle1 = rotation + ((i + 1) * DOUBLE_PI / SEGMENTS);
            float u0 = (float) i / SEGMENTS;
            float u1 = (float) (i + 1) / SEGMENTS;

            float cos0 = Mth.cos(angle0);
            float sin0 = Mth.sin(angle0);
            float cos1 = Mth.cos(angle1);
            float sin1 = Mth.sin(angle1);

            vertex(consumer, pose, cos0 * innerRadius, y, sin0 * innerRadius, u0, vInner);
            vertex(consumer, pose, cos0 * outerRadius, y, sin0 * outerRadius, u0, vOuter);
            vertex(consumer, pose, cos1 * outerRadius, y, sin1 * outerRadius, u1, vOuter);
            vertex(consumer, pose, cos1 * innerRadius, y, sin1 * innerRadius, u1, vInner);
        }
    }

    private static void vertex(VertexConsumer consumer, PoseStack.Pose pose,
                               float x, float y, float z, float u, float v) {
        consumer.vertex(pose.pose(), x, y, z)
                .color(205, 238, 255, 230)
                .uv(u, v)
                .overlayCoords(OverlayTexture.NO_OVERLAY)
                .uv2(LightTexture.FULL_BRIGHT)
                .normal(pose.normal(), 0.0F, 1.0F, 0.0F)
                .endVertex();
    }
}
