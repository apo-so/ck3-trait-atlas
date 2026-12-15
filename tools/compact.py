"""Convert a local full-edition HTML into an independent lightweight HTML."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.pipeline import ROOT, read, load, unpack, convert, save, ensure, sha

if __name__ == "__main__":
    cfg = load(ROOT / "atlas.json")
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("html", nargs="?", type=Path, default=ROOT / "dist" / cfg["full_file"])
    args.add_argument("-o", "--output", type=Path, default=ROOT / "dist" / cfg["file"])
    args.add_argument("--reencode", action="store_true")
    args.add_argument("--channel", default="chrome")
    opt = args.parse_args()
    ensure(opt.output.resolve() != opt.html.resolve(), "Input and output must be different")
    original = read(opt.html)
    lite = convert(original, force=opt.reencode, channel=opt.channel)
    ensure(unpack(original)[0] == unpack(lite)[0], "Data changed")
    save(opt.output, lite)
    print(opt.output.name, opt.output.stat().st_size, sha(opt.output.read_bytes()))
