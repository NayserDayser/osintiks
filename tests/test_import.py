import json
from opentrace.sources.local_import import load_local_file

def test_json_import(tmp_path):
    p = tmp_path / "data.json"
    p.write_text(json.dumps([{"name":"Example Org","description":"demo"}]), encoding="utf-8")
    rows = load_local_file(str(p))
    assert rows[0]["name"] == "Example Org"
    assert rows[0]["is_organization"] is True
