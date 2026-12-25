"""Temporary: compares invented births with Navamsha. Removed after one use."""

import json
import os
import time
import urllib.error
import urllib.request
from typing import Annotated, Any

from fastapi import APIRouter, Path

router = APIRouter()

# Invented births: year, month, day, hour, minute, latitude, longitude, hours from UTC.
BIRTHS: list[tuple[int, int, int, int, int, float, float, float]] = [
    (1990, 5, 17, 6, 30, 18.52, 73.86, 5.5),
    (1962, 9, 21, 2, 34, 28.61, 77.21, 5.5),
    (1975, 12, 7, 0, 4, 13.08, 80.27, 5.5),
    (1984, 6, 5, 3, 25, 22.57, 88.36, 5.5),
    (1999, 11, 3, 14, 10, 26.91, 75.79, 5.5),
    (2005, 3, 23, 20, 10, 9.93, 76.27, 5.5),
    (2011, 6, 12, 12, 45, 25.32, 82.97, 5.5),
    (2015, 1, 29, 18, 20, 34.08, 74.8, 5.5),
    (1988, 2, 29, 10, 0, 51.51, -0.13, 0.0),
    (2020, 8, 15, 23, 50, -33.87, 151.21, 10.0),
]
PATHS = (
    "/api/v1/kundali/basic",
    "/api/v1/dasha/vimshottari",
    "/api/v1/strength/ashtakavarga",
    "/api/v1/panchang/full",
)


@router.get("/navamsha-check/{number}")
def navamsha_check(number: Annotated[int, Path(ge=0, le=9)]) -> dict[str, Any]:
    key = os.environ.get("NAVAMSHA_API_KEY")
    if not key:
        return {"key": False}
    year, month, date, hours, minutes, latitude, longitude, zone = BIRTHS[number]
    body = json.dumps(
        {
            "year": year,
            "month": month,
            "date": date,
            "hours": hours,
            "minutes": minutes,
            "seconds": 0,
            "latitude": latitude,
            "longitude": longitude,
            "timezone": zone,
            "settings": {
                "observation_point": "geocentric",
                "ayanamsha": "lahiri",
                "node_type": "mean",
            },
        }
    ).encode()
    answers: dict[str, Any] = {}
    for path in PATHS:
        request = urllib.request.Request(  # noqa: S310
            "https://api.navamsha.in" + path,
            data=body,
            headers={
                "X-API-Key": key.strip(),
                "Content-Type": "application/json",
                "User-Agent": "comparison/1.0",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as answer:  # noqa: S310
                answers[path] = json.load(answer)
        except urllib.error.HTTPError as error:
            answers[path] = {"status": error.code}
        except Exception as error:
            answers[path] = {"failed": type(error).__name__}
        time.sleep(0.4)
    return {"key": True, "birth": BIRTHS[number], "answers": answers}
