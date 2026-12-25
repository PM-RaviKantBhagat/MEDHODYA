# Jyotish calculation conventions, version 2026.3 (proposed)

The first five rows, Nakshatra, D9, D10, birth time, Vimshottari Dasha and the Panchang rows are built, in `packages/engine`. The values live in [`2026.3.toml`](../packages/engine/medhodya_engine/conventions/2026.3.toml) (2026.2 is the same without sunrise, 2026.1 also without the Dasha), the sources in [RULE_SOURCES.md](RULE_SOURCES.md), and each chart records the version used. Everything else on this page is still a plan, except Ashtakoota. "Reviewer" means a qualified Jyotish reviewer must confirm it before release.

| Topic | Proposed default | Alternatives kept open | Reviewer |
|---|---|---|---|
| Zodiac | Sidereal | None | |
| Ayanamsa | Lahiri: 23°15'00.658" at 21 March 1956, true equinox, as [Swiss Ephemeris documents it](https://www.astro.com/swisseph/swisseph.htm) for the 1985 Indian Astronomical Ephemeris | Raman, KP | Yes |
| Precession | IAU 2006 | | |
| Planet positions | Apparent, geocentric, JPL DE440 | | |
| Houses | Whole sign (Rashi) for D1 | Sripati (Bhava Chalit) as a second view | Yes |
| Rahu and Ketu | Mean node; Ketu opposite | True node | **Yes, visible effect** |
| Aspects | Full-sign Graha Drishti: all 7th; Mars 4, 8; Jupiter 5, 9; Saturn 3, 10; none for nodes | Node aspects | Yes |
| Nakshatra | 27 equal parts of 13°20', Pada 3°20'. A boundary belongs to the next part | | |
| D9 | Nine parts of 3°20', counted continuously from Aries | | |
| D10 | Ten parts of 3°. Odd signs count from the sign itself, even signs from the ninth | Other published variants | Yes |
| D2 to D60, other charts | By Brihat Parashara Hora Shastra chapter 3, listed in [RULE_SOURCES.md](RULE_SOURCES.md). D30 as rulers only. D40 and D45 not calculated | Other published variants | Yes |
| Transits | Geocentric positions for a chosen moment, counted from the birth Moon's sign and the Lagna's sign | | |
| Dasha | Vimshottari, 120 years, from the Moon's arc in its Nakshatra | By the time spent in the Nakshatra | **Yes** |
| Dasha year | 365.25 days | 360 days, sidereal year | **Yes, moves dates** |
| Dignity | Exaltation, debilitation, own sign, Moolatrikona, friendships from a cited table | | Yes |
| Combustion | Off until a cited table is approved | | Yes |
| Sunrise | Upper edge of the Sun, standard refraction, sea level | Centre of disc, no refraction | Yes |
| Panchang day | Sunrise to next sunrise at the user's location | | |
| Tithi, Karana, Yoga | Moon minus Sun in 12° and 6° steps; Sun plus Moon in 13°20' steps | | |
| Lunar month | Amanta and Purnimanta names both shown | | Yes |
| Year | Shaka and Vikram, completed years, from Chaitra, an extra Chaitra included | Kartika start, as in Gujarat | Yes |
| Rahu Kaal | Daylight in eight equal parts. Part used: Sun 8, Mon 2, Tue 7, Wed 5, Thu 6, Fri 4, Sat 3 | | Yes |
| Gulika, Yamaganda | The same eighths. Gulika: Sun 7, Mon 6, Tue 5, Wed 4, Thu 3, Fri 2, Sat 1. Yamaganda: Sun 5, Mon 4, Tue 3, Wed 2, Thu 1, Fri 7, Sat 6 | | Yes |

Vimshottari order and years: Ketu 7, Venus 20, Sun 6, Moon 10, Mars 7, Rahu 18, Jupiter 16, Saturn 19, Mercury 17.

## Not fixed here on purpose
Ashtakoota is built as rule set `ashtakoota-2026.1`; its tables and exceptions are in [RULE_SOURCES.md](RULE_SOURCES.md). Manglik houses and cancellations, Yoga definitions and all career rules differ between traditions. Each gets its own versioned table with a cited source in Phases 4 to 7. None will be filled in from memory.

## Why the node choice matters
Mean and true Rahu differed by up to 1.8°. In 300 random dates the sign differed in 5.3% and the Nakshatra in 9%. Users comparing us with another app will notice, so the screen states which one is used.

## Birth time
| Situation | Handling |
|---|---|
| Exact | Calculated as entered |
| Approximate | Recalculated for every minute of the range; each result that changes lists all its possible values. A chart from `vargas.py` is left out if anything in it changes |
| Unknown | No ascendant, houses, exact Dasha or divisional charts from `vargas.py`. Planets are checked through the whole local day. Anything that changes is left blank with its possible values listed |
| Near a sign, Nakshatra or Pada boundary | Flagged when within 1 arcminute |
| A time the clock skipped | Refused |
| A time the clock showed twice | The first is used and flagged, unless the user says which |
| Before 1972 | Clock time is taken as Earth-rotation time (UT1). Leap seconds did not exist, and ignoring this would move the Lagna of a birth in 1900 by about 11 arcminutes |
| Birthplace beyond 66° north or south | Refused for now. Programs disagree by half a circle on the Lagna there |

Effect of a small error on the ascendant (1,500 random charts each):

| Shift | D1 changes | D9 changes | D10 changes |
|---|---|---|---|
| 2 minutes | 1.9% | 17.1% | 15.9% |
| 5 minutes | 5.1% | 39.1% | 41.0% |
| 15 minutes | 10.3% | 99.5% | 96.6% |

At the Moon's average speed, one minute moves Dasha dates by 1.5 days (Sun period) to 5 days (Venus period).

## Historical time in India
The IANA database gives +5:21:10 for 1890 and handles wartime time (+6:30 in January 1942 and January 1943). Some Indian cities, Bombay and Calcutta among them, are reported to have kept their own local time after the 1906 standard, and `Asia/Kolkata` cannot represent every such case. Births before 1956 therefore show the offset used and allow a documented override. The exact city rules still need a cited source; until then every Indian birth before 1956 is flagged for a check.
