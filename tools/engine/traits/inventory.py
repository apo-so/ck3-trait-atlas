from ckparse import N, db, g, parse, read

A = db("../traits")
formats = {
    k: v
    for p in (g / "common/modifier_definition_formats").glob("*.txt")
    for k, v, *_ in parse(read(p), p)
    if isinstance(v, N)
}
tracks = (
    lambda k, v: [(k, v.node("track"))] if v.node("track") else [(i, t) for i, t, *_ in v.node("tracks")]
)
ls = [(k, "", v) for k, v in A.items()] + [
    (k, h, stage)
    for k, v in A.items()
    for h, t in tracks(k, v)
    for x, stage, *_ in t
    if isinstance(stage, N)
]
bs = [(k, h, j, b) for k, h, v in ls for j, b, *_ in v if isinstance(b, N) and "modifier" in j]
