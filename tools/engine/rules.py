"""Traits and the religion of the holder and the observer."""

from collections import Counter

from api_common import N, constants, labels_for, load, project, stage, tables

terr = dict(
    forest="森林",
    taiga="针叶林",
    coast="沿海",
    hills="丘陵",
    desert="沙漠",
    desert_mountains="沙漠山地",
    drylands="旱地",
    farmlands="农田",
    floodplains="洪泛平原",
    jungle="丛林",
    mountains="山地",
    oasis="绿洲",
    terraced_hills="梯田丘陵",
    wetlands="湿地",
    plains="平原",
    steppe="草原",
)


def terrains(keys):
    return "、".join(terr[k] for k in keys)


def rebuild():
    a = load(stage / "traits/data.json")
    for m, n in labels_for(a["M"]).items():
        a["M"][m]["n"] = n
    db = {"A": tables("common/traits"), "F": tables("common/religion/tenet_types")}
    scope = {}
    for k, v in db["A"].items():
        if v.node("trait_exclusive_if_realm_contains"):
            scope[k] = v.vals("trait_exclusive_if_realm_contains")
    print("acquisition", scope)
    roman = a["B"]
    scale = {}
    vdefs = {}
    for code, grp in [
        ("T", db["F"]),
        ("D", tables("common/religion/doctrine_types")),
        ("R", tables("common/religion/religion_types")),
    ]:
        for k, v in grp.items():
            rows = []
            if k not in roman[code]:
                continue
            for section, sign in [("virtues", 1), ("sins", -1)]:
                for key, ent, li, op in v.node("traits").node(section):
                    ratio = float(ent.first("scale", "1")) if isinstance(ent, N) else float(ent or 1)
                    weight = float(ent.first("weight", "1")) if isinstance(ent, N) else 1
                    rows.append([key, sign, weight, ratio])
                    if ratio != 1:
                        scale[k, key] = ratio
            if rows:
                vdefs[k] = rows
    print(
        "virtue definitions",
        len(vdefs),
        "scale",
        len(scale),
        Counter(r[3] for row in vdefs.values() for r in row),
    )
    r = {"base": constants(), "virtues": vdefs, "acquisition": scope}
    for k in ("depressed_genetic", "lunatic_genetic", "possessed_genetic", "early_great_pox"):
        v = a["A"][k]
        for row in v["desc"]:
            row[1] = row[1].replace("该信仰", "该角色")
    for k, land in r["acquisition"].items():
        a["A"][k]["assignment"] = terrains(land)
    roman = load(project / "data/rules/roman1066.json")
    if Counter(x[0] for x in roman.values()) != {1: 7, -1: 7} or not set(roman) <= set(a["A"]):
        raise ValueError("Review the bookmark data in roman1066.json")
    for x in r["virtues"].values():
        for tid, sg, _, __ in x:
            rec = a["A"][tid]
            rec.setdefault("evaluations", [])
            if sg not in rec["evaluations"]:
                rec["evaluations"].append(sg)
    a["reading"] = {"base": r["base"], "virtues": r["virtues"], "roman": roman}
    return a
