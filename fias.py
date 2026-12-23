"""Регионы и города (hflabs, на основе ФИАС) + потоковый разбор локального архива ГАР."""
import csv, re, zipfile
from xml.etree.ElementTree import iterparse
from src.common import git_fetch, sha
from src.regions import prefix, region_map, NOTE, DISPUTED

def files():
    return [git_fetch("hflabs/region") / "region.csv", git_fetch("hflabs/city") / "city.csv"]

def load(run, paths):
    regions, cities = paths
    with open(regions, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            run.received += 1
            if not r["name"] or not r["oktmo"]:
                run.skipped += 1; continue
            rid = run.upsert("regions", r["fias_id"] or r["kladr_id"], name=r["name_with_type"], type=r["type"], code_prefix=prefix(r["oktmo"]),
                             okato=r["okato"], oktmo=r["oktmo"], fias_id=r["fias_id"], iso_code=r["iso_code"], source_name=r["name"],
                             status_note=NOTE if r["name"] in DISPUTED else None, raw=r)
            run.imported += 1
    rm = region_map(run.db)
    with open(cities, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            run.received += 1
            name = r["city"] or r["settlement"] or r["region"]
            if not name or not r["fias_id"]:
                run.skipped += 1; continue
            sid = run.upsert("settlements", r["fias_id"], name=name, type=r["city_type"] or r["settlement_type"] or "г",
                             region_id=rm.get(prefix(r["oktmo"])), source_region=r["region"], oktmo=r["oktmo"], okato=r["okato"],
                             fias_id=r["fias_id"], postal_code=r["postal_code"], lat=float(r["geo_lat"] or 0) or None,
                             lon=float(r["geo_lon"] or 0) or None, raw=r)
            run.imported += 1

def load_gar(run, path):
    """Архив ГАР (gar_xml.zip), скачанный вручную с fias.nalog.ru. Читается потоком, без распаковки."""
    rm = {int(k): v for k, v in region_map(run.db).items() if len(k) == 2}
    with zipfile.ZipFile(path) as z:
        for member in z.namelist():
            m = re.match(r"(\d\d)/AS_ADDR_OBJ_\d{8}_.*\.XML$", member, re.I)
            if not m:
                continue
            with z.open(member) as f:
                context = iterparse(f, events=("start", "end"))
                _, root = next(context)
                for event, el in context:
                    if event != "end" or el.tag != "OBJECT":
                        continue
                    a = el.attrib
                    run.received += 1
                    if a.get("ISACTUAL") == "1" and a.get("ISACTIVE") == "1" and a.get("NAME"):
                        # ОКТМО-префиксы не совпадают с кодами регионов ГАР, поэтому region_id не выводим
                        run.upsert("addresses", a["OBJECTID"], full_address=f"{a.get('TYPENAME','')} {a['NAME']}".strip(),
                                   level=a.get("LEVEL"), fias_id=a.get("OBJECTGUID"), raw={"gar_region": m[1]})
                        run.imported += 1
                    else:
                        run.skipped += 1
                    root.clear()
