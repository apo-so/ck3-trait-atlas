"""Validate a candidate and optionally install its reviewed data, never its tools or raw files."""

import argparse
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.pipeline import ROOT, load, sha, ensure, json_file
from tools.check import verify

BASE = {
    "atlas.json",
    "data/atlas.json",
    "data/icons.json",
    "assets/full.json",
    "assets/webp.json",
    "assets/codec.json",
}
EXTRA = {"src/special.html", "data/tooltips.json"}


def regular(base, name):
    path = base / name
    ensure(path.resolve() == path and path.is_file(), "Not a plain project file " + name)
    return path


def replace(path, data, previous):
    """Only replace the expected version. Never follow a temporary-file link."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, suffix=".new") as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
    tmp = Path(tmp.name)
    try:
        ensure(
            path.resolve() == path and sha(path.read_bytes()) == previous,
            "Changed since review " + path.name,
        )
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def review(live, stage):
    live = live.resolve()
    stage = stage.resolve()
    ensure(live != stage, "Pass a candidate from tools/update.py")
    report = load(regular(stage, "report.json"))
    current = load(regular(live, "atlas.json"))
    new = load(regular(stage, "atlas.json"))
    ensure(
        report["prior_build"] == current["game_build"]
        and str(new["game_build"]) == report["source_build"],
        "Build mismatch",
    )
    ensure(
        all(current[k] == new[k] for k in ("file", "full_file", "version", "has_special_view"))
        and current.keys() == new.keys()
        and new["collections"].keys() == current["collections"].keys(),
        "Different project, release or schema",
    )
    ensure(new["collections"] == report["counts"], "Candidate counts changed")
    wanted = BASE | (EXTRA if current["has_special_view"] else set())
    ensure(set(report["files"]) == wanted, "Unexpected candidate file list")
    edits = []
    for name in sorted(wanted):
        record = report["files"][name]
        before = regular(live, name).read_bytes()
        after = regular(stage, name).read_bytes()
        ensure(
            record == {"before": sha(before), "after": sha(after)}, "Source or candidate changed " + name
        )
        if before != after:
            edits.append((name, before, after))
    verify(stage, stage / "dist")
    ensure(
        report["dist"] == load(stage / "dist/build-manifest.json"),
        "Candidate was rebuilt after extraction",
    )
    return edits


def install(live, edits):
    if not edits:
        return None
    live = live.resolve()
    home = live / "work" / "backups"
    ensure(home.resolve() == home, "Invalid backup directory")
    home.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")
    backup = Path(tempfile.mkdtemp(dir=home, prefix=timestamp))
    for name, before, _ in edits:
        target = backup / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(before)
        ensure(target.read_bytes() == before, "Backup mismatch " + name)
    json_file(backup / "restore.json", {n: {"before": sha(b), "after": sha(a)} for n, b, a in edits})
    print("Backup", backup, flush=True)
    done = []
    try:
        for name, before, after in edits:
            dest = regular(live, name)
            replace(dest, after, sha(before))
            done.append((dest, before, after))
            ensure(dest.read_bytes() == after, "Update mismatch " + name)
    except BaseException as exc:
        skipped = []
        for dest, before, after in reversed(done):
            try:
                replace(dest, before, sha(after))
            except Exception:
                skipped.append(str(dest))
        if skipped:
            raise RuntimeError(f"Check these files before restoring {backup}: {skipped}") from exc
        raise
    return backup


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?", default=ROOT / "work" / "candidate")
    p.add_argument(
        "--apply", action="store_true", help="Apply only after checking report.json and the two HTMLs"
    )
    opt = p.parse_args()
    edits = review(ROOT, opt.candidate)
    print(len(edits), "changed files")
    for name, before, after in edits:
        print(name, sha(before)[:12], "->", sha(after)[:12])
    if not edits:
        print("OK. Sources already match.")
    elif opt.apply:
        install(ROOT, edits)
        print("Data updated. Run python build.py and the regression tests.")
    else:
        print("Dry run. No files written.")
