import hashlib
import json
import os
import re
from pathlib import Path

root = Path(os.environ["ATLAS_STAGE"])
g = Path(os.environ["CK3_GAME"]).resolve()
rel = g / "common/religion"
sources = {}


def read(p):
    b = p.read_bytes()
    sources[p.relative_to(g).as_posix()] = hashlib.sha256(b).hexdigest()
    return b.decode("utf-8-sig", errors="replace")


def save(n, d):
    (root / n).write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf8")


class N(list):
    def all(self, key):
        return [v for k, v, l, op in self if k == key]

    def first(self, key, default=""):
        return next((v for k, v, l, op in self if k == key), default)

    def node(self, key):
        n = self.first(key)
        return n if isinstance(n, N) else N()

    def vals(self, key=None):
        n = self.node(key) if key else self
        return [k for k, v, l, op in n if not op]

    def names(self):
        return [k for k, *_ in self]

    def nested(self):
        for k, v, l, op in self:
            yield k, v, l, op
            if isinstance(v, N):
                yield from v.nested()


def parse(text, path):
    ts = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in re.finditer(
            r'"(?:[^"\\]|\\.)*"|#[^\n]*|[{}]|@[\[][^\]]*\]|[=<>!?]+|[^\s#{}=<>!?"]+', line
        ):
            v = m[0]
            if v.startswith("#"):
                break
            ts.append((v.strip('"'), i))

    def rec(index):
        z = N()
        while index < len(ts):
            k, l = ts[index]
            index += 1
            if k == "}":
                return z, index
            if k == "{":
                v, index = rec(index)
                z.append(("", v, l, ""))
                continue
            v = op = ""
            if index < len(ts) and ts[index][0] in ["=", "<", ">", "?=", "!=", ">=", "<=", "=="]:
                op = ts[index][0]
                index += 1
                v = ts[index][0]
                index += 1
                if v in ["rgb", "hsv", "hsv360"] and ts[index][0] == "{":
                    index += 1
                    v = "{"
                if v == "{":
                    v, index = rec(index)
            z.append((k, v, l, op))
        return z, index

    z, i = rec(0)
    assert i == len(ts), (path, i, len(ts))
    return z


def db(where):
    x = {}
    for p in sorted((rel / where).glob("*.txt")):
        for k, v, l, op in parse(read(p), p):
            if isinstance(v, N) and not k.startswith("@"):
                assert k not in x, k
                v.path = p.relative_to(g).as_posix()
                v.line = l
                x[k] = v
    return x


T, D, F, R, L, G, C, H, S, Y = [
    db(n)
    for n in [
        "tenet_types",
        "doctrine_types",
        "faith_types",
        "religion_types",
        "rite_types",
        "doctrine_group_types",
        "doctrine_category_types",
        "../../history/faiths",
        "holy_site_types",
        "religion_family_types",
    ]
]
loc = {}
origin = {}
for p in sorted((g / "localization/simp_chinese").rglob("*.yml")):
    for k, v in re.findall(
        r'(?m)^\s*([\w.\-]+):\d*\s*"([^\r\n]*?)"\s*(?:#.*)?$', p.read_text("utf-8-sig", errors="replace")
    ):
        loc[k] = v
        origin[k] = p


def raw(k):
    return loc.get(k, "")
