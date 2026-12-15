"""Read an installed CK3 game directory into a separate, reviewable candidate."""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.pipeline import ROOT, read, load, save, json_file, js, ids, cached, source, ensure, sha, build

ENGINE = ROOT / "tools/engine"
CFG = load(ROOT / "atlas.json")
KIND = {"C": "culture", "A": "traits", "R": "faith"}[next(iter(CFG["collections"]))]
TASKS = {
    "culture": ["traits/generate", "culture/extract"],
    "traits": ["faith/extract", "traits/generate"],
    "faith": ["faith/extract", "faith/tip_export"],
}


def identify(folder, number):
    game = folder.expanduser().resolve()
    if not (game / "common").is_dir() and (game / "game/common").is_dir():
        game /= "game"
    for sub in [
        "common/traits",
        "common/culture",
        "common/religion",
        "localization/simp_chinese",
        "gfx",
    ]:
        ensure((game / sub).is_dir(), f"Missing CK3 base directory {sub}")
    manifest = game.parents[2] / "appmanifest_1158310.acf" if len(game.parents) > 2 else None
    installed = None
    if manifest and manifest.is_file():
        m = re.search(r'"buildid"\s*"(\d+)"', read(manifest))
        if m:
            installed = m[1]
    if number and installed:
        ensure(str(number) == installed, "Provided Build differs from the local Steam manifest")
    active = installed or number
    ensure(
        active and re.fullmatch(r"\d+", str(active)), "Missing Steam manifest. Provide --build NUMBER"
    )
    return game, str(active)


def call_reader(name, game, number, work):
    script = ENGINE / (name + ".py")
    stage = work / name.split("/")[0] if "/" in name else work
    stage.mkdir(exist_ok=True, parents=True)
    env = dict(
        os.environ,
        CK3_GAME=str(game),
        ATLAS_STAGE=str(stage),
        ATLAS_BUILD=number,
        PYTHONHASHSEED="0",
        PYTHONPATH=str(ENGINE),
        PYTHONDONTWRITEBYTECODE="1",
    )
    env.pop("PYTHONOPTIMIZE", None)
    print("Reading", name, flush=True)
    subprocess.run([sys.executable, "-X", "utf8", "-B", str(script)], cwd=stage, env=env, check=True)


def ordered(value, old):
    """Keep stable JSON order, never discard newly parsed fields or replace differing numbers."""
    if isinstance(value, dict):
        old = old if isinstance(old, dict) else {}
        keys = [k for k in old if k in value] + [k for k in value if k not in old]
        return {k: ordered(value[k], old.get(k)) for k in keys}
    if isinstance(value, list) and isinstance(old, list):
        return [ordered(x, old[i] if i < len(old) else None) for i, x in enumerate(value)]
    return value


def changes(left, right):
    counts = Counter()
    examples = []

    def visit(a, b, trail):
        if a == b:
            return
        if isinstance(a, dict) and isinstance(b, dict):
            for key in sorted(a.keys() | b.keys()):
                if key not in a or key not in b:
                    kind = "added" if key in b else "removed"
                    counts[kind] += 1
                    if len(examples) < 150:
                        examples.append({"where": "/".join(trail + [key]), "change": kind})
                else:
                    visit(a[key], b[key], trail + [key])
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for i, (x, y) in enumerate(zip(a, b)):
                visit(x, y, trail + [str(i)])
        else:
            counts["changed"] += 1
            if len(examples) < 150:
                examples.append(
                    {"where": "/".join(trail), "before": str(a)[:130], "after": str(b)[:130]}
                )

    visit(left, right, [])
    return {"totals": dict(counts), "sample": examples}


def artwork(game, number, work, current, originals, fresh):
    """Check all selection inputs before reusing the costly layered illustration render."""
    mode = "read"
    if KIND == "culture":
        lock = load(ROOT / "data/rules/art-inputs.json")

        def selected():
            names = {
                p.relative_to(game).as_posix()
                for p in (game / "gfx/interface/icons/culture_tradition").rglob("*.dds")
            }
            names.update(
                n for n in lock["inputs"] if not n.startswith("gfx/interface/icons/culture_tradition/")
            )
            return sorted(names)

        if not fresh and (
            lock["art"] == ids(originals)
            and selected() == sorted(lock["inputs"])
            and all(
                (game / name).is_file() and sha((game / name).read_bytes()) == v
                for name, v in lock["inputs"].items()
            )
        ):
            return {n: originals[i] for n, i in current["images"].items()}, "matched-layer-inputs"
        call_reader("culture/art", game, number, work)
    inputs = load(work / KIND / "art.json")
    if KIND == "faith":
        inputs.update(load(work / KIND / "tipart.json"))
        for k in load(ROOT / "data/rules/illustrations.json"):
            if k not in inputs:
                inputs[k] = "data:image/webp;base64," + originals[current["images"][k]]
        mode = "read-with-special-view-art"
    ensure(
        inputs and all(s.startswith("data:image/webp;base64,") for s in inputs.values()),
        "Invalid artwork",
    )
    return {k: s.split(",", 1)[1] for k, s in inputs.items()}, mode


def map_images(icons, current, originals):
    """Allocate one index per unique WebP. Remap the embedded specialist view as well."""
    out = []
    slots = {}

    def put_asset(s):
        if s not in slots:
            slots[s] = len(out)
            out.append(s)
        return slots[s]

    keys = list(dict.fromkeys([*current["images"], *icons]))
    mapped = {k: put_asset(icons[k]) for k in keys if k in icons}

    def inline(m):
        return "@art-" + str(put_asset(originals[int(m[1])])) + "@"

    special = re.sub(r"@art-(\d+)@", inline, current["extra"])
    return mapped, out, special


def dependencies(work):
    index = {}
    for section in ("culture", "traits", "faith"):
        for fn in ("sources.json", "source.json", "art-sources.json", "tip_sources.json"):
            path = work / section / fn
            if path.is_file():
                index.update(load(path))
    index.update(load(work / "resolved-sources.json"))
    return dict(sorted(index.items()))


def get(args):
    game, number = identify(args.game, args.build)
    target = args.output.resolve()
    if (
        target == ROOT
        or target.is_relative_to(game)
        or game.is_relative_to(target)
        or ROOT.is_relative_to(target)
    ):
        raise ValueError("Choose a separate staging folder outside the game")
    if target.is_relative_to(ROOT) and not target.is_relative_to(ROOT / "work"):
        raise ValueError("Inside this repository write only to work/")
    if target.exists() and any(target.iterdir()):
        raise ValueError("Output already exists. Use a new empty directory to keep the previous report.")
    cfg, old, originals = source(ROOT)
    work = target / "raw"
    for task in TASKS[KIND]:
        call_reader(task, game, number, work)
    call_reader("finalize", game, number, work)
    data = ordered(load(work / "atlas.json"), old["data"])
    ensure(str(data["build"]) == number, "Source version does not match")
    icons, mode = artwork(game, number, work, old, originals, args.fresh_art)
    mapped, full, special = map_images(icons, old, originals)
    tips = ordered(load(work / "faith/tips.json"), old["tips"]) if KIND == "faith" else None
    payload = dict(data=data, images=mapped, extra=special, tips=tips)
    delta = changes(old, payload)
    short = cached(ROOT, full, args.reencode, args.channel)
    baseids = set(ids(originals))
    report = {
        "source_build": number,
        "prior_build": cfg["game_build"],
        "atlas": KIND,
        "data_changes": delta,
        "art_mode": mode,
        "new_images": len(set(ids(full)) - baseids),
        "removed_images": len(baseids - set(ids(full))),
        "source_files": len(dependencies(work)),
        "same_records": payload == old,
        "same_art": full == originals,
        "reader_steps": TASKS[KIND] + ["finalize"],
    }
    report["counts"] = {k: len(data[k]) for k in cfg["collections"]}
    report["rules_requiring_review"] = (
        str(cfg["game_build"]) != number or not report["same_records"] or not report["same_art"]
    )
    cfg["game_build"] = int(number)
    cfg["collections"] = report["counts"]
    target_files = {
        "atlas.json": cfg,
        "data/atlas.json": data,
        "data/icons.json": mapped,
        "assets/full.json": full,
        "assets/webp.json": short,
        "assets/codec.json": list(zip(ids(full), ids(short))),
    }
    if cfg["has_special_view"]:
        target_files.update({"src/special.html": special, "data/tooltips.json": tips})
    for name, value in target_files.items():
        current = ROOT / name
        if name.endswith(".json"):
            if js(load(current)) == js(value):
                save(target / name, current.read_bytes())
            else:
                json_file(target / name, value)
        else:
            save(target / name, value)
    report["files"] = {
        name: {"before": sha((ROOT / name).read_bytes()), "after": sha((target / name).read_bytes())}
        for name in target_files
    }
    report["dist"] = build(target, target / "dist", channel=args.channel)
    json_file(target / "sources.json", dependencies(work))
    json_file(target / "report.json", report)
    print(
        "Build",
        number,
        "counts",
        report["counts"],
        "differences",
        delta["totals"],
        "art",
        mode,
        flush=True,
    )
    print("Review", target / "report.json")
    if args.expect_same:
        ensure(
            report["same_records"] and report["same_art"], "Release baseline differs. Read report.json."
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game", required=True, type=Path, help="CK3 installation or game directory")
    p.add_argument("--build", help="Build number, only needed if Steam manifest is absent")
    p.add_argument("--output", type=Path, default=ROOT / "work" / "candidate")
    p.add_argument(
        "--fresh-art",
        action="store_true",
        help="Regenerate layered art even if its game input hashes match",
    )
    p.add_argument("--reencode", action="store_true", help="Recompress all WebP assets")
    p.add_argument("--channel", default="chrome")
    p.add_argument(
        "--expect-same",
        action="store_true",
        help="Fail if the extracted version does not match the checked-in release",
    )
    get(p.parse_args())
