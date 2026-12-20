"""Tofu Worldview: riding tiers for the collection's mounts, so they behave like stock mounts.

Every mount row of data/collection.tsv gets one tier:

- ground   a stock epic ground mount: +100% speed, Journeyman Riding (150). Its spell copies Amani War Bear (43688).
- flyer    a stock epic flying mount: +280% flight and +100% ground speed, Artisan Riding (300), summoned only where flying mounts can fly (the area check of SPELL_ATTR4_ONLY_FLYING_AREAS, which also asks the server's flying rules, such as mod-fly-in-old-world). Its spell copies Swift Blue Gryphon (32242).
- scaling  the special ones listed in data/scaling.tsv: Apprentice Riding (75), +60% on the ground below Journeyman Riding and +100% from it (this module's script spell_retail_mounts_scaling); a scaling row of kind "flyer" also flies like retail's mounts through wow-mod-retail-pets' flyer script (+150% with Expert, +280% with Artisan Riding, where flying mounts can fly). Its spell copies Amani War Bear (43688).

The row's kind ("mount" or "flyer", from the collection) picks ground or flyer unless the id is in data/scaling.tsv. build_items.py builds the spells and items from these rules; retier_sql.py applies the same rules to the module's SQL when the client patch tools are not at hand.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SCALING = os.path.join(HERE, "..", "data", "scaling.tsv")

SKILL_RIDING = 762
RIDING_APPRENTICE, RIDING_JOURNEYMAN, RIDING_ARTISAN = 75, 150, 300

SPELL_GROUND = 43688  # Amani War Bear: mounted aura (effect 0) and +100% mounted speed (effect 1)
SPELL_FLYER = 32242   # Swift Blue Gryphon: mounted aura (effect 0), +280% flight (effect 1), +100% mounted speed (effect 2)

FLYER_SCRIPT = "spell_retail_pets_flyer"        # wow-mod-retail-pets: flight by riding skill
SCALING_SCRIPT = "spell_retail_mounts_scaling"  # this module: +60% ground speed below Journeyman Riding

# The Spell.dbc fields where Swift Blue Gryphon differs from Amani War Bear, other than the fields build_items.py sets on every row (id, creature, visual, icon, strings). Read from the stock 3.3.5a Spell.dbc (build 12340) on 2026-12-19; build_items.py checks it against the patch it builds on.
#   8 AttributesEx4 (SPELL_ATTR4_ONLY_FLYING_AREAS), 11 AttributesEx7, 32 AuraInterruptFlags, 73 Effect[2] (apply aura), 76 EffectDieSides[2], 81 EffectBasePoints[1], 82 EffectBasePoints[2], 88 EffectImplicitTargetA[2] (caster), 96 EffectApplyAuraName[1] (mounted flight speed), 97 EffectApplyAuraName[2] (mounted speed), 231 EffectBonusMultiplier[2] (1.0)
FLYER_FROM_GROUND = {8: 67108864, 11: 512, 32: 128, 73: 6, 76: 1, 81: 279, 82: 99, 88: 1, 96: 207, 97: 32, 231: 1065353216}

TIERS = {
    "ground": dict(spell=SPELL_GROUND, rank=RIDING_JOURNEYMAN, scripts=(), text="Summons and dismisses a rideable %s. This is a very fast mount."),
    "flyer": dict(spell=SPELL_FLYER, rank=RIDING_ARTISAN, scripts=(), text="Summons and dismisses a rideable %s. This is a very fast mount. It can only be summoned where flying mounts can fly."),
    "scaling": dict(spell=SPELL_GROUND, rank=RIDING_APPRENTICE, scripts=(SCALING_SCRIPT,), text="Summons and dismisses a rideable %s. This mount changes its speed depending on your Riding skill."),
    "scaling flyer": dict(spell=SPELL_GROUND, rank=RIDING_APPRENTICE, scripts=(SCALING_SCRIPT, FLYER_SCRIPT), text="Summons and dismisses a rideable %s. This mount changes its speed depending on your Riding skill and can fly where flying mounts can fly."),
}


def load_scaling(path=SCALING):
    """The ids of data/scaling.tsv (columns id and name; the name is only for people)."""
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        return {int(r["id"]) for r in csv.DictReader(f, delimiter="\t") if r.get("id", "").strip()}


def tier_of(kind, row_id, scaling):
    """The tier name of a collection row, or None for a pet."""
    if kind == "pet":
        return None
    if row_id in scaling:
        return "scaling flyer" if kind == "flyer" else "scaling"
    return "flyer" if kind == "flyer" else "ground"


def check_scaling(rows, scaling):
    """Every id of data/scaling.tsv must be a mount of the collection."""
    mounts = {r["id"] for r in rows if r["kind"] != "pet"}
    bad = sorted(scaling - mounts)
    if bad:
        raise SystemExit("data/scaling.tsv: not a mount of the collection: %s" % ", ".join(map(str, bad)))
