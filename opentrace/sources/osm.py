"""Поиск организаций и учреждений через публичный OpenStreetMap / Overpass API."""
import re
import httpx

from opentrace.config import USER_AGENT


class OpenStreetMapSearch:
    name = "OpenStreetMap — организации и учреждения"
    endpoint = "https://overpass-api.de/api/interpreter"

    async def search(self, query: str) -> list[dict]:
        query = query.strip()
        if len(query) < 2:
            return []
        # Escape user input before embedding it in the Overpass regular expression.
        safe = re.escape(query[:100])
        overpass = f"""
        [out:json][timeout:20];
        (
          nwr["name"~"{safe}",i]["office"];
          nwr["name"~"{safe}",i]["amenity"~"^(university|college|school|hospital|clinic|police|fire_station|townhall|courthouse|library|community_centre)$"];
          nwr["name"~"{safe}",i]["shop"];
          nwr["name"~"{safe}",i]["craft"];
          nwr["name"~"{safe}",i]["healthcare"];
          nwr["name"~"{safe}",i]["government"];
          nwr["name"~"{safe}",i]["operator"];
          nwr["name"~"{safe}",i]["brand"];
        );
        out center tags 25;
        """
        headers = {"User-Agent": USER_AGENT}
        async with httpx.AsyncClient(timeout=30, headers=headers) as client:
            response = await client.post(self.endpoint, data={"data": overpass})
            response.raise_for_status()
            elements = response.json().get("elements", [])
        results = []
        for element in elements:
            tags = element.get("tags", {})
            name = tags.get("name")
            if not name:
                continue
            object_type = element.get("type", "node")
            object_id = str(element.get("id", ""))
            details = [f"{key}: {value}" for key, value in tags.items()
                       if key in {"office", "amenity", "shop", "craft", "healthcare",
                                  "government", "operator", "brand", "addr:city",
                                  "website", "contact:website", "wikidata"}]
            results.append({
                "name": name[:500],
                "description": "; ".join(details)[:4000],
                "source": self.name,
                "source_url": f"https://www.openstreetmap.org/{object_type}/{object_id}",
                "external_id": f"{object_type}/{object_id}",
                "is_organization": True,
            })
        return results
