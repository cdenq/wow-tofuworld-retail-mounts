#!/usr/bin/env python3
"""Tofu Worldview: apply the riding tiers of tools/tiers.py to the module's SQL in place, without the client, the spell patch, or the retail cache that build_items.py needs.

    python3 tools/retier_sql.py [--sql data/sql/db-world/mod_retail_collection.sql]

For every mount row it rewrites, from the row's tier: the summon spell's fields that differ between the ground template (Amani War Bear) and the flyer template (Swift Blue Gryphon), its description, the teaching item's RequiredSkillRank, and the whole spell_script_names block. Everything else (creatures, looks, visuals, icons, pets) is kept as it is. Running it again changes nothing. build_items.py writes the same SQL when it runs with --sql.
"""
import argparse
import csv
import os
import re
import sys

import tiers

HERE = os.path.dirname(os.path.abspath(__file__))
COLLECTION = os.path.join(HERE, "..", "data", "collection.tsv")
SQL = os.path.join(HERE, "..", "data", "sql", "db-world", "mod_retail_collection.sql")
F_DESCRIPTION = 170
ITEM_RANK = 11  # RequiredSkillRank in the module's item_template column list
GROUND_VALUES = {i: 0 for i in tiers.FLYER_FROM_GROUND}  # Amani War Bear's values of those fields
GROUND_VALUES.update({81: 99, 96: 32})


def sql_str(s):
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def split_tuple(line):
    """The raw value tokens of one `(v, v, 'text', ...)` line, quotes and escapes kept."""
    body = line.strip().rstrip(",;")
    if not (body.startswith("(") and body.endswith(")")):
        raise ValueError(line[:80])
    body = body[1:-1]
    out, cur, quoted, i = [], [], False, 0
    while i < len(body):
        c = body[i]
        if quoted:
            cur.append(c)
            if c == "\\":
                cur.append(body[i + 1])
                i += 1
            elif c == "'":
                quoted = False
        elif c == "'":
            quoted = True
            cur.append(c)
        elif c == ",":
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    out.append("".join(cur).strip())
    return out


def join_tuple(values, line):
    end = line.rstrip("\n")[-1]
    return "(" + ", ".join(values) + ")" + (end if end in ",;" else "") + "\n"


def signed(v):
    return v - (1 << 32) if v >= 1 << 31 else v


def spell_value(i, v):
    if i == 231:  # EffectBonusMultiplier[2], a float column
        return "1" if v == 1065353216 else "0"
    return str(signed(v))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sql", default=SQL)
    ap.add_argument("--collection", default=COLLECTION)
    args = ap.parse_args()

    with open(args.collection, encoding="utf-8") as f:
        rows = [dict(r, id=int(r["id"])) for r in csv.DictReader(f, delimiter="\t")]
    scaling = tiers.load_scaling()
    tiers.check_scaling(rows, scaling)
    tier = {r["id"]: tiers.tier_of(r["kind"], r["id"], scaling) for r in rows}
    name = {r["id"]: r["name"] for r in rows}

    lines = open(args.sql, encoding="utf-8").readlines()
    out, section, changed, seen_spells, seen_items = [], None, 0, set(), set()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("INSERT INTO `spell_dbc`"):
            section = "spell"
        elif line.startswith("INSERT INTO `item_template`"):
            section = "item"
        elif line.startswith("INSERT INTO") or line.startswith("DELETE") or line.startswith("--"):
            section = None
        if line.startswith("-- Flyers fly by") or line.startswith("-- Scaling mounts (data/scaling.tsv)"):
            # the script block: its comment, DELETE, and INSERTs, up to the blank line
            j = i + 1
            while j < len(lines) and lines[j].strip():
                j += 1
            block = [tiers_comment(), "DELETE FROM `spell_script_names` WHERE `spell_id` BETWEEN 400000 AND 419999;\n"]
            scripts = ["(%d, %s)" % (r["id"], sql_str(s)) for r in rows if tier[r["id"]] for s in tiers.TIERS[tier[r["id"]]]["scripts"]]
            for k in range(0, len(scripts), 500):
                block.append("INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES\n" + ",\n".join(scripts[k:k + 500]) + ";\n")
            if block != lines[i:j]:
                changed += 1
            out.extend(block)
            i = j
            continue
        if section and line.startswith("("):
            values = split_tuple(line)
            row_id = int(values[0])
            t = tier.get(row_id)
            if t:
                new = list(values)
                if section == "spell":
                    seen_spells.add(row_id)
                    want = tiers.FLYER_FROM_GROUND if tiers.TIERS[t]["spell"] == tiers.SPELL_FLYER else GROUND_VALUES
                    for f, v in want.items():
                        new[f] = spell_value(f, v)
                    new[F_DESCRIPTION] = sql_str(tiers.TIERS[t]["text"] % name[row_id])
                else:
                    seen_items.add(row_id)
                    new[ITEM_RANK] = str(tiers.TIERS[t]["rank"])
                if new != values:
                    line = join_tuple(new, line)
                    changed += 1
        out.append(line)
        i += 1

    mounts = {r["id"] for r in rows if tier[r["id"]]}
    if seen_spells != mounts or seen_items != mounts:
        sys.exit("%s: %d mount spells and %d mount items found, the collection has %d mounts" % (args.sql, len(seen_spells), len(seen_items), len(mounts)))
    with open(args.sql, "w", encoding="utf-8", newline="") as f:
        f.writelines(out)
    print("%s: %d lines changed; %d mounts (%s)" % (args.sql, changed, len(mounts), ", ".join("%s %d" % (t, sum(1 for v in tier.values() if v == t)) for t in tiers.TIERS)))


def tiers_comment():
    return "-- Scaling mounts (data/scaling.tsv) change ground speed by riding skill (this module's script); scaling flyers also fly by wow-mod-retail-pets' script.\n"


if __name__ == "__main__":
    main()
