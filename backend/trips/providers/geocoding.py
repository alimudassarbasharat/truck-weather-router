"""Place search through Photon, which allows search-as-you-type."""

from django.conf import settings
from django.core.cache import cache

from .http import get_json


def search(query: str, limit: int = 5) -> list[dict]:
    key = f"geo:{query.lower()}:{limit}".replace(" ", "_")
    if (cached := cache.get(key)) is not None:
        return cached
    data = get_json(f"{settings.PHOTON_URL}/api/", {"q": query, "limit": limit, "lang": "en"}, "place search")
    places = []
    for feature in data.get("features", []):
        props = feature["properties"]
        lon, lat = feature["geometry"]["coordinates"]
        parts = [props.get("name"), props.get("state"), props.get("country")]
        label = ", ".join(dict.fromkeys(p for p in parts if p))
        places.append({"label": label, "lat": lat, "lon": lon})
    cache.set(key, places, 24 * 3600)
    return places
