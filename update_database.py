import argparse, importlib, json, logging
from pathlib import Path
from src.common import ROOT, Run, connect, sha, log, now

ORDER = ["fias", "settlements_tspur", "rosstat", "geonames", "ror", "cbr", "wikidata", "osm", "fedstat", "treasury", "eis", "datagov"]

def reindex(db):
    db.execute("DELETE FROM search_index")
    norm = lambda c: f"replace(replace({c},'ё','е'),'Ё','Е')"
    # Один и тот же пункт из ОКТМО и ЦПУР (совпали код и название) показываем в поиске один раз; обе записи сохраняются.
    dedup = (" AND NOT (t.source_id=(SELECT id FROM sources WHERE key='rosstat') AND EXISTS(SELECT 1 FROM settlements d WHERE d.oktmo=t.oktmo "
             "AND d.name=t.name AND d.is_active=1 AND d.source_id=(SELECT id FROM sources WHERE key='settlements_tspur')))")
    for etype, table, name, extra, region in [
        ("organization", "organizations", "name", "coalesce(address,'')||' '||coalesce(settlement_name,'')||' '||coalesce(json_extract(raw_data,'$.names'),'')", "region_id"),
        ("government_entity", "government_entities", "name", "coalesce(address,'')", "region_id"),
        ("settlement", "settlements", "name", "coalesce(municipality_name,'')||' '||coalesce(oktmo,'')||' '||coalesce((SELECT group_concat(alias,' ') FROM geographic_aliases a WHERE a.entity_type='settlement' AND a.entity_id=t.id),'')", "region_id"),
        ("municipality", "municipalities", "name", "coalesce(oktmo,'')", "region_id"),
        ("address", "addresses", "full_address", "''", "region_id")]:
        db.execute(f"INSERT INTO search_index(name,extra,entity_type,entity_id,region_id) SELECT {norm(name)},{norm(extra)},'{etype}',id,{region} FROM {table} t WHERE is_active=1{dedup if table == 'settlements' else ''}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "rf_open_data.sqlite3"))
    ap.add_argument("--only", nargs="*", choices=ORDER)
    ap.add_argument("--force", action="store_true", help="перезагрузить даже неизменившиеся данные")
    ap.add_argument("--gar-zip", help="локальный gar_xml.zip с fias.nalog.ru")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    meta = {m["key"]: m for m in json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))}
    report_path = ROOT / "import_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    db = connect(args.db)
    jobs = [(k, None) for k in (args.only if args.only is not None else ORDER)]
    if args.gar_zip:
        jobs.append(("fias", Path(args.gar_zip)))
    for key, gar in jobs:
        run = Run(db, key, meta[key]); db.commit()
        status, dataset = "ok", "gar" if gar else key
        try:
            mod = importlib.import_module(f"src.importers.{key}")
            paths = [gar] if gar else mod.files()
            digest = ",".join(sha(p) for p in paths)
            old = db.execute("SELECT sha256,row_count FROM dataset_registry WHERE source_id=? AND dataset=?", (run.sid, dataset)).fetchone()
            if old and old[0] == digest and not args.force:
                status = "unchanged"
            else:
                mod.load_gar(run, paths[0]) if gar else mod.load(run, paths)
                if not run.imported:
                    raise ValueError("источник не дал ни одной записи")
                db.execute("INSERT INTO dataset_registry(source_id,dataset,sha256,row_count,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(source_id,dataset) DO UPDATE SET sha256=excluded.sha256,row_count=excluded.row_count,updated_at=excluded.updated_at",
                           (run.sid, dataset, digest, run.imported, run.at))
            db.commit()
        except Exception as e:
            db.rollback()
            status = "failed"
            run.imported = 0
            run.bad(f"{type(e).__name__}: {e}"[:400])
        db.execute("INSERT INTO import_history(source_id,started_at,status,received,imported,skipped,errors,message) VALUES(?,?,?,?,?,?,?,?)",
                   (run.sid, run.at, status, run.received, run.imported, run.skipped, run.errors, "; ".join(run.messages)))
        db.commit()
        log.info("%s: %s imported=%s errors=%s %s", dataset, status, run.imported, run.errors, run.messages[:1])
        if status != "unchanged":
            m = meta[key]
            report[dataset] = dict(name=m["name"], status=status, date=run.at, received=run.received, imported=run.imported, skipped=run.skipped,
                                   errors=run.errors, error_samples=run.messages[:5], coverage=m["coverage"] if status == "ok" else "нет данных",
                                   license=m["license"], url=m["url"])
    reindex(db); db.commit()
    db.execute("PRAGMA optimize"); db.execute("PRAGMA wal_checkpoint(TRUNCATE)"); db.execute("PRAGMA journal_mode=DELETE"); db.close()
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
