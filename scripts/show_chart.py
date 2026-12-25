"""Prints one chart, for checking against another program.

    npm run chart -- 1990-05-17 06:30 18.52 73.86
    npm run chart -- 1990-05-17 unknown 18.52 73.86
    npm run chart -- 1990-05-17 06:30 18.52 73.86 --about 15 --zone Asia/Kolkata

Latitude and longitude are in degrees, north and east positive. Nothing is saved or sent.
"""

import argparse
from datetime import date, time

from medhodya_engine import BirthInput, calculate
from medhodya_engine.chart import Position

SIGNS = "Mesha Vrishabha Mithuna Karka Simha Kanya Tula Vrishchika Dhanu Makara Kumbha Meena".split()
NAKSHATRAS = (
    "Ashwini,Bharani,Krittika,Rohini,Mrigashira,Ardra,Punarvasu,Pushya,Ashlesha,Magha,Purva Phalguni,"
    "Uttara Phalguni,Hasta,Chitra,Swati,Vishakha,Anuradha,Jyeshtha,Mula,Purva Ashadha,Uttara Ashadha,"
    "Shravana,Dhanishta,Shatabhisha,Purva Bhadrapada,Uttara Bhadrapada,Revati"
).split(",")


def show(p: Position, field: str, names: list[str] | None = None) -> str:
    value = getattr(p, field)
    if value is None and field not in p.varies:
        return "-"
    values = p.varies.get(field, (value,)) if value is None else (value,)
    text = "/".join(names[v - 1] if names else str(v) for v in values)
    return text + ("*" if value is not None and field in p.varies else "")


def degrees(value: float | None) -> str:
    if value is None:
        return "-"
    seconds = int(value * 3600)
    return f"{seconds // 3600:02}°{seconds // 60 % 60:02}'{seconds % 60:02}\""


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("date", type=date.fromisoformat)
    ask.add_argument("time", help="24-hour clock, or unknown")
    ask.add_argument("latitude", type=float)
    ask.add_argument("longitude", type=float)
    ask.add_argument("--zone", default="Asia/Kolkata")
    ask.add_argument("--about", type=int, metavar="MINUTES", help="how far out the time could be")
    a = ask.parse_args()
    unknown = a.time == "unknown"
    chart = calculate(
        BirthInput(
            a.date, a.latitude, a.longitude, a.zone,
            None if unknown else time.fromisoformat(a.time),
            "unknown" if unknown else "approximate" if a.about else "exact", a.about,
        )
    )  # fmt: skip
    print(f"UTC {chart.utc:%Y-%m-%d %H:%M:%S}, offset {chart.utc_offset_seconds / 3600:+.4f} h")
    print(f"Lahiri ayanamsa {degrees(chart.ayanamsa_degrees)}, {chart.node_type} node, whole-sign houses")
    print(f"Conventions {chart.convention_version} (proposed), engine {chart.engine_version}\n")
    rows = [("", "Sign", "Degree", "Nakshatra", "Pada", "House", "D9", "D10", "")]
    for name, p in ([("Lagna", chart.ascendant)] if chart.ascendant else []) + list(chart.planets.items()):
        notes = ("R " if p.retrograde else "") + ("near an edge" if p.near_boundary else "")
        rows.append((
            name.capitalize(), show(p, "sign", SIGNS), degrees(p.degree), show(p, "nakshatra", NAKSHATRAS),
            show(p, "pada"), "1" if name == "Lagna" else show(p, "house"), show(p, "d9", SIGNS),
            show(p, "d10", SIGNS), notes,
        ))  # fmt: skip
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    print("\n".join("  ".join(c.ljust(w) for c, w in zip(r, widths, strict=True)).rstrip() for r in rows))
    if any("*" in c for r in rows for c in r):
        print("\n* could be different within the stated margin")
    if chart.warnings:
        print("\nNotes: " + ", ".join(chart.warnings))


main()
