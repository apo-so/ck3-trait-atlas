"""Build the two offline HTML editions and checksums without network access."""

import argparse
from pathlib import Path
from tools.pipeline import ROOT, build, js

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument(
        "--source", type=Path, default=ROOT, help="A generated candidate or the repository"
    )
    parser.add_argument("--reencode", action="store_true", help="Ignore the pinned WebP cache")
    parser.add_argument("--channel", default="chrome")
    args = parser.parse_args()
    print(js(build(args.source, args.output, args.reencode, args.channel)))
