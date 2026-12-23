"""GeoNames (через пакет geonamescache): Донецкая и Луганская области в классификации источника."""
import json, re
import geonamescache
from pathlib import Path
from src.common import RAW
from src.regions import NOTE

ADMIN = {"05": "Донецкая Народная Республика", "14": "Луганская Народная Республика"}
CYR = re.compile(r"^[А-ЯЁа-яёІіЇїЄєҐґ' \-]+$")

def files():
    data = geonamescache.GeonamesCache(min_city_population=500).get_cities()
    rows = sorted((c for c in data.values() if c["countrycode"] == "UA" and c["admin1code"] in ADMIN), key=lambda c: c["geonameid"])
    RAW.mkdir(exist_ok=True)
    path = RAW / "geonames_donbass.json"
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return [path]

def load(run, paths):
    regions = dict(run.db.execute("SELECT name,id FROM regions"))
    for c in json.loads(paths[0].read_text(encoding="utf-8")):
        run.received += 1
        aliases = [a for a in c["alternatenames"] if CYR.match(a)]
        url = f"https://www.geonames.org/{c['geonameid']}"
        sid = run.upsert("settlements", c["geonameid"], name=c["name"], url=url,
                         region_id=regions.get(ADMIN[c["admin1code"]]),
                         source_region=f"UA admin1={c['admin1code']}", lat=c["latitude"], lon=c["longitude"], raw=c)
        for a in aliases:
            run.upsert("geographic_aliases", f"{c['geonameid']}:{a}", entity_type="settlement", entity_id=sid, alias=a, lang="cyrl", url=url)
        run.imported += 1
