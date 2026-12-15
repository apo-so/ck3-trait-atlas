"""Verify HTML payloads, templates, artwork, manifests and both data indexes offline."""

import argparse
import base64
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.pipeline import (
    ROOT,
    LITE_DATA,
    convert,
    field,
    render_full,
    sha,
    ids,
    source,
    load,
    unpack,
    ensure,
    js,
)


def check_data(cfg, payload):
    data = payload["data"]
    # Faith and rite keys may coincide. Only unqualified test routes must be unique.
    all_ids = set()
    used_twice = set()
    for group, count in cfg["collections"].items():
        entries = data[group]
        ensure(len(entries) == count and count > 0, f"Wrong group size {group}")
        used_twice.update(all_ids.intersection(entries))
        for key, row in entries.items():
            ensure(key and row.get("n", "").strip(), f"Missing name {group}/{key}")
        all_ids.update(entries)
    ensure(
        set(load(ROOT / "tests/readings.json")) <= all_ids - used_twice,
        "Unknown or ambiguous ID in acceptance cases",
    )
    if "provision" in data:
        book = data["provision"]
        ensure(set(book["by"]) <= all_ids - used_twice, "Supply route has no item")
        params = {x for names in book["by"].values() for x in names}
        seen = set()
        for row in book["rows"]:
            label = "Supply " + str(row["id"])
            ensure(row["id"] not in seen, label + " duplicate")
            seen.add(row["id"])
            ensure(row["g"] and row["q"] > 0, label + " quantity")
            ensure(row["m"] is None or (type(row["m"]) is int and row["m"] >= 1), label + " cap")
            ensure(
                row["e"]
                and all(
                    len(x) == 3 and x[0] and type(x[1]) in (int, float) and isinstance(x[2], str)
                    for x in row["e"]
                ),
                label + " effects",
            )
            ensure(params.intersection(row["yes"] + row["no"]), label + " cannot be reached")
            ensure(not set(row["yes"]).intersection(row["no"]), label + " contradictory conditions")
    ensure(
        not cfg["has_special_view"] or payload["extra"] and payload["tips"], "Incomplete special view"
    )


def check_images(folder, originals):
    small = load(folder / "assets/webp.json")
    mapping = load(folder / "assets/codec.json")
    ensure(len(mapping) == len(originals) == len(small) > 0, "Artwork cache length mismatch")
    ensure(mapping == [list(t) for t in zip(ids(originals), ids(small))], "Artwork checksum mismatch")
    for i, s in enumerate(originals + small):
        a = base64.b64decode(s, validate=True)
        ensure(
            a[:4] == b"RIFF" and a[8:12] == b"WEBP" and int.from_bytes(a[4:8], "little") + 8 == len(a),
            f"Bad WebP #{i}",
        )
    return small


def check_page(raw, cfg, packet, big, small, full, folder):
    html = raw.decode("utf8")
    record, assets, direct = unpack(html)
    ensure(js(record) == js(packet), "Atlas records or UI data differ")
    ensure(assets == (big if direct else small), "Embedded art differs")
    if direct:
        ensure(html == full, "Full HTML template, loader or UI mismatch")
    else:
        # zlib versions may emit different equivalent compressed byte sequences.
        # Test the decoded payload above and the entire remaining page here.
        expected = convert(full, folder)
        ref = field(expected, LITE_DATA)
        ensure(
            html == expected.replace(ref, field(html, LITE_DATA), 1),
            "Lite HTML template, loader or UI mismatch",
        )
    ensure(
        not any(t in html for t in ["rawphoto", "galleryLink", "photoCrop", "实机悬浮图集"]),
        "Unexpected photo gallery",
    )
    ensure(
        not re.search(
            r'<(?:script|img|iframe|link)\b[^>]*?\b(?:src|href)\s*=\s*["\'](?:https?:|file:|//)',
            html,
            re.I,
        ),
        "External asset",
    )
    return "full" if direct else "lite"


def verify(folder, directory=None, file=None):
    cfg, packet, big = source(folder)
    check_data(cfg, packet)
    small = check_images(folder, big)
    full = render_full(folder, packet, big)
    records = {}
    paths = [file] if file else [directory / cfg["file"], directory / cfg["full_file"]]
    for f in paths:
        raw = f.read_bytes()
        edition = check_page(raw, cfg, packet, big, small, full, folder)
        name = cfg["file" if edition == "lite" else "full_file"]
        ensure(file or f.name == name, "Swapped edition names")
        records[edition] = {"file": name, "bytes": len(raw), "sha256": sha(raw)}
        sums = f.parent / "SHA256SUMS.txt"
        if not file or sums.is_file():
            lines = sums.read_text(encoding="ascii").splitlines()
            ensure(
                [x for x in lines if x.endswith("  " + name)] == [sha(raw) + "  " + name],
                "SHA-256 does not match " + name,
            )
    if not file:
        manifest = directory / "build-manifest.json"
        expected = {
            "game_build": cfg["game_build"],
            "release": cfg["version"],
            "counts": cfg["collections"],
            "artwork": len(big),
            "editions": records,
        }
        ensure(set(records) == {"lite", "full"} and load(manifest) == expected, "Incorrect manifest")
        ensure(
            len(lines) == 3 and sha(manifest.read_bytes()) + "  build-manifest.json" in lines,
            "Manifest hash differs",
        )
    return records


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "html", type=Path, nargs="?", help="One file or check both and their manifests by default"
    )
    p.add_argument("--source", type=Path, default=ROOT, help="Repository or tools/update.py candidate")
    p.add_argument("--dist", type=Path)
    args = p.parse_args()
    for rec in verify(args.source, args.dist or args.source / "dist", args.html).values():
        print("OK", rec["file"], rec["bytes"], rec["sha256"])
