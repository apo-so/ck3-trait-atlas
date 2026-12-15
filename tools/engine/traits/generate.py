"""Read trait data from the installed game. Validated on Build 27144411."""

import hashlib
import json
import os
import re

from ckparse import N, db, g, loc, origin, parse, raw, read, root, save, sources
from effects import (
    formats,
    images,
    img,
    manual,
    missing,
    modname,
    num,
    numbers,
    replace_loc,
    tr,
    used,
)
from inventory import A, bs, tracks
from probe import D, T, cl, params, ps

atlas_dir = root.parent / "faith"
build = os.environ["ATLAS_BUILD"]
for p in [
    "common/traits/_traits.info",
    "gui/window_character.gui",
    "gui/shared/cooltip.gui",
    "common/defines/00_defines.txt",
    "common/religion/religion_types/_religion_types.info",
]:
    read(g / p)


# Follow the script value through the trade define and the yearly passive gain trigger.
def trade_gate():
    defs = read(g / "common/defines/00_defines.txt")
    trade = read(g / "common/script_values/gdp_merchant_values.txt")
    triggers = read(g / "common/scripted_triggers/gdp_merchant_triggers.txt")
    yearly = read(g / "common/on_action/yearly_on_actions.txt")
    key = "gdp_merchant_caravaneer_xp_min_markets_value"
    base = int(re.search(r"BASE_MAX_TRADE_MARKETS_ON_ROUTE\s*=\s*(\d+)", defs)[1])
    add = int(
        re.search(
            key
            + r"\s*=\s*\{\s*value\s*=\s*define:NTrade\|BASE_MAX_TRADE_MARKETS_ON_ROUTE\s*add\s*=\s*(\d+)",
            trade,
        )[1]
    )
    months = int(
        re.search(
            r"gdp_merchant_trade_route_grants_caravaneer_xp_trigger\s*=\s*\{\s*age_in_months\s*>=\s*(\d+)\s*num_trade_markets\s*>=\s*"
            + key,
            triggers,
        )[1]
    )
    assert (
        "government_has_flag = government_is_merchant" in yearly
        and "is_adult = yes" in yearly
        and "value = gdp_merchant_yearly_caravaneer_xp_value" in yearly
    )
    numbers[key] = base + add
    return {"markets": base + add, "months": months}


merchant = trade_gate()


def put(keys, values):
    manual.update(zip(keys.split(), values.split("|"), strict=True))


put(
    "health child_health elderly_health negate_health_penalty_add same_opinion opposite_opinion same_opinion_if_same_faith",
    "健康|儿童健康|老年健康|抵消健康惩罚|相同特质好感|相反特质好感|同信仰且特质相同的好感",
)
put(
    "ai_amenity_spending ai_amenity_target_baseline ai_boldness ai_compassion ai_energy ai_greed ai_honor ai_rationality ai_sociability ai_vengefulness ai_zeal ai_war_chance ai_war_cooldown",
    "宫廷舒适度开支倾向|宫廷舒适度目标|勇敢|怜悯|精力|贪婪|荣誉|理性|社交|报复|狂热|发动战争意愿|战争冷却",
)
put(
    "barons_and_minor_landholders_opinion belligerent_opinion character_max_piety_level_add character_spiritual_fulfillment_loss_mult counter_resistance courtly_opinion district_build_gold_cost district_build_speed domicile_build_speed enemy_personal_scheme_success_chance_add feudal_government_opinion glory_hound_opinion glory_hound_same_culture_opinion glory_hound_same_faith_opinion governor_xp_gain_mult greek_opinion norman_opinion owned_hostile_scheme_success_chance_add owned_hostile_scheme_success_chance_max_add owned_personal_scheme_success_chance_max_add parochial_opinion parochial_same_culture_opinion parochial_same_faith_opinion tourney_participant_xp_gain_mult tribal_government_opinion wetlands_supply_limit_mult zealot_opinion",
    "男爵及小领主好感|好战派好感|最高奉献等级|灵性满足损失|克制抗性|宫廷派好感|区划建造花费|区划建造时间|住所建造时间|敌方私人计谋成功率|封建制角色好感|追名逐利者好感|同文化追名逐利者好感|同信仰追名逐利者好感|总督经验获取|希腊人好感|诺曼人好感|敌对计谋成功率|敌对计谋成功率上限|私人计谋成功率上限|地方派好感|同文化地方派好感|同信仰地方派好感|比武大会参赛者经验获取|部落制角色好感|湿地补给上限|狂热派好感",
)
for k, name in zip(
    "archer_cavalry elephant_cavalry heavy_cavalry camel_cavalry light_cavalry".split(),
    "弓骑兵 象骑兵 重骑兵 骆驼骑兵 轻骑兵".split(),
):
    for tail, n in zip(
        "maintenance_mult max_size_add siege_value_add toughness_add toughness_mult damage_mult screen_mult screen_add pursuit_add recruitment_cost_mult".split(),
        "维护费 兵团规模上限 围攻进度 坚韧 坚韧 伤害 掩护 掩护 追击 招募花费".split(),
    ):
        manual[k + "_" + tail] = name + n
for k, n in zip(
    "buddhism confucianism hinduism islam jainism zoroastrianism".split(),
    "佛教 儒教 印度教 伊斯兰教 耆那教 祆教".split(),
):
    manual[k + "_religion_opinion"] = n + "信徒好感"
for k, n in zip(
    "desert desert_mountains drylands forest hills jungle mountains".split(),
    "沙漠 沙漠山地 旱地 森林 丘陵 丛林 山地".split(),
):
    manual[k + "_max_combat_roll"] = n + "最大战斗掷骰"
    manual[k + "_cancel_negative_supply"] = n + "中免除负补给"
manual.update(
    character_spiritual_fulfillment_gain_mult="灵性满足获得",
    character_travel_speed_mult="旅行速度",
    character_travel_safety_mult="旅行安全性",
    diplomacy="外交",
    martial="军事",
    learning="学识",
    intrigue="谋略",
    stewardship="管理",
    prowess="勇武",
    diplomacy_per_prestige_level="每级威望的外交",
    prowess_per_prestige_level="每级威望的勇武",
    stress_loss_per_prestige_level="每级威望的压力损失",
)
plain = {
    "health",
    "elderly_health",
    "child_health",
    "negate_health_penalty_add",
    "same_opinion",
    "opposite_opinion",
    "same_opinion_if_same_faith",
}
modkeys = set(formats) | plain


def number(x):
    if x == "yes":
        return 1
    a = num(x)
    assert a is not None, x
    return round(a, 7)


mods_info = {}


def effect(key, x):
    f = formats.get(key, N())
    v = number(x)
    if f.first("percent") == "yes":
        v = round(v * 100, 6)
    unit = "%" if f.first("percent") == "yes" or f.first("already_percent") == "yes" else ""
    if f.first("suffix") == "MOD_MONTHLY_POSTFIX" or key.startswith("monthly_") and not unit:
        unit += "／月"
    if "_duration_add" in key:
        unit += " 天"
    n = modname(key)
    assert n and "〈" not in n and "_" not in n, (key, n)
    mods_info[key] = dict(
        n=n,
        u=unit,
        rev=f.first("color") == "bad",
        ai=key.startswith("ai_"),
        hidden=f.first("hidden") == "yes",
        yes=x == "yes",
    )
    return [key, v]


def rows(v):
    return [effect(n, x) for n, x, *_ in v if n in modkeys and not isinstance(x, N)]


def branch(v):
    b = []
    for j, node, line, _ in v:
        if j not in ("culture_modifier", "rite_modifier"):
            continue
        assert node.first("parameter") and not (set(node.names()) - modkeys - {"parameter"}), (j, node)
        b.append(
            dict(
                type="c" if j == "culture_modifier" else "r",
                p=node.first("parameter"),
                fx=rows(node),
                line=line,
            )
        )
    return b


def slim(node):
    if not isinstance(node, N):
        return node
    return [[k, op, slim(x)] for k, x, l, op in node]


def clean(s):
    s = re.sub(
        r"\[(ROOT|CHARACTER|This|Character|THIS|SCOPE|ROOT_CHAR)\.[^]]+\]",
        lambda m: "该角色" if any(t in m[0] for t in ["Name", "Herself", "Himself"]) else "",
        s,
    )
    return replace_loc(s).replace("该角色该角色", "该角色").strip()


def text(k):
    if k in origin:
        used.add(origin[k])
    return clean(raw(k))


def art(t):
    s = t.removesuffix(".dds").split("/")[-1]
    return img(s, "traits", [s], 112)


namesSeen = set()
bad = []
no_title = []
descmissing = []


def entries(z, mode):
    if not z:
        return []
    if isinstance(z, str):
        return [[[], z]]
    r = []
    for n, b, *_ in z.node("first_valid") or z:
        if n == "desc":
            r.append([[], b])
        elif n == "triggered_desc":
            r.append([slim(b.node("trigger")), b.first("desc")])
        else:
            raise ValueError((mode, n))
    return r


def icon_choices(k, v):
    data = entries(v.first("icon"), "icon") or [[[], k]]
    assert all(isinstance(t, str) for _, t in data), k
    return [[trig, art(t)] for trig, t in data]


def title_choices(k, v):
    data = entries(v.first("name"), "name") or [[[], "trait_" + k]]
    return [[trig, text(n)] for trig, n in data]


def tooltip(k, v):
    data = entries(v.first("desc"), "desc") or [[[], "trait_" + k + "_desc"]]
    out = []
    for test, t in data:
        if not isinstance(t, str):
            continue
        if "has_variable" in str(test):
            continue
        s = text(t)
        if not s or re.search("[〈〉]|[A-Za-z]+_[a-z]+", s):
            if s:
                bad.append([k, t, s[:140]])
            continue
        out.append([test, s])
    if not out:
        descmissing.append(k)
    return out


opSet = {x.first("opinion_modifier") for v in A.values() for x in v.all("triggered_opinion")}
opinions = {}
for p in sorted((g / "common/opinion_modifiers").rglob("*.txt")):
    rawop = p.read_text("utf-8-sig")
    if not any(re.search(r"(?m)^\s*" + re.escape(k) + r"\s*=", rawop) for k in opSet):
        continue
    for k, o, l, op in parse(read(p), p):
        if k not in opSet:
            continue
        opinions[k] = dict(
            value=number(o.first("opinion", "0")),
            extra=[j for j, x, *_ in o if x == "yes"],
            fields=slim(o),
            source=p.name + ":" + str(l),
        )
assert opSet == opinions.keys(), opSet - opinions.keys()


def traits_data():
    res = {}
    for k, v in A.items():
        names = title_choices(k, v)
        ico = icon_choices(k, v)
        if not names[0][1] or any(not n or "〈" in n for test, n in names):
            no_title.append((k, names[:2]))
        group = v.first("group")
        category = v.first("category") or (
            "education"
            if k.startswith("education_")
            else "congenital"
            if v.first("genetic") == "yes"
            else "physical"
            if v.first("physical") == "yes"
            else "lifestyle"
            if k == "tourney_participant"
            else "other"
        )
        if category == "winter_commander":
            category = "commander"
        info = {
            n: x
            for n, x, *_ in v
            if not isinstance(x, N) and n not in modkeys and n not in ["flag", "icon", "desc", "name"]
        }
        flags = [[x, text("TRAIT_FLAG_DESC_" + x)] for x in v.all("flag")]
        levels = []
        for h, xp in tracks(k, v):
            levels.append(
                dict(
                    k=h,
                    n=text("trait_track_" + h),
                    d=text("trait_track_" + h + "_desc"),
                    steps=[
                        dict(at=number(at), fx=rows(node), more=branch(node), line=l)
                        for at, node, l, _ in xp
                    ],
                )
            )
        op = [{n: x for n, x, *_ in tr} for tr in v.all("triggered_opinion")]
        res[k] = dict(
            n=names[0][1] or text("trait_" + k),
            names=names,
            base=text("trait_" + k),
            ico=ico,
            category=category,
            desc=tooltip(k, v),
            fx=rows(v),
            more=branch(v),
            tracks=levels,
            op=op,
            group=group,
            level=int(v.first("level", "0")),
            opp=v.vals("opposites"),
            meta=info,
            compat={n: x for n, x, *_ in v.node("compatibility")},
            flags=flags,
            line=v.line,
        )
    return res


def boons(z):
    out = []
    for which in ["virtues", "sins"]:
        for k, r, *_ in z.node("traits").node(which):
            out.append(
                [k, -1 if which == "sins" else 1, int(r.first("weight", "1")) if isinstance(r, N) else 1]
            )
    return out


def cultures():
    out = {}
    for k, c in cl.items():
        default = c.vals("traditions") + [
            c.first("ethos"),
            c.first("heritage"),
            c.first("language"),
            c.first("martial_custom"),
            c.first("head_determination"),
        ]
        variants = [
            [
                b.first("requires_dlc_flag"),
                b.first("trait"),
                b.first("fallback_tradition") or b.first("fallback_trait"),
            ]
            for b in c.all("dlc_tradition")
        ]
        out[k] = dict(
            n=tr(k, k + "_name"), base=list(dict.fromkeys(filter(bool, default))), alt=variants
        )
    return out


def belief():
    a = json.loads((atlas_dir / "atlas.json").read_text("utf8"))
    assert a["build"] == build
    r = db("religion_types")
    out = {}
    for typ, fields in {
        "T": "n dlc",
        "D": "n grp",
        "F": "n main parent t switch head hist d",
        "L": "n parent t d switch create hist",
        "R": "n d",
        "G": "n",
    }.items():
        out[typ] = {k: {key: v[key] for key in fields.split()} for k, v in a[typ].items()}
        if typ in "TDR":
            for k, v in out[typ].items():
                v["b"] = boons(dict(T=T, D=D, R=r)[typ][k])
    out["H"] = a["H"]
    out["dlc"] = a["dlc"]
    return out


def make():
    C = cultures()
    faith = belief()
    a = traits_data()
    for k, v in a.items():
        if k.startswith("debug_enable_"):
            v["base"] = v["n"] = "调试 · 允许劫掠" + ("（无限制）" if "without" in k else "（常规限制）")
            v["names"] = [[[], v["n"]]]
            v["desc"] = [[[], "调试条目。游戏百科和统治者设计器默认不列出。"]]
        assert all(v["ico"]) and all(p for _, p in v["ico"])
        assert v["n"] and v["desc"]
        for h in v["tracks"]:
            assert h["n"] and h["steps"]
            q = [i["at"] for i in h["steps"]]
            assert q == sorted(set(q)) and q[-1] <= 100
    assert not no_title
    group_names = {k: tr(k + "_name", k) for k in set(p for vv in ps.values() for p in vv)}
    for k in group_names:
        if k in D:
            tag = faith["D"][k]["grp"]
            group_names[k] = faith["G"][tag]["n"] + " · " + faith["D"][k]["n"]
        if k in T:
            group_names[k] = faith["T"][k]["n"]
        assert not any(c in group_names[k] for c in ["〈", "_"]) and group_names[k], (k, group_names[k])
    assert not params - set(ps)
    clauses = {k: [p for p in vv] for k, vv in ps.items()}
    assert all(v["n"] and "〈" not in v["n"] for v in C.values()), [
        k for k, v in C.items() if not v["n"] or "〈" in v["n"]
    ]
    for test in (
        "MODIFIER_PREVIOUS_LEVELS_APPLY",
        "TRAIT_LEVEL_TRACK_ENTRY_DESC_BASE",
        "TRAIT_LEVEL_TRACK_TT",
    ):
        assert test in loc
        used.add(origin[test])
    data = dict(
        build=build,
        merchant=merchant,
        A=a,
        M=mods_info,
        C=C,
        B=faith,
        P=clauses,
        O=opinions,
        S=group_names,
    )
    for n, illustration in {
        "travel": "ep2_travel_hills",
        "camp": "ep2_travel_bridge",
        "court": "ep3_medi_study",
        "heal": "study_physician",
        "wood": "ep2_hunt_foggy_forest",
        "steppe": "ep2_travel_steppe",
    }.items():
        p = img(n, "../illustrations/event_scenes", [illustration], 920)
        assert p, n
        images["art-" + n] = images.pop(p)
    for n in ["tooltip_frame", "tooltip_bg"]:
        im = img(n, "../skins/christian", [n], 560)
        if im:
            images[n] = images.pop(im)
    for name in [
        "virtue",
        "sin",
        "_frame_education",
        "_frame_lifestyle",
        "_frame_physical_good",
        "_frame_physical_bad",
        "_frame_physical_neutral",
        "_frame_health",
        "_frame_commander",
        "_frame_fame_neutral",
        "_frame_fame_bad",
        "_frame_fame_good",
    ]:
        art(name)
    assert not missing["script"], missing["script"]
    for p in used:
        read(p)
    read(g / "gui/shared/icons.gui")
    data["proof"] = dict(
        count=len(a),
        tracks=sum(len(x["tracks"]) for x in a.values()),
        conditions=len(bs),
        culture=sum(j == "culture_modifier" for k, h, j, t in bs),
        rite=sum(j == "rite_modifier" for k, h, j, t in bs),
        opinion=sum(len(x["op"]) for x in a.values()),
        sources=len(sources),
        steps=sum(len(t["steps"]) for v in a.values() for t in v["tracks"]),
    )
    save("data.json", data)
    save("art.json", images)
    save("sources.json", sources)
    save(
        "report.json",
        dict(
            count=data["proof"],
            missing=missing,
            display_bad=bad,
            op=opinions,
            source_atlas=hashlib.sha256((atlas_dir / "atlas.json").read_bytes()).hexdigest(),
        ),
    )
    print(data["proof"], len(C), len(group_names), len(images), len(mods_info))
    print("dlc", set(x[0] for c in C.values() for x in c["alt"]))
    print("gfx", missing["img"])
    print("conditions", len(clauses))


if __name__ == "__main__":
    make()
