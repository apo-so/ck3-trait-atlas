"""Build the standalone atlas from the checked-in data, WebP thumbnails and UI."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def load(name):
    return json.loads(read(name))


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def encode(payload):
    # Fix gzip mtime and the header's operating-system byte across Python platforms.
    packed = bytearray(gzip.compress(compact(payload).encode("utf-8"), compresslevel=9, mtime=0))
    packed[9] = 255
    return base64.b64encode(packed).decode("ascii")


def build(dest):
    settings = load("atlas.json")
    data = load("data/atlas.json")
    images = load("data/icons.json")
    assets = load("assets/webp.json")
    extra = read("src/special.html") if settings["has_special_view"] else ""
    tips = load("data/tooltips.json") if settings["has_special_view"] else None
    if str(data["build"]) != str(settings["game_build"]):
        raise ValueError("Game build mismatch in atlas.json and data/atlas.json")
    if not all(isinstance(i, int) and 0 <= i < len(assets) for i in images.values()):
        raise ValueError("An icon refers to a missing WebP")
    payload = {"data": data, "images": images, "extra": extra, "tips": tips}
    page = read("src/page.html")
    for key, value in (("STYLE", read("src/style.css")), ("PACK", encode(payload)),
                       ("ART", compact(assets)), ("APP", read("src/app.js"))):
        marker = "{{" + key + "}}"
        if page.count(marker) != 1:
            raise ValueError(f"Expected one {marker} in src/page.html")
        page = page.replace(marker, value)
    raw = page.encode("utf-8")
    name = settings["file"]
    if Path(name).name != name or not name.endswith(".html"):
        raise ValueError("Invalid output file name")
    dest.mkdir(parents=True, exist_ok=True)
    (dest / name).write_bytes(raw)
    manifest = {
        "file": name, "game_build": settings["game_build"], "release": settings["version"],
        "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        "counts": {k: len(data[k]) for k in settings["collections"]},
    }
    meta = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    (dest / "build-manifest.json").write_bytes(meta)
    sums = f"{manifest['sha256']}  {name}\n{hashlib.sha256(meta).hexdigest()}  build-manifest.json\n"
    (dest / "SHA256SUMS.txt").write_bytes(sums.encode("ascii"))
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build a single offline HTML file.")
    parser.add_argument("--output", type=Path, default=ROOT / "dist", help="Output directory")
    args = parser.parse_args()
    print(json.dumps(build(args.output), indent=2))
