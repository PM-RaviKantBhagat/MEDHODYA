import tomllib
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files

DEFAULT_VERSION = "2026.3"


@dataclass(frozen=True)
class Conventions:
    version: str
    ayanamsa: str
    ayanamsa_anchor_tt: float
    ayanamsa_anchor_degrees: float
    node_type: str
    house_system: str
    boundary_arcseconds: float
    dasha_year_days: float | None  # None in versions released before Dashas were added
    refraction_arcminutes: float | None  # None in versions released before the Panchang was added


@lru_cache
def load_conventions(version: str = DEFAULT_VERSION) -> Conventions:
    data = tomllib.loads((files(__name__) / f"{version}.toml").read_text("utf-8"))
    found = Conventions(
        version=data["version"],
        ayanamsa=data["ayanamsa"]["name"],
        ayanamsa_anchor_tt=data["ayanamsa"]["anchor_date_tt"],
        ayanamsa_anchor_degrees=data["ayanamsa"]["anchor_degrees"],
        node_type=data["nodes"]["type"],
        house_system=data["houses"]["system"],
        boundary_arcseconds=data["boundaries"]["flag_within_arcseconds"],
        dasha_year_days=data.get("dasha", {}).get("year_days"),
        refraction_arcminutes=data.get("sunrise", {}).get("refraction_arcminutes"),
    )
    if (found.ayanamsa, found.house_system) != ("lahiri", "whole_sign") or found.node_type not in (
        "mean",
        "true",
    ):
        raise ValueError(f"conventions {version} ask for something this engine cannot calculate")
    return found
