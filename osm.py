"""Учреждения из OpenStreetMap через Overpass API (ODbL)."""
import json, time, httpx
from src.common import RAW

AMENITY = {"school": "Образовательная организация", "university": "Образовательная организация", "hospital": "Медицинская организация",
           "library": "Библиотека", "townhall": "Орган власти"}

def files():
    RAW.mkdir(exist_ok=True)
    out = []
    with httpx.Client(timeout=200, headers={"User-Agent": "OPENTRACE/1.0 open-data importer"}) as c:
        for amenity in AMENITY:
            q = f'[out:json][timeout:180];area["ISO3166-1"="RU"]->.a;nwr["amenity"="{amenity}"]["name"](area.a);out center;'
            r = c.post("https://overpass-api.de/api/interpreter", data={"data": q})
            r.raise_for_status()
            path = RAW / f"osm_{amenity}.json"
            path.write_bytes(r.content); out.append(path); time.sleep(10)
    return out

def load(run, paths):
    for path in paths:
        for e in json.loads(path.read_text(encoding="utf-8")).get("elements", []):
            run.received += 1
            t = e.get("tags", {})
            label = AMENITY.get(t.get("amenity"))
            if not t.get("name") or not label:
                run.skipped += 1; continue
            run.db.execute("INSERT OR IGNORE INTO organization_categories(name) VALUES(?)", (label,))
            cat = run.db.execute("SELECT id FROM organization_categories WHERE name=?", (label,)).fetchone()[0]
            pos = e.get("center", e)
            oid = f"{e['type']}/{e['id']}"
            run.upsert("organizations", oid, url=f"https://www.openstreetmap.org/{oid}", name=t["name"], category_id=cat,
                       website=t.get("website"), address=", ".join(filter(None, (t.get("addr:city"), t.get("addr:street"), t.get("addr:housenumber")))),
                       settlement_name=t.get("addr:city"), lat=pos.get("lat"), lon=pos.get("lon"), raw=t)
            run.imported += 1
