import argparse, json, sqlite3, sys
from pathlib import Path

PROV = ["regions","municipalities","settlements","addresses","organizations","organization_contacts","government_entities","procurements",
        "statistics","classifiers","documents","entity_identifiers","geographic_aliases"]

ap = argparse.ArgumentParser(); ap.add_argument("db", nargs="?", default="rf_open_data.sqlite3")
db = sqlite3.connect(Path(ap.parse_args().db).resolve().as_uri() + "?mode=ro", uri=True)
one = lambda q, *a: db.execute(q, a).fetchone()[0]
res = {"integrity_check": one("PRAGMA integrity_check"), "foreign_key_errors": len(db.execute("PRAGMA foreign_key_check").fetchall()),
       "counts": {t: one(f"SELECT count(*) FROM {t}") for t in PROV + ["organization_categories","sources","dataset_registry","import_history"]}}
res["duplicate_source_ids"] = sum(one(f"SELECT count(*) FROM (SELECT 1 FROM {t} GROUP BY source_id,original_id HAVING count(*)>1)") for t in PROV)
res["missing_provenance"] = sum(one(f"SELECT count(*) FROM {t} WHERE source_url NOT LIKE 'https://%' OR collected_at='' OR data_license='' OR original_id=''") for t in PROV)
res["empty_names"] = sum(one(f"SELECT count(*) FROM {t} WHERE trim(name)=''") for t in ["regions","municipalities","settlements","organizations","government_entities"])
res["orphan_identifiers_aliases"] = sum(one(f"SELECT count(*) FROM {t} x WHERE entity_type='{e}' AND NOT EXISTS(SELECT 1 FROM {tb} y WHERE y.id=x.entity_id)")
    for t in ["entity_identifiers","geographic_aliases"] for e,tb in [("organization","organizations"),("government_entity","government_entities"),("settlement","settlements")])
# не ошибка: кандидаты на дубли по названию и региону, в т.ч. одноимённые разные объекты
res["same_name_region_groups"] = {t: one(f"SELECT count(*) FROM (SELECT 1 FROM {t} WHERE is_active=1 GROUP BY name,region_id HAVING count(*)>1)") for t in ["settlements","organizations"]}
res["without_region"] = {t: one(f"SELECT count(*) FROM {t} WHERE region_id IS NULL") for t in ["settlements","organizations","government_entities"]}
res["cyrillic_search"] = {c: one("SELECT count(*) FROM search_index WHERE search_index MATCH ? AND entity_type='settlement'", f'"{c}"*')
    for c in ["Донецк","Луганск","Макеевка","Горловка","Мариуполь","Енакиево","Харцызск","Снежное","Москва"]}
res["passed"] = (res["integrity_check"] == "ok" and not any(res[k] for k in ["foreign_key_errors","duplicate_source_ids","missing_provenance","empty_names","orphan_identifiers_aliases"])
                 and all(res["cyrillic_search"].values()))
Path("validation_report.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False))
sys.exit(0 if res["passed"] else 1)
