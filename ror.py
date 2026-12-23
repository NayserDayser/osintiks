"""Research Organization Registry, CC0: научные, образовательные, медицинские и другие организации."""
import json, re, subprocess, zipfile
from src.common import RAW

def files():
    d = RAW / "ror-data"
    if not d.exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout",
                        "https://github.com/ror-community/ror-data", str(d)], check=True, timeout=200)
    else:
        subprocess.run(["git", "-C", str(d), "fetch", "-q", "--depth", "1", "origin"], check=True, timeout=200)
    names = subprocess.check_output(["git", "-C", str(d), "ls-tree", "--name-only", "origin/HEAD"], text=True).split()
    latest = max((n for n in names if re.match(r"v\d+\.\d+.*\.zip$", n)),
                 key=lambda n: tuple(map(int, n[1:].split("-")[0].split("."))))
    out = RAW / latest
    if not out.exists():
        with open(out.with_suffix(".part"), "wb") as f:
            subprocess.run(["git", "-C", str(d), "show", f"origin/HEAD:{latest}"], stdout=f, check=True, timeout=280)
        out.with_suffix(".part").rename(out)
    return [out]

TYPES = {"education": "Образовательная организация", "healthcare": "Медицинская организация", "government": "Государственная организация",
         "facility": "Научная инфраструктура", "company": "Предприятие", "archive": "Архив, музей, библиотека",
         "nonprofit": "Некоммерческая организация", "funder": "Фонд / финансирующая организация"}
DONBASS = {"Donetsk", "Luhansk"}

def load(run, paths):
    regions = dict(run.db.execute("SELECT iso_code,id FROM regions WHERE iso_code<>''"))
    with zipfile.ZipFile(paths[0]) as z:
        member = next(n for n in z.namelist() if n.endswith(".json"))
        data = json.load(z.open(member))
    for o in data:
        geo = (o.get("locations") or [{}])[0].get("geonames_details", {})
        cc, sub = geo.get("country_code"), geo.get("country_subdivision_name") or ""
        if not (cc == "RU" or (cc == "UA" and any(x in sub for x in DONBASS))):
            continue
        run.received += 1
        names = o.get("names", [])
        display = next((n["value"] for n in names if "ror_display" in n["types"]), None)
        ru = next((n["value"] for n in names if n.get("lang") == "ru" and "acronym" not in n["types"]), None)
        if not display:
            run.skipped += 1; continue
        types = [t for t in o.get("types", []) if t != "funder"] or o.get("types", [])
        label = TYPES.get(types[0], "Прочее") if types else "Прочее"
        run.db.execute("INSERT OR IGNORE INTO organization_categories(name) VALUES(?)", (label,))
        cat = run.db.execute("SELECT id FROM organization_categories WHERE name=?", (label,)).fetchone()[0]
        site = next((l["value"] for l in o.get("links", []) if l["type"] == "website"), None)
        code = geo.get("country_subdivision_code")
        oid = run.upsert("organizations", o["id"], url=o["id"], name=ru or display, category_id=cat, website=site,
                         region_id=regions.get(f"RU-{code}") if cc == "RU" else None, settlement_name=geo.get("name"),
                         lat=geo.get("lat"), lon=geo.get("lng"),
                         raw={"status": o.get("status"), "types": o.get("types"), "names": [n["value"] for n in names],
                              "country": cc, "subdivision": sub})
        if o.get("status") != "active":
            run.db.execute("UPDATE organizations SET is_active=0 WHERE id=?", (oid,))
        if site:
            run.upsert("organization_contacts", o["id"], url=o["id"], organization_id=oid, kind="website", value=site)
        run.upsert("entity_identifiers", o["id"], url=o["id"], entity_type="organization", entity_id=oid, scheme="ROR", value=o["id"])
        run.imported += 1
