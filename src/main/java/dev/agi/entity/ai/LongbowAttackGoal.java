package dev.agi.entity.ai;

import java.util.EnumSet;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.monster.RangedAttackMob;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.Items;

/**
 * A deliberately slow bow goal. It raises the bow, holds it for the full draw,
 * then looses a fully powered shot. Movement stops while the shot is lined up,
 * and the drawing continues even if the archer is knocked into the air.
 */
public class LongbowAttackGoal<T extends Mob & RangedAttackMob> extends Goal {
    private final T mob;
    private final double speedModifier;
    private final int attackInterval;
    private final float attackRadiusSqr;
    private final int drawTicks;
    private int attackTime = -1;
    private int seeTime;

    public LongbowAttackGoal(T mob, double speedModifier, int attackInterval, float attackRadius, int drawTicks) {
        this.mob = mob;
        this.speedModifier = speedModifier;
        this.attackInterval = attackInterval;
        this.attackRadiusSqr = attackRadius * attackRadius;
        this.drawTicks = drawTicks;
        this.setFlags(EnumSet.of(Goal.Flag.MOVE, Goal.Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        return this.mob.getTarget() != null && this.isHoldingBow();
    }

    private boolean isHoldingBow() {
        return this.mob.isHolding(stack -> stack.getItem() instanceof BowItem);
    }

    @Override
    public boolean canContinueToUse() {
        return (this.canUse() || (!this.mob.getNavigation().isDone() && this.isHoldingBow())) && this.isHoldingBow();
    }

    @Override
    public void start() {
        super.start();
        this.mob.setAggressive(true);
    }

    @Override
    public void stop() {
        super.stop();
        this.mob.setAggressive(false);
        this.seeTime = 0;
        this.attackTime = -1;
        this.mob.stopUsingItem();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void tick() {
        LivingEntity target = this.mob.getTarget();
        if (target == null) {
            return;
        }

        double distanceSqr = this.mob.distanceToSqr(target.getX(), target.getY(), target.getZ());
        boolean canSee = this.mob.getSensing().hasLineOfSight(target);
        boolean sawTarget = this.seeTime > 0;
        if (canSee != sawTarget) {
            this.seeTime = 0;
        }
        if (canSee) {
            ++this.seeTime;
        } else {
            --this.seeTime;
        }

        if (distanceSqr <= this.attackRadiusSqr && this.seeTime >= 20) {
            this.mob.getNavigation().stop();
        } else {
            this.mob.getNavigation().moveTo(target, this.speedModifier);
        }
        this.mob.getLookControl().setLookAt(target, 30.0F, 30.0F);

        if (this.mob.isUsingItem()) {
            if (!canSee && this.seeTime < -60) {
                this.mob.stopUsingItem();
                return;
            }
            if (canSee) {
                int ticksUsing = this.mob.getTicksUsingItem();
                if (ticksUsing >= this.drawTicks) {
                    this.mob.stopUsingItem();
                    ((RangedAttackMob) this.mob).performRangedAttack(target, 1.0F);
                    this.attackTime = this.attackInterval;
                }
            }
        } else if (--this.attackTime <= 0 && this.seeTime >= -60) {
            InteractionHand hand = ProjectileUtil.getWeaponHoldingHand(this.mob, Items.BOW);
            this.mob.startUsingItem(hand);
        }
    }
}
