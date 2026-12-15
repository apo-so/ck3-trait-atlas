"""Helpers for translating installed CK3 data. Never write to the game directory."""

import functools
import hashlib
import json
import os
import re
from pathlib import Path

from ckparse import N, loc, origin, parse

game = Path(os.environ["CK3_GAME"]).resolve()
build = os.environ["ATLAS_BUILD"]
stage = Path(os.environ["ATLAS_STAGE"]).resolve()
project = Path(__file__).resolve().parents[2]


def load(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


def dump(p, v):
    p = Path(p)
    if not p.resolve().is_relative_to(stage):
        raise ValueError(str(p))
    p.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf8")


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


paths = {}


def locget(key):
    if key not in loc:
        return ""
    rel = origin[key].relative_to(game).as_posix()
    if rel not in paths:
        paths[rel] = sha(origin[key])
    return loc[key]


@functools.lru_cache(None)
def src(p):
    f = (game / p).resolve()
    if not f.is_relative_to(game):
        raise ValueError(p)
    b = f.read_bytes()
    paths[p] = hashlib.sha256(b).hexdigest()
    return b.decode("utf-8-sig")


def parsef(p):
    return parse(src(p), game / p)


def srcdir(name):
    for p in sorted((game / name).rglob("*.txt"), key=lambda p: p.as_posix().casefold()):
        yield p.relative_to(game).as_posix()


def pathline(p, n):
    return p + ":" + str(n)


def grouped(p):
    for k, x, n, _ in parsef(p):
        if not k.startswith("@") and isinstance(x, N):
            x.path = p
            x.line = n
            x.source = pathline(p, n)
            yield k, x


@functools.lru_cache(None)
def tables(folder):
    acc = {}
    for p in sorted((game / folder).glob("*.txt")):
        for k, x in grouped(p.relative_to(game).as_posix()):
            if k in acc:
                raise ValueError("Duplicate script key " + k)
            acc[k] = x
    return acc


def normalize(v):
    return int(v) if isinstance(v, float) and v.is_integer() else v


def labels_for(keys):
    fxm = {}
    for m in keys:
        if re.fullmatch(r"trade_category_.*_xp_gain_mult", m):
            n = m.removesuffix("_xp_gain_mult")
            assert "trade_expertise" in locget(m)
            assert locget(n) and "贸易专长" in locget("game_concept_trade_expertise")
            fxm[m] = loc[n] + "贸易专长增加"
        if m in (
            "church_holding_build_speed",
            "church_holding_build_gold_cost",
            "church_holding_holding_build_speed",
            "church_holding_holding_build_gold_cost",
        ):
            assert "[buildings|E]" in locget(m) or "[holding|E]" in locget(m)
            fxm[m] = (
                loc[m]
                .replace("[buildings|E]", "建筑")
                .replace("[holding|E]", "地产")
                .replace("的建造", "建造")
            )
        if m == "tolerance_advantage_mod":
            assert "faith_hostility" in locget("MOD_FAITH_HOSTILITY_ADVANTAGE_MOD")
            fxm[m] = locget("game_concept_faith_hostility") + locget("game_concept_advantage")
    return fxm


def constants():
    defs = parsef("common/defines/00_defines.txt")
    keys = [
        "VIRTUOUS_TRAIT",
        "SINFUL_TRAIT",
        "MALE_ELDERLY_AGE",
        "FEMALE_ELDERLY_AGE",
        "MAX_VIRTUES_SINS",
        "TIME_AT_PEACE_FOR_PIETY",
        "SPIRITUAL_FULFILLMENT_MULT_CORE_TENET",
        "SPIRITUAL_FULFILLMENT_MULT_PERMITTED_TENET",
        "SPIRITUAL_FULFILLMENT_MULT_PERSONAL_TENET",
        "INNOVATION_REGIONAL_PERCENTAGE",
        "INNOVATION_CULTURE_PERCENTAGE_IN_REGION",
    ]
    base = {k: float(v) for k, v, l, op in defs.nested() if k in keys}
    assert len(base) == len(keys), base
    religion = parsef("common/modifiers/00_religion_modifiers.txt")
    for t in ["virtue", "sin"]:
        base[t] = {
            n: float(b)
            for n, b, *_ in religion.node(t + "_owner_modifier")
            if n in ["monthly_piety", "zealot_opinion"]
        }
        assert len(base[t]) == 2
    cut = parsef("common/script_values/99_kurultai_values.txt").node("kurultai_culture_max_value")
    assert cut.first("add") == "learning"
    base["cultureCap"] = int(cut.first("max"))
    base["learningMult"] = int(cut.first("multiply"))
    cv = parsef("common/script_values/00_culture_values.txt")
    for tok in [
        "tradition_base_cost",
        "tradition_unfulfilled_criteria_penalty",
        "tradition_incompatible_ethos_penalty",
    ]:
        node = cv.node(tok)
        assert any(
            z == "culture_head.var:kurultai_culture_variable_value"
            for n, z, *_ in node.nested()
            if n == "subtract"
        )
        base[tok] = float(node.first("value"))
    for k in ["tradition_double_base_cost", "tradition_heritage_discount", "tradition_trait_discount"]:
        assert cv.node(k).first("value") == "tradition_base_cost"
    return base
