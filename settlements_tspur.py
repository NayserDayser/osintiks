"""Населённые пункты с координатами и населением (ЦПУР / NickyX3). Лицензия CC BY-NC-SA."""
import csv
from src.common import git_fetch
from src.regions import prefix, region_map, NOTE, DISPUTED

def files():
    return [git_fetch("NickyX3/russia_settlements") / "settlements.csv"]

def load(run, paths):
    rm = region_map(run.db)
    with open(paths[0], encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            run.received += 1
            if not r["settlement"] or not r["region"]:
                run.skipped += 1; continue
            p = prefix(r["oktmo"]) if r["oktmo"] not in ("", "0") else r["region_code"]
            if p not in rm:   # регион, отсутствующий в справочнике ФИАС от hflabs
                rm[p] = run.upsert("regions", "oktmo-" + p, name=r["region"], code_prefix=p, source_name=r["region"],
                                   status_note=NOTE if r["region"] in DISPUTED else None)
            try:
                lat, lon = float(r["latitude_dd"]), float(r["longitude_dd"])
                if not (41 <= lat <= 82 and (19 <= lon <= 180 or -180 <= lon <= -168)):
                    raise ValueError
            except ValueError:
                lat = lon = None
                run.bad(f"id={r['id']}: координаты отброшены")
            sid = run.upsert("settlements", r["id"], name=r["settlement"], type=r["type"], region_id=rm[p], source_region=r["region"],
                             municipality_name=r["municipality"], oktmo=r["oktmo"] if r["oktmo"] != "0" else None, lat=lat, lon=lon, raw=r)
            run.imported += 1
            if r["population"].isdigit() and int(r["population"]) > 0:
                run.upsert("statistics", r["id"], indicator="Население", value=int(r["population"]), unit="чел.",
                           period=None, settlement_id=sid, region_id=rm[p])
