"""Validate a built or downloaded offline HTML against this source tree."""
import argparse
import base64
import gzip
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def load(name):
    return json.loads(read(name))


def ensure(condition, label):
    if not condition:
        raise ValueError(label)


def main():
    cfg = load("atlas.json")
    args = argparse.ArgumentParser()
    args.add_argument("html", nargs="?", type=Path, default=ROOT / "dist" / cfg["file"])
    f = args.parse_args().html
    raw = f.read_bytes()
    page = raw.decode("utf-8")
    archive = re.findall(r'<script id="reader-data" type="application/octet-stream">([^<]+)</script>', page)
    art = re.findall(r'<script id="reader-art" type="application/json">([^<]+)</script>', page)
    ensure(len(archive) == len(art) == 1, "Missing or duplicated data section")
    packet = json.loads(gzip.decompress(base64.b64decode(archive[0], validate=True)))
    blobs = json.loads(art[0])
    data = packet["data"]
    ensure(data == load("data/atlas.json"), "Atlas data mismatch")
    ensure(packet["images"] == load("data/icons.json"), "Icon index mismatch")
    ensure(blobs == load("assets/webp.json"), "WebP pool mismatch")
    ensure(packet["tips"] == (load("data/tooltips.json") if cfg["has_special_view"] else None),
           "Tooltip data mismatch")
    ensure(packet["extra"] == (read("src/special.html") if cfg["has_special_view"] else ""),
           "Special view mismatch")
    ids = set(packet["images"].values())
    ids.update(map(int, re.findall(r"@art-(\d+)@", packet["extra"])))
    ensure(ids == set(range(len(blobs))), "Broken icon references")
    for i, blob in enumerate(blobs):
        img = base64.b64decode(blob, validate=True)
        ensure(img[:4] == b"RIFF" and img[8:12] == b"WEBP", f"Invalid WebP {i}")
    ensure(read("src/app.js") in page and read("src/style.css") in page, "UI mismatch")
    ensure(not any(t in page for t in ["rawphoto", "galleryLink", "photoCrop", "实机悬浮图集"]),
           "Unexpected external gallery")
    counts = {key: len(data[key]) for key in cfg["collections"]}
    ensure(counts == cfg["collections"], "Unexpected collection counts")
    ensure(str(data["build"]) == str(cfg["game_build"]), "Incorrect CK3 build")
    hashfile = f.parent / "SHA256SUMS.txt"
    if hashfile.exists():
        lines = hashfile.read_text(encoding="ascii").splitlines()
        ensure(f"{hashlib.sha256(raw).hexdigest()}  {cfg['file']}" in lines, "SHA-256 mismatch")
    print("OK", f.name, counts, hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
