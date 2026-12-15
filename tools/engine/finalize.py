"""Final translation stage. All file paths are relative to this extraction."""

from api_common import build, dump, paths, stage
from rules import rebuild

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Please run without -O so parser guards stay active")
    output = rebuild()
    assert output["build"] == build
    dump(stage / "atlas.json", output)
    dump(stage / "resolved-sources.json", paths)
