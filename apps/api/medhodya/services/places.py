"""Birthplace search in our own copy of GeoNames, so a birthplace is never sent to another company.

Place data: GeoNames, https://www.geonames.org, CC BY 4.0. Made by scripts/build_places.py.
"""

import gzip
import unicodedata
from bisect import bisect_left
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files


@dataclass(frozen=True, slots=True)
class Place:
    id: int
    name: str
    name_hi: str | None
    region: str | None
    region_hi: str | None
    country: str  # ISO code
    latitude: float
    longitude: float
    timezone: str
    population: int


def _plain(text: str) -> str:
    """Lower case without accents. Devanagari vowel signs are kept: they are letters, not accents."""
    letters = unicodedata.normalize(
        "NFKD", text.replace("\u093c", "")
    )  # a Nukta is often left out when typing
    return " ".join(
        "".join(c for c in letters if not "\u0300" <= c <= "\u036f" and c != "\u093c").casefold().split()
    )


@lru_cache
def _index() -> tuple[list[tuple[str, int, bool]], list[Place]]:
    raw = gzip.decompress((files("medhodya") / "data/places.tsv.gz").read_bytes()).decode()
    places: list[Place] = []
    keys: list[tuple[str, int, bool]] = []
    for n, line in enumerate(raw.splitlines()):
        id_, name, name_hi, others, region, region_hi, country, lat, lon, zone, population = line.split("\t")
        places.append(
            Place(int(id_), name, name_hi or None, region or None, region_hi or None, country, float(lat),
                  float(lon), zone, int(population))
        )  # fmt: skip
        main = {_plain(name), _plain(name_hi)} - {""}
        keys += [(k, n, True) for k in main]
        keys += [(k, n, False) for k in {_plain(o) for o in others.split("|")} - main - {""}]
    keys.sort()
    return keys, places


def search(query: str, limit: int = 8) -> list[Place]:
    """Places whose name begins with the query. Whole names first, then India, then larger places."""
    wanted = _plain(query.split(",")[0])
    if len(wanted) < 2:
        return []
    keys, places = _index()
    best: dict[int, tuple[bool, bool, bool, int]] = {}
    for i in range(bisect_left(keys, (wanted, -1, False)), len(keys)):
        key, n, is_main = keys[i]
        if not key.startswith(wanted):
            break
        place = places[n]
        rank = (key != wanted, place.country != "IN", not is_main, -place.population)
        best[n] = min(best.get(n, rank), rank)
    return [places[n] for n in sorted(best, key=best.__getitem__)[:limit]]
