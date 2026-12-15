from collections import defaultdict

import effects  # noqa: F401
from ckparse import db
from inventory import A, bs

cond_params = {x for _, _, _, b in bs for n, x, *_ in b if n in ("parameter", "not_parameter")}
cf = db("../culture/traditions")
cp = db("../culture/pillars")
cl = db("../culture/cultures")
T = db("tenet_types")
D = db("doctrine_types")
params = cond_params | {
    z.first("parameter") for v in A.values() for z in v.all("triggered_opinion") if z.first("parameter")
}
ps = defaultdict(list)
for k, v in (cf | cp | T | D).items():
    for n, a, *_ in v.node("parameters"):
        if n in params:
            ps[n].append(k)
