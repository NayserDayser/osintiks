"""Справочник БИК Банка России (зеркало molodsom/bik): банки и органы казначейства."""
import csv, re
from src.common import git_fetch

def files():
    return [git_fetch("molodsom/bik") / "output" / "latest.csv"]

GOV = re.compile(r"(УФК|казначейств|Министерств|Управление|ГУ Банка России|Отделение.*Банка России)", re.I)

def load(run, paths):
    url = "https://www.cbr.ru/PSystem/payment_system/"
    regions = {o[:2]: i for i, o in run.db.execute("SELECT id,okato FROM regions WHERE okato<>'' AND substr(okato,3,1)='0'")}
    with open(paths[0], encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            run.received += 1
            # иностранные участники и физлица-предприниматели не берутся
            if r["cntrcd"] != "RU" or not r["namep"] or r["namep"].startswith("ИП "):
                run.skipped += 1; continue
            city = " ".join(filter(None, (r["tnp"], r["nnp"])))
            address = ", ".join(filter(None, (r["ind"], city, r["adr"])))
            raw = {k: r[k] for k in ("bic", "namep", "rgn", "pttype", "regn", "englname")}
            if GOV.search(r["namep"]):
                kind, etype = "Казначейство / орган власти / Банк России", "government_entity"
                eid = run.upsert("government_entities", r["bic"], url=url, name=r["namep"], kind=kind, address=address, region_id=regions.get(r["rgn"]), settlement_name=r["nnp"], raw=raw)
            else:
                run.db.execute("INSERT OR IGNORE INTO organization_categories(name) VALUES('Банк / участник расчётов')")
                cat = run.db.execute("SELECT id FROM organization_categories WHERE name='Банк / участник расчётов'").fetchone()[0]
                etype = "organization"
                eid = run.upsert("organizations", r["bic"], url=url, name=r["namep"], category_id=cat, address=address, region_id=regions.get(r["rgn"]), settlement_name=r["nnp"], raw=raw)
            run.upsert("entity_identifiers", r["bic"], url=url, entity_type=etype, entity_id=eid, scheme="BIC", value=r["bic"])
            run.imported += 1
