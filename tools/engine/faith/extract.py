import base64
import hashlib
import io
import os
import re
from collections import Counter, defaultdict

from ck import (
    D,
    F,
    G,
    H,
    L,
    N,
    R,
    S,
    T,
    Y,
    g,
    loc,
    origin,
    parse,
    raw,
    read,
    rel,
    save,
    sources,
)
from PIL import Image

build = os.environ["ATLAS_BUILD"]
for p in [
    *rel.rglob("*.info"),
    g / "history/faiths/_faith_history.info",
    g / "gui/window_faith.gui",
    g / "gui/window_rite_creation.gui",
]:
    read(p)
for m in (H,):
    for v in m.values():
        v.path = v.path.replace("common/religion/../../", "")
numbers = {}
for p in (g / "common/script_values").glob("*.txt"):
    txt = read(p)
    for k, v in re.findall(r"(?m)^([\w.]+)\s*=\s*([+-]?[\d.]+)\s*(?:#.*)?$", txt):
        numbers[k] = float(v)

numbers.update({"medium_scheme_phase_duration_bonus_value": -20})


def num(a):
    try:
        return float(a)
    except:
        return numbers.get(str(a))


def fmt(v, pct=False, sign=False):
    a = num(v)
    if a is None:
        return str(v)
    return ("+" if sign and a > 0 else "") + ("%g" % (a * 100 if pct else a)) + ("%" if pct else "")


formats = {
    k: v
    for p in (g / "common/modifier_definition_formats").glob("*.txt")
    for k, v, *_ in parse(read(p), p)
    if isinstance(v, N)
}
images = {}
missing = defaultdict(Counter)


def img(key, group, tries, sz=112):
    for name in tries:
        if not name or not isinstance(name, str):
            continue
        p = g / "gfx/interface/icons" / group / (name + ".dds")
        if not p.is_file():
            continue
        q = group + "/" + name
        if q in images:
            return q
        b = p.read_bytes()
        sources[p.relative_to(g).as_posix()] = hashlib.sha256(b).hexdigest()
        a = Image.open(io.BytesIO(b))
        a.thumbnail((sz, sz), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        a.save(out, "WEBP", quality=90, method=4)
        images[q] = "data:image/webp;base64," + base64.b64encode(out.getvalue()).decode()
        return q
    missing["img"][group + " " + key] += 1
    return ""


legend = {
    "by_god_alone": "唯有上帝",
    "legacy_of_persia": "波斯遗产",
    "the_northern_lords": "北境群雄",
    "all_under_heaven": "天下一家",
}
flags = dict(
    zip(
        "adoptionists_like_ecumenism allows_aunt_nephew_and_uncle_niece_marriage allows_cousin_marriage allows_unrestricted_marriage basic_pilgrimage_rewards believes_in_harmony_with_nature_invisible burial_funeral can_only_be_learned_in_person cereals_forbidden clothes_need_suppressed doctrine_concubines doctrine_monogamy doctrine_polygamy faith_coherence_high faith_coherence_low faith_coherence_normal fish_permitted fish_permitted_temples has_clerical_electors is_eastern_christian_faith is_western_christian_faith lay_clergy leather_permitted meat_forbidden meat_forbidden_temples meat_permitted pacifist sanctify_artifacts_libation special_doctrine_is_christian_faith temple_authority_rabbinic_doctrine temple_authority_toric_doctrine tenet_peace_of_god_personal_coreligionist_war_reluctance tenet_peace_of_god_personal_excommunicate_aggressors".split(),
        "嗣子论派与普世主义的关系判定|允许叔侄及姑侄等旁系婚姻|允许堂表亲结婚|近亲婚姻不设限制|使用基础朝圣奖励|与自然和谐共处的信仰判定|采用土葬传统|仅可当面学习|禁用谷物|不产生衣物需求|允许纳妾|采用单配偶制|采用多配偶制|信仰凝聚程度高|信仰凝聚程度低|信仰凝聚程度普通|允许食用鱼类|神殿允许鱼类供货|设有圣职选举人|东方基督教传统|西方基督教传统|采用世俗神职|允许皮革及毛皮供货|禁止食用肉类|神殿禁止肉类供货|允许食用肉类|和平主义判定|奠酒相关宝物祝圣|基督教信仰识别|拉比权威|托拉权威|对同信仰者发动战争的意愿降低|可针对侵略者执行绝罚的判定".split(
            "|"
        ),
    )
)
manual = {
    "trait_track_creditor_xp_gain_mult": "债权人特质路线经验",
    "tolerance_advantage_mod": "宽容优势修正",
    "child_health": "儿童健康",
    "health": "健康",
    "enemy_hostile_scheme_success_chance_max_add": "敌方敌对计谋成功率上限",
    "enemy_hostile_scheme_success_chance_add": "敌方敌对计谋成功率",
    "monthly_legitimacy_add": "每月正统性",
    "prosperity_growth_factor": "繁荣度增长",
    "different_faith_popular_opinion_mult": "异信仰民众好感",
    "same_faith_different_rite_popular_opinion_add": "同信仰不同礼仪民众好感",
    "same_rite_popular_opinion_add": "同礼仪民众好感",
    "cultural_head_fascination_mult": "文化领袖的文化偏好进度",
    "advantage_against_coreligionists": "对抗同信仰者的优势",
    "character_spiritual_fulfillment_gain_mult": "心灵满足获取",
    "ai_war_chance": "电脑角色开战意愿",
    "ai_war_cooldown": "电脑角色战争冷却",
    "minority_different_faith_opinion": "异信仰少数群体好感",
    "minority_opinion": "少数群体好感",
    "minority_tax_contribution_mult": "少数群体税收贡献",
    "build_speed": "建筑建造时间",
    "build_gold_cost": "建筑建造花费",
    "holding_build_speed": "地产建造时间",
    "holding_build_gold_cost": "地产建造花费",
    "negate_health_penalty_add": "抵消健康惩罚",
    "negate_fertility_penalty_add": "抵消生育力惩罚",
    "negate_prowess_penalty_add": "抵消勇武惩罚",
}
prefixes = dict(
    zip(
        "desert_mountains desert hills terraced_hills jungle forest taiga mountains church_holding temple_citadel_holding clan_government feudal_government nomad_government republic_government tribal_government wanua_government diplomacy intrigue stewardship learning lifestyle_hunter lifestyle_mystic lifestyle_reveler lifestyle_scholar trait_track_artisan trait_track_caravaneer study_faith learn_language courting seduce".split(),
        "沙漠山地 沙漠 丘陵 梯田丘陵 丛林 森林 针叶林 山地 神殿 寺庙城塞 氏族制 封建制 游牧制 共和制 部落制 村社制 外交 谋略 管理 学识 猎人 神秘主义者 狂欢者 学者 工匠 商队领袖 研究信仰 学习语言 求爱 勾引".split(),
    )
)
suffix = {
    "_sell_price_mult": "售价",
    "_production_mult": "产量",
    "_xp_gain_mult": "经验获取",
    "_advantage": "优势",
    "_attrition_mult": "损耗",
    "_construction_gold_cost": "建造花费",
    "_holding_construction_gold_cost": "地产建造花费",
    "_levy_size": "征召兵规模",
    "_travel_danger": "旅行危险",
    "_min_combat_roll": "最低战斗掷骰",
    "_holding_build_speed": "地产建造时间",
    "_holding_build_gold_cost": "地产建造花费",
    "_district_build_gold_cost": "建造花费",
    "_build_gold_cost": "建筑建造花费",
    "_build_speed": "建筑建造时间",
    "_vassal_opinion": "封臣好感",
    "_opinion_same_faith": "同信仰者好感",
    "_scheme_phase_duration_add": "计谋阶段时长",
    "_lifestyle_xp_gain_mult": "生活方式经验",
    "_schemes_add": "计谋数量上限",
}


def replace_loc(s, depth=0):
    if depth > 7:
        return ""

    def take(k):
        if k in loc:
            if k in origin:
                used.add(origin[k])
            return replace_loc(raw(k), depth + 1)
        return ""

    def first(keys):
        return next((take(k) for k in keys if k in loc), "")

    def mark(x):
        a = x[1].split("|")[0].strip()
        vals = re.findall(r"'([^']*)'", a)
        for needle, name in [
            ("PamCanonizeVenerateVerb", "封圣"),
            ("PamVenerateObjectTitle", "圣人"),
            ("GetClericalRegion", "教区"),
            ("KnightCulture", "骑士"),
            ("lifestyle_traveler", "旅行者"),
            ("GetSuzerain", "宗主关系"),
            ("hajjaj", "朝觐者"),
            ("(int32)2", "敌对"),
            ("(int32)3", "邪恶"),
            ("Bishop", "主教"),
            ("PantheonTerm", "诸神"),
            ("ReligiousText", "经文"),
            ("PositiveAfterLife", "天国"),
            ("CoronationRequiresArtifact", "加冕宝物"),
        ]:
            if needle in a:
                return name
        if a.startswith("Glossary(") and vals:
            return vals[0]
        if a.startswith("Concept(") and len(vals) > 1:
            return vals[-1]
        if "ScriptValue(" in a and vals:
            k = vals[-1]
            if k == "medium_dynasty_prestige_gain":
                return "基础 75（随时代调整）"
            if k in numbers:
                return fmt(k, "%" in x[1])
            missing["script"][a] += 1
            return "相应数值"
        if a.startswith(("SelectLocalization", "AddLocalizationIf")):
            return "（依扩展规则）" + first([v for v in vals if v != "blank_line" and v in loc])
        if a.startswith(("ROOT.", "FAITH.")):
            if "HighGod" in a:
                return "主神"
            if "Adherent" in a:
                return "信徒"
            if "Priest" in a:
                return "祭司"
            if "Head" in a:
                return "信仰领袖"
            if "Name" in a:
                return "该信仰"
            missing["dynamic"][a] += 1
            return "相应对象"
        if vals:
            k = vals[0]
            ans = first(
                [
                    "trait_" + k,
                    k,
                    k + "_name",
                    "building_type_" + k,
                    "activity_" + k,
                    k + "_scheme",
                    "terrain_" + k,
                    "scheme_" + k,
                ]
            )
            if ans:
                return ans
        if "_i" == a[-2:]:
            return ""
        ans = first(["game_concept_" + a.lower(), a])
        if ans:
            return ans
        missing["concept"][a] += 1
        return "〈" + a + "〉"

    def dollar(m):
        k = m[1].split("|")[0]
        if k in loc:
            return take(k)
        if k in numbers:
            return fmt(k)
        missing["dollar"][k] += 1
        return "〈" + k + "〉"

    s = re.sub(r"\$([^$\n]+)\$", dollar, s)
    s = re.sub(r"\[([^\]]+)\]", mark, s)
    s = re.sub(r"@[a-zA-Z0-9_]+!|#!|#[\w:;,.%-]+ *", "", s)
    return s.replace("\\n", "\n").replace('\\"', "“").strip()


used = set()


def tr(*keys):
    for k in keys:
        if isinstance(k, str) and k in loc:
            if k in origin:
                used.add(origin[k])
            s = replace_loc(loc[k])
            if s:
                return s
    return ""


def title(k, v=None):
    key = v.first("name") if v else ""
    return tr(key, k + "_name", k) if k in T or k in D or k in G else tr(key, k, k + "_name")


def desc(k, v):
    return tr(v.first("desc"), k + "_desc", k + "_default_desc")


def modname(k):
    if k in manual:
        return manual[k]
    name = tr("MOD_" + k.upper())
    if name:
        return name
    for tail, label in sorted(suffix.items(), key=lambda a: -len(a[0])):
        if k.endswith(tail):
            part = k[: -len(tail)].removeprefix("monthly_").removeprefix("max_")
            h = prefixes.get(part) or tr(
                part, part + "_name", "building_type_" + part, "district_" + part
            )
            if h:
                return h + label
    missing["modifier"][k] += 1
    return "〈" + k + "〉"


def mods(z):
    out = []
    for k, v, l, _ in z:
        if k in ("name", "is_good"):
            continue
        f = formats.get(k, N())
        pct = f.first("percent") == "yes"
        val = "是" if v == "yes" else fmt(v, pct, True)
        if f.first("already_percent") == "yes":
            val += "%"
        if f.first("suffix") == "MOD_MONTHLY_POSTFIX" or k.startswith("monthly_") and not pct:
            val += "／月"
        if "_duration_add" in k:
            val += " 天"
        out.append([modname(k), val, k, f.first("color") == "bad", f.first("hidden") == "yes"])
    return out


for k, v in list(numbers.items()):
    if k.endswith("_value"):
        numbers.setdefault(k[:-6] + "_gain", v)
for k in (
    "easier_to_convert_faith_in_mountains_bonus",
    "promote_culture_easier_to_convert_culture_in_same_faith_mountains_bonus",
):
    if k + "_root_value" in numbers:
        numbers[k + "_loc_control"] = 100 * numbers[k + "_root_value"]
for k, j in [
    (
        "celestial_hierarchy_religious_relations_percentage_loc",
        "celestial_hierarchy_religious_relations_percentage_value",
    ),
    ("pam_scholasticism_adult_education_discount_loc", "pam_scholasticism_adult_education_cost_mult"),
]:
    if j in numbers:
        numbers[k] = 100 * ((1 - numbers[j]) if "scholasticism" in j else numbers[j])
numbers.update(
    {
        "taiga_high_danger_reduction": -55,
        "mountains_medium_danger_reduction": round(65 * (-2 / 3) + 1, 2),
        "desert_mountains_medium_danger_reduction": round(65 * (-2 / 3) + 1, 2),
        "harder_to_convert_faith_away_in_mountains_malus_loc_control": -75,
        "conversion_syncretic_with_religion_malus_efficancy_procentage": 0.75,
    }
)
suffix.update(
    {"_buy_price_mult": "买价", "_tax_mult": "税收", "_prosperity_growth_factor": "繁荣度增长"}
)
prefixes["trade_category_all"] = "所有商品"
loc["EFFECT_LIST_BULLET"] = ""
manual.update(
    {
        "study_faith_scheme_phase_duration_add": "研究信仰计谋阶段时长",
        "learn_language_scheme_phase_duration_add": "学习语言计谋阶段时长",
    }
)
catNames = {
    "main_group": "核心教义",
    "marriage": "婚姻",
    "crimes": "罪行",
    "clergy": "神职",
    "special": "特殊教义",
    "precepts": "戒律",
    "not_creatable": "固有规则",
}


def uniq(xs):
    return list(dict.fromkeys(x for x in xs if x))


def source(v):
    return v.path + ":" + str(v.line)


def traits(v):
    return [
        [
            [
                tr("trait_" + k, k, "trait_" + k + "_name") or k,
                scale.first("scale", "1") if isinstance(scale, N) else "1",
                scale.first("weight", "") if isinstance(scale, N) else "",
            ]
            for k, scale, *_ in v.node("traits").node(f)
        ]
        for f in ("virtues", "sins")
    ]


def slim(n):
    return [[k, slim(v) if isinstance(v, N) else v, op] for k, v, l, op in n]


def base(k, n):
    return dict(n=title(k, n), desc=desc(k, n), src=source(n))


def parameter(k):
    text = tr("doctrine_parameter_" + k) or flags.get(k)
    if text:
        return text
    for pref in ("christian", "islamic", "eastern", "unreformed", "jewish", "sinitic"):
        if k.startswith(pref + "_syncretic_"):
            return (
                dict(
                    christian="基督教",
                    islamic="伊斯兰教",
                    eastern="东方宗教",
                    unreformed="未改革信仰",
                    jewish="犹太教",
                    sinitic="华夏宗教",
                )[pref]
                + "融合法则"
                + ("（发起方）" if k.endswith("actor") else "（接收方）")
            )
    missing["para"][k] += 1
    return ""


def explicit_conflicts(n):
    out = []
    for k, v, *_ in n.node("can_pick"):
        if k not in ("custom_description", "custom_tooltip", "NOR", "NOT"):
            continue
        for a, z, *_ in v if k.startswith("custom") else [(k, v)]:
            if a not in ("NOT", "NOR") or not isinstance(z, N):
                continue
            for x, y, *_ in z:
                if (
                    x.startswith(("tenet:", "doctrine:"))
                    and isinstance(y, N)
                    and y.first("is_in_list") in ("selected_doctrines", "selected_tenets")
                ):
                    out.append(x.split(":")[1])
    return uniq(out)


def details(k, n, ist):
    a = base(k, n)
    a["doc"] = not ist
    a["grp"] = n.first("doctrine_group_type")
    a["category"] = G[a["grp"]].first("category") if not ist else ""
    a["dlc"] = n.first("requires_dlc_flag")
    a["hidden"] = n.first("visible") == "no"
    a["art"] = (
        img(k, "faith_tenets", [n.first("icon"), k])
        if ist
        else img(k, "faith_doctrines", [n.first("icon"), k, a["grp"]])
        or img(k, "faith_doctrine_groups", [a["grp"]])
    )
    a["traits"] = traits(n)
    a["fx"] = {
        f: mods(n.node(f))
        for f in ["character_modifier", "personal_tenet_modifier", "county_modifier", "clergy_modifier"]
        if n.node(f)
    }
    a["params"] = {
        f: [[i, parameter(i)] for i in n.node(f).names()]
        for f in ("parameters", "personal_tenet_parameters")
        if n.node(f)
    }
    a["sp"] = slim(n.node("special_parameters"))
    a["cost"] = slim(n.node("piety_cost"))
    a["gates"] = {
        f: slim(n.node(f)) for f in ("can_pick", "can_pick_as_personal_tenet", "is_shown") if n.node(f)
    }
    a["conf"] = explicit_conflicts(n)
    a["names"] = uniq(
        tr(v)
        for t, v, *_ in n.node("name").nested()
        if t == "desc" and isinstance(v, str) and tr(v) != a["n"]
    )
    a["langs"] = {
        b: tr(k + "_" + b + "_name")
        for b in ["latin", "greek", "default", "irish", "armenian", "ethiopic"]
        if raw(k + "_" + b + "_name")
    }
    a["histText"] = tr(k + "_historical_desc")
    a["div"] = n.first("divergence") or n.first("divergence_multiplier")
    return a


def switches(n):
    return [
        [z.first("requires_dlc_flag"), z.first("tenet"), z.first("fallback_tenet")]
        for z in n.all("tenet_selection_pair")
    ]


def faith(k, n):
    a = base(k, n)
    det = n.node("faith_details")
    a.update(
        parent=det.first("religion"),
        main=n.first("main_rite"),
        head=det.first("religious_head") or det.first("head_of_rite"),
        origin=n.first("origin"),
        hist=n.first("historical") == "yes",
        sites=n.vals("holy_sites"),
        great=n.vals("eminent_holy_sites"),
        t=n.vals("tenets"),
        d=n.vals("doctrines"),
        switch=switches(n),
        art=img(k, "faith", [det.first("icon"), k]),
    )
    a["head"] = tr(a["head"]) if a["head"] else ""
    return a


def rite(k, n):
    a = base(k, n)
    a.update(
        parent=n.first("faith"),
        t=n.vals("tenets"),
        d=n.vals("doctrines"),
        switch=switches(n),
        convert=n.first("convert") != "no",
        hist=n.first("history") == "yes",
        create=n.first("create") != "no",
        founder=tr(n.first("founder")),
        cultures=[tr(i) for i in n.vals("cultures")],
        art=img(k, "faith", [n.first("icon"), k]),
    )
    return a


def religion(k, n):
    a = base(k, n)
    fam = n.node("religion_details").first("family")
    a.update(
        family=tr(fam),
        familyId=fam,
        d=uniq(n.all("doctrine")),
        traits=traits(n),
        pagan=n.first("pagan_roots") == "yes",
    )
    return a


def history():
    h = []
    for k, n in H.items():
        for date, z, line, op in n:
            if not isinstance(z, N):
                continue
            m = dict(
                date=date,
                id=k,
                main=z.first("main_rite"),
                created=z.first("created"),
                head=tr(z.first("religious_head")),
                known=z.vals("known"),
                permitted=z.vals("permitted"),
                prohibited=z.vals("prohibited"),
                rites=[],
                src=n.path + ":" + str(line),
            )
            for i, b, ln, _ in z.node("rites"):
                m["rites"].append(
                    dict(
                        id=i,
                        enabled=b.first("enabled"),
                        sets=[[t.vals("dlc_feature"), t.vals("tenets")] for t in b.all("tenet_setup")],
                        d=b.vals("doctrines"),
                        src=n.path + ":" + str(ln),
                    )
                )
            h.append(m)
    return sorted(h, key=lambda x: list(map(int, x["date"].split("."))))


if __name__ == "__main__":
    data = dict(
        build=build,
        T={k: details(k, n, True) for k, n in T.items()},
        D={k: details(k, n, False) for k, n in D.items()},
        F={k: faith(k, n) for k, n in F.items()},
        R={k: religion(k, n) for k, n in R.items()},
        L={k: rite(k, n) for k, n in L.items()},
        G={
            k: dict(
                n=title(k, n),
                cat=catNames[n.first("category")],
                lock=slim(n.node("is_available_on_create")),
                src=source(n),
            )
            for k, n in G.items()
        },
        H=history(),
        S={
            k: dict(
                n=tr("holy_site_" + k + "_name"),
                county=tr(n.first("county")),
                place=tr(n.first("barony")),
                src=source(n),
            )
            for k, n in S.items()
        },
        dlc=legend,
        nums={
            k: v
            for k, v in numbers.items()
            if k.startswith(("faith_tenet", "faith_doctrine", "faith_changed", "faith_unchanged"))
        },
        Y={k: tr(k) for k in Y},
    )
    for k, v in data["F"].items():
        if not v["art"] and v["main"]:
            v["art"] = data["L"][v["main"]]["art"]
    for k, v in data["L"].items():
        if not v["art"]:
            v["art"] = data["F"][v["parent"]]["art"]
    for k, v in data["R"].items():
        v["art"] = next((i["art"] for i in data["F"].values() if i["parent"] == k and i["art"]), "")
    for k, v in data["F"].items():
        if not v["desc"]:
            v["desc"] = tr(k + "_religion_desc", k + "_adherent_desc")
    data["dlc"] = {
        "by_god_alone": "By God Alone",
        "all_under_heaven": "All Under Heaven",
        "the_northern_lords": "Northern Lords",
        "legacy_of_persia": "Legacy of Persia",
    }
    data["paramNames"] = {
        k: parameter(k)
        for k in (
            "christian_syncretic_actor",
            "unreformed_syncretic_actor",
            "jewish_syncretic_actor",
            "islamic_syncretic_actor",
            "sinitic_syncretic_actor",
            "eastern_syncretic_actor",
        )
    }
    for p in used:
        read(p)
    save("atlas.json", data)
    save("art.json", images)
    save("sources.json", sources)
    save("gaps.json", missing)
    print(
        "counts",
        [
            (
                x,
                len(data[x]),
                sum(not i["n"] for i in data[x].values()),
                sum(not i.get("art") for i in data[x].values()),
            )
            for x in "TDFRL"
        ],
    )
    print("gaps", [(k, len(a)) for k, a in missing.items()])
