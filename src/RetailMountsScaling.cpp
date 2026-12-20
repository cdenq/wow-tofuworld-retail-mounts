/*
 * Tofu Worldview: the collection's scaling mounts (data/scaling.tsv, tier "scaling" in tools/tiers.py).
 *
 * A scaling mount's summon spell is a copy of Amani War Bear: a mounted aura and +100% mounted speed, usable with Apprentice Riding. This script lowers the mounted speed to +60% while the rider's riding skill is below Journeyman (150), like a stock apprentice mount; from Journeyman on it stays +100%. A scaling flyer also carries wow-mod-retail-pets' flyer script, which adds flight by riding skill where flying mounts can fly.
 *
 * The amount is set when the mount is summoned, so a rider who trains Journeyman Riding while mounted gets +100% the next time.
 *
 * Released under the MIT License.
 */

#include "Player.h"
#include "ScriptMgr.h"
#include "SpellAuraEffects.h"
#include "SpellScript.h"
#include "SpellScriptLoader.h"

namespace
{
    constexpr uint16 RIDING_SKILL_JOURNEYMAN = 150;
    constexpr int32 APPRENTICE_MOUNT_SPEED = 60;  // +60%, a stock apprentice mount
}

// The summon spell of every scaling mount (spell_script_names, written from data/scaling.tsv).
class spell_retail_mounts_scaling : public AuraScript
{
    PrepareAuraScript(spell_retail_mounts_scaling);

    void CalculateSpeed(AuraEffect const* aurEff, int32& amount, bool& /*canBeRecalculated*/)
    {
        Unit* caster = aurEff->GetCaster();
        Player* player = caster ? caster->ToPlayer() : nullptr;
        if (!player)
            return;

        if (player->GetPureSkillValue(SKILL_RIDING) < RIDING_SKILL_JOURNEYMAN && amount > APPRENTICE_MOUNT_SPEED)
            amount = APPRENTICE_MOUNT_SPEED;
    }

    void Register() override
    {
        DoEffectCalcAmount += AuraEffectCalcAmountFn(spell_retail_mounts_scaling::CalculateSpeed, EFFECT_ALL, SPELL_AURA_MOD_INCREASE_MOUNTED_SPEED);
    }
};

void AddRetailMountsScripts()
{
    RegisterSpellScript(spell_retail_mounts_scaling);
}
