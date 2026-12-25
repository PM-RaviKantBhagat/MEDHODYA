"""Temporary: compares invented births with FreeAstroAPI. Removed after one use."""

import json
import os
import time
import urllib.error
import urllib.request
from typing import Annotated, Any

from fastapi import APIRouter, Path

router = APIRouter()

# Invented births: year, month, day, hour, minute, latitude, longitude, time zone.
BIRTHS: list[tuple[int, int, int, int, int, float, float, str]] = [
    (1990, 5, 17, 6, 30, 18.52, 73.86, "Asia/Kolkata"),
    (1962, 9, 21, 2, 34, 28.61, 77.21, "Asia/Kolkata"),
    (1975, 12, 7, 0, 4, 13.08, 80.27, "Asia/Kolkata"),
    (1984, 6, 5, 3, 25, 22.57, 88.36, "Asia/Kolkata"),
    (1999, 11, 3, 14, 10, 26.91, 75.79, "Asia/Kolkata"),
    (2005, 3, 23, 20, 10, 9.93, 76.27, "Asia/Kolkata"),
    (2011, 6, 12, 12, 45, 25.32, 82.97, "Asia/Kolkata"),
    (2015, 1, 29, 18, 20, 34.08, 74.8, "Asia/Kolkata"),
    (1988, 2, 29, 10, 0, 51.51, -0.13, "Europe/London"),
    (2020, 8, 15, 23, 50, -33.87, 151.21, "Australia/Sydney"),
]


def birth(number: int) -> dict[str, Any]:
    names = ("year", "month", "day", "hour", "minute", "lat", "lng", "tz_str")
    chosen = dict(zip(names, BIRTHS[number % 10], strict=True))
    return chosen | {"ayanamsha": "lahiri", "house_system": "whole_sign", "node_type": "mean"}


def ask(path: str, body: dict[str, Any], key: str) -> Any:
    request = urllib.request.Request(  # noqa: S310
        "https://api.freeastroapi.com/api/v2/vedic/" + path,
        data=json.dumps(body).encode(),
        headers={
            "x-api-key": key,
            "Content-Type": "application/json",
            "User-Agent": "comparison/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as answer:  # noqa: S310
            return json.load(answer)
    except urllib.error.HTTPError as error:
        return {"status": error.code}
    except Exception as error:
        return {"failed": type(error).__name__}


@router.get("/free-astro-check/{number}")
def free_astro_check(number: Annotated[int, Path(ge=0, le=9)]) -> dict[str, Any]:
    key = (os.environ.get("Free_Astro") or "").strip()  # noqa: SIM112
    if not key:
        return {"key": False}
    strength = ask("strength", birth(number), key)
    time.sleep(1.2)
    couple = {"person1": birth(number), "person2": birth(number + 3)}
    match = ask("match", couple, key)
    return {"key": True, "births": BIRTHS, "strength": strength, "match": match}
