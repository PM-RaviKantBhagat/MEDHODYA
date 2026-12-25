import random, math, datetime as dt, statistics as st
from zoneinfo import ZoneInfo
import swisseph as swe
from skyfield.api import load, load_file, wgs84
from skyfield.framelib import ecliptic_frame
from skyfield.nutationlib import iau2000a_radians
import naif_de440, os, glob

ts = load.timescale(builtin=True)
eph = load_file(glob.glob("v/lib/python3*/site-packages/naif_de440/de440.bsp")[0])
A0 = 23.250182778 - 0.004658035
T0 = 2435553.5


def pA(jd):
    T = (jd - 2451545) / 36525
    return (5028.796195 * T + 1.1054348 * T * T + 0.00007964 * T**3) / 3600


def ayan(jd):
    return A0 + pA(jd) - pA(T0)


B = {
    "Sun": "sun",
    "Moon": "moon",
    "Mars": "mars barycenter",
    "Mercury": "mercury",
    "Venus": "venus",
    "Jupiter": "jupiter barycenter",
    "Saturn": "saturn barycenter",
}


def meannode(jd):
    T = (jd - 2451545) / 36525
    return (125.0445479 - 1934.1362891 * T + 0.0020754 * T * T + T**3 / 467441 - T**4 / 60616000) % 360


def lagna(t, lat, lon):
    e = math.radians(23.439291 - 0.0130042 * ((t.tt - 2451545) / 36525)) + iau2000a_radians(t)[1]
    r = math.radians(t.gast * 15 + lon)
    f = math.radians(lat)
    return (
        math.degrees(math.atan2(math.cos(r), -(math.sin(r) * math.cos(e) + math.tan(f) * math.sin(e)))) % 360
    )


d = lambda a, b: abs((a - b + 180) % 360 - 180) * 3600
random.seed(7)
N = 300
err = {k: [] for k in list(B) + ["MeanNode", "Lagna"]}
nk = []
signs = 0
tot = 0
nodeS = 0
nodeN = 0
swe.set_sid_mode(swe.SIDM_LAHIRI)
fl = swe.FLG_MOSEPH | swe.FLG_SIDEREAL
for i in range(N):
    jdut = swe.julday(1920, 1, 1) + random.random() * 365.25 * 107
    lat = random.uniform(8, 35)
    lon = random.uniform(68, 97)
    t = ts.ut1_jd(jdut)
    dpsi = math.degrees(iau2000a_radians(t)[0])
    ay = ayan(t.tt)
    o = eph["earth"].at(t)
    for k, b in B.items():
        L = (o.observe(eph[b]).apparent().frame_latlon(ecliptic_frame)[1].degrees - dpsi - ay) % 360
        S = swe.calc(t.tt, getattr(swe, k.upper()), fl)[0][0]
        err[k].append(d(L, S))
        tot += 1
        signs += int(L / 30) != int(S / 30) or int(L / (10 / 3)) != int(S / (10 / 3))
    L = (meannode(t.tt) - ay) % 360
    M = swe.calc(t.tt, swe.MEAN_NODE, fl)[0][0]
    T = swe.calc(t.tt, swe.TRUE_NODE, fl)[0][0]
    err["MeanNode"].append(d(L, M))
    nk.append(d(M, T) / 3600)
    nodeS += int(M / 30) != int(T / 30)
    nodeN += int(M / (40 / 3)) != int(T / (40 / 3))
    c, am = swe.houses_ex(jdut, lat, lon, b"W", fl)
    err["Lagna"].append(d((lagna(t, lat, lon) - dpsi - ay) % 360, am[0]))
print("N", N, "arcsec max/median")
for k, v in err.items():
    print(k, round(max(v), 2), round(st.median(v), 2))
print("sign/pada mismatches", signs, "of", tot)
print("mean vs true node max deg", max(nk), "sign differs", nodeS / N, "nakshatra differs", nodeN / N)
print("ayan 1956-03-21", ayan(T0), "2000", ayan(2451545), "2026-12-25", ayan(swe.julday(2026, 12, 25)))
print("--- tz Asia/Kolkata")
z = ZoneInfo("Asia/Kolkata")
for y, m in [
    (1890, 1),
    (1930, 1),
    (1941, 11),
    (1942, 1),
    (1942, 7),
    (1943, 1),
    (1945, 11),
    (1950, 1),
    (1960, 1),
]:
    print(y, m, dt.datetime(y, m, 15, 12, tzinfo=z).utcoffset())
print(
    "moon deg/min avg",
    13.176 / 1440,
    "dasha days per min:",
    [(p, round(13.176 / 1440 / (40 / 3) * y * 365.25, 2)) for p, y in (("Sun", 6), ("Venus", 20))],
)


# birth time shift 5 min -> lagna D1/D9/D10 change
def dv(L, n):
    s = int(L / 30)
    p = int((L % 30) / (30 / n))
    if n == 9:
        return int(L / (10 / 3)) % 12
    if n == 10:
        return (s + p if s % 2 == 0 else s + 8 + p) % 12
    return s


for m in (2, 5, 15, 30):
    c = [0, 0, 0]
    for i in range(1500):
        jd = 2440000 + random.random() * 20000
        lat = random.uniform(8, 35)
        lon = random.uniform(68, 97)
        a = swe.houses_ex(jd, lat, lon, b"W", fl)[1][0]
        b = swe.houses_ex(jd + m / 1440, lat, lon, b"W", fl)[1][0]
        for j, n in enumerate((1, 9, 10)):
            c[j] += dv(a, n) != dv(b, n)
    print(m, "min: lagna changes D1/D9/D10 %", [round(x / 15, 1) for x in c])
