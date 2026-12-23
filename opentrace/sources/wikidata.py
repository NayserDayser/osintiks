import httpx
from opentrace.config import USER_AGENT
from opentrace.sources.base import SourceAdapter

class WikidataOrganizations(SourceAdapter):
    name = "Wikidata — organizations"
    endpoint = "https://query.wikidata.org/sparql"

    async def search(self, query: str) -> list[dict]:
        query = query.strip()
        if len(query) < 2:
            return []
        # Search is constrained to organization entities; no person properties are queried.
        safe_query = query.replace("\\", " ").replace('"', ' ')[:120]
        sparql = f'''
        SELECT DISTINCT ?item ?itemLabel ?description WHERE {{
          ?item wdt:P31/wdt:P279* wd:Q43229.
          ?item rdfs:label ?label.
          FILTER(LANG(?label) IN ("en","ru")).
          FILTER(CONTAINS(LCASE(STR(?label)), LCASE("{safe_query}"))).
          OPTIONAL {{ ?item schema:description ?description FILTER(LANG(?description) IN ("en","ru")) }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "ru,en". }}
        }} LIMIT 25
        '''
        headers = {"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"}
        async with httpx.AsyncClient(timeout=20, headers=headers) as client:
            response = await client.get(self.endpoint, params={"query": sparql, "format": "json"})
            response.raise_for_status()
            bindings = response.json().get("results", {}).get("bindings", [])
        results = []
        for row in bindings:
            uri = row.get("item", {}).get("value", "")
            results.append({
                "name": row.get("itemLabel", {}).get("value", "Без названия"),
                "description": row.get("description", {}).get("value", ""),
                "source": self.name,
                "source_url": uri,
                "external_id": uri.rsplit("/", 1)[-1],
                "is_organization": True,
            })
        return results
