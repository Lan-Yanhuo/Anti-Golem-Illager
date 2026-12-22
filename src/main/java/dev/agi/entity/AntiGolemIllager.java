package dev.agi.entity;

import dev.agi.entity.ai.LongbowAttackGoal;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.AbstractIllager;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.RangedAttackMob;
import net.minecraft.world.entity.npc.AbstractVillager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.entity.raid.Raider;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

public class AntiGolemIllager extends AbstractIllager implements RangedAttackMob {
    public static final int MAX_SHIELD_CHARGES = 3;
    public static final int DRAW_TICKS = 40;
    public static final double BASE_ARROW_DAMAGE = 2.0D;
    public static final float AIRBORNE_ARROW_BONUS = 2.0F;

    /**
     * Vanilla 1.20.1 Slow Falling always uses the same gravity and terminal
     * speed regardless of amplifier, so asking for a higher amplifier would
     * do nothing. Instead the mod keeps the vanilla effect for its
     * gravity reduction / fall-damage immunity and layers this much lower
     * terminal descent speed on top.
     */
    public static final double WARD_WIND_FALL_SPEED = 0.05D;

    private static final EntityDataAccessor<Integer> DATA_SHIELD_CHARGES =
            SynchedEntityData.defineId(AntiGolemIllager.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Float> DATA_NEXT_ARROW_BONUS =
            SynchedEntityData.defineId(AntiGolemIllager.class, EntityDataSerializers.FLOAT);

    private static final String NBT_SHIELD_CHARGES = "ShieldCharges";
    private static final String NBT_NEXT_ARROW_BONUS = "NextArrowBonus";

    public AntiGolemIllager(EntityType<? extends AntiGolemIllager> type, Level level) {
        super(type, level);
        this.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.BOW));
        this.setDropChance(EquipmentSlot.MAINHAND, 0.0F);
    }

    /**
     * Every raider (other Anti-Golem Illagers, pillagers, vindicators,
     * evokers, witches, ravagers and modded raiders) is a non-combat ally.
     * This keeps vanilla raider goals from treating this mob as prey and is
     * the common check used by the friendly-fire guard in CombatEvents.
     */
    @Override
    public boolean canAttack(LivingEntity target) {
        return !(target instanceof Raider) && super.canAttack(target);
    }

    @Override
    public boolean isAlliedTo(Entity other) {
        return other instanceof Raider || super.isAlliedTo(other);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 3.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.32D)
                .add(Attributes.FOLLOW_RANGE, 24.0D)
                .add(Attributes.ATTACK_DAMAGE, 2.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();

        this.goalSelector.addGoal(0, new FloatGoal(this));
        this.goalSelector.addGoal(2, new LongbowAttackGoal<>(this, 0.65D, 0, 18.0F, DRAW_TICKS));
        this.goalSelector.addGoal(8, new RandomStrollGoal(this, 0.6D));
        this.goalSelector.addGoal(9, new LookAtPlayerGoal(this, Player.class, 15.0F));
        this.goalSelector.addGoal(10, new RandomLookAroundGoal(this));

        this.targetSelector.addGoal(0, new NearestAttackableTargetGoal<>(
                this, LivingEntity.class, 10, true, false, PreyClassifier::isPreferredPrey));
        this.targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(
                this, LivingEntity.class, 10, true, false, PreyClassifier::isMinorQuarry));
        this.targetSelector.addGoal(2, new HurtByTargetGoal(this, Raider.class));
        this.targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(this, Player.class, true));
        this.targetSelector.addGoal(4, new NearestAttackableTargetGoal<>(this, AbstractVillager.class, false));
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(DATA_SHIELD_CHARGES, MAX_SHIELD_CHARGES);
        builder.define(DATA_NEXT_ARROW_BONUS, 0.0F);
    }

    public int getShieldCharges() {
        return this.entityData.get(DATA_SHIELD_CHARGES);
    }

    public void setShieldCharges(int charges) {
        this.entityData.set(DATA_SHIELD_CHARGES, Mth.clamp(charges, 0, MAX_SHIELD_CHARGES));
    }

    public float getNextArrowBonus() {
        return this.entityData.get(DATA_NEXT_ARROW_BONUS);
    }

    public void setNextArrowBonus(float bonus) {
        this.entityData.set(DATA_NEXT_ARROW_BONUS, bonus);
    }

    /**
     * "Airborne" for this mob means actually flying/falling through open air.
     * Sitting in or on another entity never counts, even if that vehicle is
     * itself off the ground or under NoGravity.
     */
    public boolean isWindborne() {
        return !this.onGround() && !this.isInWater() && !this.isInLava() && !this.isPassenger();
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide) {
            return;
        }

        if (this.isWindborne()) {
            MobEffectInstance slowFalling = this.getEffect(MobEffects.SLOW_FALLING);
            if (slowFalling == null || slowFalling.getDuration() < 10 || (this.tickCount & 3) == 0) {
                this.addEffect(new MobEffectInstance(MobEffects.SLOW_FALLING, 20, 0, false, false, false));
            }
        }

        // Landing does not touch the arrow bonus. Only loosing a shot from the
        // ground does, so an airborne chain can survive a touchdown.
        if (this.getNextArrowBonus() > 0.0F && (this.tickCount & 7) == 0
                && this.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ParticleTypes.ELECTRIC_SPARK,
                    this.getX(), this.getY() + this.getBbHeight() * 0.65D, this.getZ(),
                    2, 0.2D, 0.25D, 0.2D, 0.0D);
        }
    }

    @Override
    public void travel(Vec3 travelVector) {
        super.travel(travelVector);
        if (this.isWindborne()) {
            Vec3 movement = this.getDeltaMovement();
            if (movement.y < -WARD_WIND_FALL_SPEED) {
                this.setDeltaMovement(movement.x, -WARD_WIND_FALL_SPEED, movement.z);
            }
        }
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return SoundEvents.PILLAGER_AMBIENT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return SoundEvents.PILLAGER_DEATH;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return SoundEvents.PILLAGER_HURT;
    }

    @Override
    public SoundEvent getCelebrateSound() {
        return SoundEvents.PILLAGER_CELEBRATE;
    }

    @Override
    public AbstractIllager.IllagerArmPose getArmPose() {
        if (this.isUsingItem() && this.getUseItem().getItem() instanceof BowItem) {
            return AbstractIllager.IllagerArmPose.BOW_AND_ARROW;
        }
        return this.isAggressive() ? AbstractIllager.IllagerArmPose.ATTACKING
                : AbstractIllager.IllagerArmPose.NEUTRAL;
    }

    @Override
    public void applyRaidBuffs(ServerLevel serverLevel, int wave, boolean unused) {
    }

    @Override
    public int getMaxSpawnClusterSize() {
        return 1;
    }

    @Override
    public void performRangedAttack(LivingEntity target, float velocity) {
        if (!(this.level() instanceof ServerLevel serverLevel)) {
            return;
        }

        Arrow arrow = new Arrow(serverLevel, this, new ItemStack(Items.ARROW), null);
        double bonusForThisArrow = this.getNextArrowBonus();
        arrow.setBaseDamage(BASE_ARROW_DAMAGE + bonusForThisArrow);

        double dx = target.getX() - this.getX();
        double dz = target.getZ() - this.getZ();
        double horizontalDistance = Math.sqrt(dx * dx + dz * dz);
        double launchSpeed = velocity * 3.0F;
        // A fast full draw needs far less loft than a skeleton's short bow.
        // Compensate for the arrow's own drop instead of adding a fixed arc.
        double flightTicks = horizontalDistance / launchSpeed;
        double dropCompensation = 0.05D * flightTicks * (flightTicks + 1.0D) / 2.0D;
        double dy = target.getY(0.5D) - arrow.getY() + dropCompensation;
        arrow.shoot(dx, dy, dz, (float) launchSpeed, 1.0F);
        arrow.setCritArrow(velocity >= 1.0F);
        arrow.pickup = AbstractArrow.Pickup.DISALLOWED;

        this.playSound(SoundEvents.ARROW_SHOOT, 1.0F, 1.0F / (this.getRandom().nextFloat() * 0.4F + 0.8F));
        serverLevel.addFreshEntity(arrow);

        // An air shot adds to the stack that every following arrow carries.
        // That stack is only cleared *after* a shot released from the ground;
        // merely touching down preserves it. The ground shot itself still
        // benefits from whatever was already banked.
        boolean airborne = this.isWindborne();
        this.setNextArrowBonus(airborne
                ? this.getNextArrowBonus() + AIRBORNE_ARROW_BONUS
                : 0.0F);
        if (airborne) {
            serverLevel.sendParticles(ParticleTypes.ELECTRIC_SPARK,
                    this.getX(), this.getY() + this.getBbHeight() * 0.65D, this.getZ(),
                    10, 0.25D, 0.35D, 0.25D, 0.03D);
        }
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt(NBT_SHIELD_CHARGES, this.getShieldCharges());
        tag.putFloat(NBT_NEXT_ARROW_BONUS, this.getNextArrowBonus());
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains(NBT_SHIELD_CHARGES)) {
            this.setShieldCharges(tag.getInt(NBT_SHIELD_CHARGES));
        }
        if (tag.contains(NBT_NEXT_ARROW_BONUS)) {
            float savedBonus = tag.getFloat(NBT_NEXT_ARROW_BONUS);
            this.setNextArrowBonus(Float.isFinite(savedBonus) ? Math.max(0.0F, savedBonus) : 0.0F);
        }
    }
}
