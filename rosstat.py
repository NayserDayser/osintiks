"""ОКТМО: снимок открытых данных Росстата, опубликованный в prog815/oktmo."""
import gzip, json
from src.common import git_fetch
from src.regions import prefix, region_map

def files():
    d = git_fetch("prog815/oktmo")
    return [d / "oktmo.json.gz", d / "oktmo_meta.json.gz"]

def load(run, paths):
    with gzip.open(paths[0], "rt", encoding="utf-8") as f:
        rows = json.load(f)   # ~1,7 МБ в сжатом виде
    rm, mo = region_map(run.db), {}
    for row in sorted(rows, key=lambda r: len(r[0])):
        run.received += 1
        if len(row) < 3 or len(row[0]) not in (8, 11) or not row[1]:
            run.skipped += 1; continue
        code, name, date = row[:3]
        run.upsert("classifiers", code, classifier="ОКТМО", code=code, name=name, valid_from=date)
        rid = rm.get(prefix(code))
        if len(code) == 8:
            mo[code] = run.upsert("municipalities", code, name=name, region_id=rid, oktmo=code)
        else:
            kind, _, rest = name.partition(" ")
            if not (rest and kind.islower()):
                kind, rest = None, name
            run.upsert("settlements", code, name=rest, type=kind, region_id=rid, municipality_id=mo.get(code[:8]), oktmo=code)
        run.imported += 1
