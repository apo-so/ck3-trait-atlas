"""Click through every atlas entry and hover the actual list item offline.

The optional --smoke flag selects the first two entries of each collection.
A full run checks the shipped acceptance cases and all building demands as well.
"""

from pathlib import Path
import sys, argparse, re
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.pipeline import ROOT, load, json_file, unpack, sha, ensure

CONFIG = load(ROOT / "atlas.json")
KIND = next(iter(CONFIG["collections"]))
FIXTURES = load(ROOT / "tests/readings.json")
SELECTORS = {"A": "#list a.item[data-trait]", "C": "#index button[data-tip]", "R": "#list a.item"}
BODY = "#page" if KIND == "C" else "#detail"


def normalize(s):
    return re.sub(r"\s+", "", s).replace("−", "-").replace("／", "/")


def link(prefix, group, key):
    if KIND == "A":
        return prefix + "#" + key
    if KIND == "R":
        return prefix + "#" + group + "/" + key
    return prefix + "#italian/" + key + ("/overview/1" if group == "C" else "/detail/1")


def where(group, key):
    if KIND == "A":
        return f'#list [data-trait="{key}"]', f'.tip[data-code="a/{key}"]'
    if KIND == "R":
        return f'#list a[href="#{group}/{key}"]', f'.ckTip[data-for="{group}/{key}"]'
    return f'#index [data-tip="{key}"]', "#tip:not([hidden])"


def start(page, address):
    page.goto("about:blank")
    page.goto(address, wait_until="load", timeout=40000)
    page.wait_for_selector("html[data-opened=yes]", state="attached", timeout=15000)
    page.evaluate("()=>document.fonts.ready")
    if KIND == "A":
        page.locator("[data-sex=f]").click()
        age = page.locator("[data-num=age]")
        age.fill("20")
        age.press("Tab")
    page.mouse.move(1, 2)


def snapshot(p, group, k):
    item, tip = where(group, k)
    el = p.locator(item)
    el.click()
    p.mouse.move(1, 2)
    if KIND == "A":
        x = p.locator("[data-num=prowess]")
        if x.count() and x.input_value() != "6":
            x.fill("6")
            x.press("Tab")
    el.hover()
    p.locator(tip).first.wait_for(state="visible", timeout=3200)
    r = p.evaluate(
        """([item,tip,main])=>{
        const a=document.querySelector(item),t=document.querySelector(tip),b=document.querySelector(main);
        const rect=t.getBoundingClientRect();
        return {link:location.hash,selected:a.matches('.on,.picked,.active,[aria-current=page]'),
            label:a.innerText.split('\\n')[0],title:b.querySelector('h1,h2')?.textContent,
            text:b.innerText,full:b.textContent,hover:t.innerText,demands:[...b.querySelectorAll('[data-rid]')].map(r=>Number(r.dataset.rid)),
            offscreen:rect.left < -2||rect.right>innerWidth+2 ||rect.top < -2||rect.bottom>innerHeight+2,
            overflow:document.documentElement.scrollWidth>innerWidth+2,
            photos:document.querySelectorAll('.rawphoto,.galleryLink').length}
    }""",
        [item, tip, BODY],
    )
    expected = "#" + group + "/" + k if KIND == "R" else "#" + k if KIND == "A" else "/" + k + "/"
    ensure(expected in r["link"] and r["selected"], (k, r["link"], r["selected"]))
    ensure(r["text"].strip() and r["hover"].strip() and not r["photos"], k + " missing text")
    ensure(not r["offscreen"] and not r["overflow"], k + " tooltip outside the viewport")
    ensure(
        not any(
            t in r["text"] + r["hover"] for t in ("[object Object]", "undefined", "NaN", "另有动态要求")
        ),
        k + " unresolved markup",
    )
    body, details, tiptext = map(normalize, [r["text"], r["full"], r["hover"]])
    for test in FIXTURES.get(k, []):
        for mode, actual in [("visible", body), ("expand", details), ("hover", tiptext)]:
            for term in test[mode]:
                ensure(normalize(term) in actual, (k, test["tag"], mode, term))
        for term in test["reject"]:
            ensure(normalize(term) not in body + tiptext, (k, test["tag"], "unexpected", term))
    return {
        "group": group,
        "id": k,
        "link": r["link"],
        "label": r["label"],
        "title": r["title"],
        "content": sha(body.encode()),
        "tooltip": sha(tiptext.encode()),
        "checks": len(FIXTURES.get(k, [])),
        "demand_ids": r["demands"],
    }


def slots(db, key):
    book = db.get("provision", {})
    me = set(book.get("by", {}).get(key, []))
    if not me:
        return []
    return [t["id"] for t in book["rows"] if me.intersection(t["yes"] + t["no"])]


def catalog(page, uri, data, partial, progress):
    audit = []
    selected = []
    for group in CONFIG["collections"]:
        keys = list(data[group])
        start(page, link(uri, group, keys[0]))
        seen = page.locator(SELECTORS[KIND]).evaluate_all(
            """a=>a.map(el=>el.dataset.trait||el.dataset.tip||el.hash.split('/')[1])"""
        )
        ensure(
            len(seen) == len(keys) and set(seen) == set(keys),
            (group, len(keys), len(seen), list(set(keys) - set(seen))[:4]),
        )
        for i, k in enumerate(keys[:2] if partial else keys):
            try:
                row = snapshot(page, group, k)
            except Exception as e:
                # Clear stale UI state with a new document and retain the first failure.
                progress["retries"].append([k, str(e)[:160]])
                start(page, link(uri, group, k))
                row = snapshot(page, group, k)
            ensure(sorted(row["demand_ids"]) == sorted(slots(data, k)), k + " incorrect supply rows")
            audit.append(row)
            if (i + 1) % 50 == 0 or i + 1 == len(keys):
                print(group, i + 1, "/", len(keys), flush=True)
        selected.extend(keys)
    if not partial:
        ensure(set(FIXTURES) <= set(selected), "Stale regression identifiers")
    return audit


def run(file, channel, partial, catalog_only, report):
    raw = file.read_bytes()
    packet, art, is_full = unpack(raw.decode("utf-8"))
    db = packet["data"]
    log = {
        "file": file.name,
        "sha256": sha(raw),
        "mode": "full" if is_full else "lite",
        "errors": [],
        "external": [],
        "retries": [],
        "smoke": partial,
        "catalog_only": catalog_only,
    }
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=channel, headless=True)
        page = browser.new_page(viewport={"width": 1610, "height": 1100}, offline=True, locale="zh-CN")
        page.set_default_timeout(7200)
        page.on("pageerror", lambda e: log["errors"].append(str(e)[:180]))
        page.on("console", lambda e: log["errors"].append(e.text[:145]) if e.type == "error" else None)
        page.on(
            "request",
            lambda q: log["external"].append(q.url[:112])
            if q.url.startswith(("http:", "https:"))
            or (q.url.startswith("file:") and q.resource_type != "document")
            else None,
        )
        uri = file.resolve().as_uri()
        log["version"] = browser.version
        try:
            log["items"] = catalog(page, uri, db, partial, log)
            if not catalog_only and "provision" in db:
                from tools.supply_checks import test_supplies

                log["supply"] = test_supplies(page, db, uri, start, link, partial)
            else:
                log["supply"] = []
        except Exception as exc:
            log["error"] = str(exc)[:600]
            json_file(report, log)
            raise
        finally:
            browser.close()
    ensure(not log["errors"] and not log["external"], (log["errors"][:3], log["external"][:2]))
    ensure(log["sha256"] == sha(file.read_bytes()), "HTML changed during verification")
    log["entries"] = len(log["items"])
    log["assertions"] = sum(row["checks"] for row in log["items"])
    log["ok"] = True
    json_file(report, log)
    print(
        "OK",
        file.name,
        log["entries"],
        "entries",
        log["assertions"],
        "cases",
        len(log["supply"]),
        "supply rows",
        flush=True,
    )
    return log


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "html", type=Path, nargs="*", help="Default is to check both editions and compare them"
    )
    p.add_argument("--channel", default="chrome")
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--catalog-only", action="store_true")
    p.add_argument("--reports", default=ROOT / "work" / "reports", type=Path)
    opt = p.parse_args()
    paths = opt.html or [ROOT / "dist" / CONFIG[key] for key in ["file", "full_file"]]
    prior = None
    for f in paths:
        log = run(f, opt.channel, opt.smoke, opt.catalog_only, opt.reports / (f.stem + ".json"))
        if prior:
            for field in ["items", "supply"]:
                ensure(prior[field] == log[field], field + " differ between the two editions")
        prior = log
