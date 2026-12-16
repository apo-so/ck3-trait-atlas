"""Shared offline packaging, HTML decoding and content-addressed artwork cache."""

from pathlib import Path
import base64
import json
import gzip
import re
import hashlib
from .encode_art import reencode

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return Path(p).read_text(encoding="utf-8-sig")


def load(p):
    return json.loads(read(p))


def js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def save(p, value):
    dest = Path(p)
    dest.parent.mkdir(exist_ok=True, parents=True)
    payload = value if isinstance(value, bytes) else value.encode("utf-8")
    if dest.is_file() and dest.read_bytes() == payload:
        return
    tmp = dest.with_name(dest.name + ".new")
    tmp.write_bytes(payload)
    tmp.replace(dest)


def json_file(p, obj):
    save(p, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ids(images):
    return [sha(base64.b64decode(raw, validate=True)) for raw in images]


def ensure(ok, reason):
    if not ok:
        raise ValueError(reason)


def bind_game_build(html, cfg, special=False):
    """Keep v0.1.1 review copies reproducible; bind newer readers to the data build."""
    if cfg["version"] in {"v0.1.0", "v0.1.1"}:
        return html
    number = str(cfg["game_build"])
    ensure(number.isdecimal(), "Expected a numeric game build")
    html, count = re.subn(r"(?<=Build )\d+", number, html)
    ensure(count == 1, "Expected one reader build label")
    if special:
        html, count = re.subn(r'(?<=const D=\{"build":")\d+(?=")', number, html)
        ensure(count == 1, "Expected one special-view build field")
    return html


def source(folder):
    folder = Path(folder)
    cfg = load(folder / "atlas.json")
    atlas = load(folder / "data/atlas.json")
    tips = load(folder / "data/tooltips.json") if cfg["has_special_view"] else None
    extra = read(folder / "src/special.html") if cfg["has_special_view"] else ""
    if extra:
        extra = bind_game_build(extra, cfg, special=True)
    packet = dict(data=atlas, images=load(folder / "data/icons.json"), extra=extra, tips=tips)
    artwork = load(folder / "assets/full.json")
    ensure(str(atlas["build"]) == str(cfg["game_build"]), "Build and game data disagree")
    ensure(
        {k: len(atlas[k]) for k in cfg["collections"]} == cfg["collections"], "Collection count mismatch"
    )
    ensure(
        set(packet["images"].values()) | set(map(int, re.findall(r"@art-(\d+)@", extra)))
        == set(range(len(artwork))),
        "Missing or unused artwork",
    )
    return cfg, packet, artwork


def cached(folder, full, force=False, channel="chrome"):
    """Never match previous art by slot number alone. A modified input must invalidate its cache."""
    cache = {}
    directory = folder / "assets"
    if not force and (directory / "webp.json").is_file() and (directory / "codec.json").is_file():
        packed = load(directory / "webp.json")
        mapping = load(directory / "codec.json")
        ensure(len(packed) == len(mapping), "Artwork cache length mismatch")
        for entry, blob, check in zip(mapping, packed, ids(packed)):
            ensure(entry[1] == check, "Compressed artwork checksum mismatch")
            cache[entry[0]] = blob
    hashes = ids(full)
    missing = {h: x for h, x in zip(hashes, full) if h not in cache}
    if missing:
        cache.update(zip(missing, reencode(list(missing.values()), channel)))
    return [cache[h] for h in hashes]


def pack(data):
    packet = bytearray(gzip.compress(js(data).encode("utf-8"), compresslevel=9, mtime=0))
    packet[9] = 255
    return base64.b64encode(packet).decode("ascii")


def replace_once(html, marker, value):
    ensure(html.count(marker) == 1, "Missing or duplicated marker " + marker[:52])
    return html.replace(marker, value, 1)


FULL_DATA = '<script id="reader-data" type="application/json">'
LITE_DATA = '<script id="reader-data" type="application/octet-stream">'
ART = '<script id="reader-art" type="application/json">'


def render_full(folder, packet, assets):
    html = bind_game_build(read(ROOT / "src/page.html"), load(Path(folder) / "atlas.json"))
    html = replace_once(html, LITE_DATA, FULL_DATA)
    html = replace_once(html, " · 轻量版</title>", " · 完整版</title>")
    app = read(ROOT / "src/load-full.js") + read(ROOT / "src/app.js")
    for name, text in [
        ("STYLE", read(ROOT / "src/style.css")),
        ("PACK", js(packet).replace("<", "\\u003c")),
        ("ART", js(assets)),
        ("APP", app),
    ]:
        html = replace_once(html, "{{" + name + "}}", text)
    return html


def field(html, name):
    ensure(html.count(name) == 1, "Missing or duplicated embedded field")
    return html.split(name, 1)[1].split("</script>", 1)[0]


def unpack(html):
    direct = FULL_DATA in html
    content = field(html, FULL_DATA if direct else LITE_DATA)
    raw = content if direct else gzip.decompress(base64.b64decode(content, validate=True))
    return json.loads(raw), json.loads(field(html, ART)), direct


def convert(html, folder=ROOT, force=False, channel="chrome"):
    """Read the supplied full HTML, not a separate snapshot of the atlas data."""
    packet, assets, direct = unpack(html)
    ensure(direct, "Pass the full HTML generated by this version")
    ensure(set(packet["data"]) == set(load(ROOT / "data/atlas.json")), "Wrong atlas or schema")
    small = cached(folder, assets, force, channel)
    encoded = field(html, FULL_DATA)
    html = replace_once(html, FULL_DATA + encoded + "</script>", LITE_DATA + pack(packet) + "</script>")
    html = replace_once(html, ART + field(html, ART) + "</script>", ART + js(small) + "</script>")
    html = replace_once(html, read(ROOT / "src/load-full.js"), read(ROOT / "src/load-lite.js"))
    html = replace_once(html, " · 完整版</title>", " · 轻量版</title>")
    return html


def build(folder, dest, force=False, channel="chrome"):
    folder, dest = Path(folder), Path(dest)
    settings, packet, originals = source(folder)
    full = render_full(folder, packet, originals)
    lite = convert(full, folder, force, channel)
    decoded, new_art, direct = unpack(lite)
    ensure(not direct and decoded == packet, "Lightweight conversion changed gameplay data")
    inventory = {}
    for edition, name, data in [("lite", settings["file"], lite), ("full", settings["full_file"], full)]:
        ensure(Path(name).name == name and name.endswith(".html"), "Invalid file name")
        raw = data.encode("utf-8")
        save(dest / name, raw)
        inventory[edition] = {"file": name, "bytes": len(raw), "sha256": sha(raw)}
    manifest = {
        "game_build": settings["game_build"],
        "release": settings["version"],
        "counts": settings["collections"],
        "artwork": len(originals),
        "editions": inventory,
    }
    json_file(dest / "build-manifest.json", manifest)
    sums = "".join(x["sha256"] + "  " + x["file"] + "\n" for x in inventory.values())
    sums += sha((dest / "build-manifest.json").read_bytes()) + "  build-manifest.json\n"
    save(dest / "SHA256SUMS.txt", sums)
    return manifest
