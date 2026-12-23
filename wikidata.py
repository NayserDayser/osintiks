"""Музеи, библиотеки, больницы и вузы из Wikidata (CC0). Свойства людей не запрашиваются."""
import json, time, httpx
from src.common import RAW

CLASSES = {"Q33506": "Музей", "Q7075": "Библиотека", "Q16917": "Медицинская организация", "Q3918": "Образовательная организация"}

def files():
    RAW.mkdir(exist_ok=True)
    out = []
    with httpx.Client(timeout=90, headers={"User-Agent": "OPENTRACE/1.0 open-data importer"}) as c:
        for qid, label in CLASSES.items():
            q = f'''SELECT ?item ?itemLabel ?site ?coord WHERE {{ ?item wdt:P17 wd:Q159; wdt:P31/wdt:P279* wd:{qid}.
              OPTIONAL{{?item wdt:P856 ?site}} OPTIONAL{{?item wdt:P625 ?coord}}
              SERVICE wikibase:label {{ bd:serviceParam wikibase:language "ru,en". }} }}'''
            r = c.get("https://query.wikidata.org/sparql", params={"query": q, "format": "json"})
            r.raise_for_status()
            path = RAW / f"wikidata_{qid}.json"
            path.write_text(json.dumps({"label": label, "rows": r.json()["results"]["bindings"]}, ensure_ascii=False), encoding="utf-8")
            out.append(path); time.sleep(2)
    return out

def load(run, paths):
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        run.db.execute("INSERT OR IGNORE INTO organization_categories(name) VALUES(?)", (data["label"],))
        cat = run.db.execute("SELECT id FROM organization_categories WHERE name=?", (data["label"],)).fetchone()[0]
        for r in data["rows"]:
            run.received += 1
            uri, name = r["item"]["value"], r.get("itemLabel", {}).get("value", "")
            qid = uri.rsplit("/", 1)[-1]
            if not name or name == qid:
                run.skipped += 1; continue
            pt = r.get("coord", {}).get("value", "")
            lon, lat = map(float, pt[6:-1].split()) if pt.startswith("Point(") else (None, None)
            run.upsert("organizations", qid, url=uri, name=name, category_id=cat, website=r.get("site", {}).get("value"), lat=lat, lon=lon, raw=r)
            run.imported += 1
