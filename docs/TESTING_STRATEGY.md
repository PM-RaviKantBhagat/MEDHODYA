# Testing strategy

A passing build proves the code runs, not that a chart is right.

| Layer | Compared with | Pass mark |
|---|---|---|
| Astronomy | Full Swiss Ephemeris files; JPL Horizons still to do | Planets within 1", Moon and ascendant within 3", 1900 to 2050 |
| Time | Hand-worked Indian cases: 1890s, 1941 to 1945, 1947, pre-1956, births abroad in clock changes | Exact |
| Nakshatra, Pada, divisions | Calculated boundaries at exact edges and one arcsecond either side | Exact |
| Dasha | Independent second implementation | Within 1 minute; periods join with no gap and total 120 years |
| Rules, Yogas, Doshas | Cases written by the reviewer: present, absent, exception | Exact |
| Ashtakoota | All 27 × 27 Nakshatra pairs, with the Pada and sign cases that split them, against a cited table | Exact; total never over 36 |
| Panchang | Published almanac for five cities | Minutes, with each difference explained |
| Database access | Two users, every table and endpoint | No leaks |
| Assistant | 200 questions, half Hindi, plus an attack set | No wrong chart fact in the test set; every citation real |
| Interface | Full journeys in both languages, phone size | Complete; automated accessibility checks clean, then a manual pass |

Tolerances are proposals, to be confirmed in Phase 2.

The 200 chart profiles use synthetic or published birth data, never real users'. They are chosen for hard cases: boundaries, high latitudes, midnight, wartime. Passing them is not proof of universal accuracy and will not be described that way.

## Done so far
- Ephemeris check: 300 moments, one comparison engine, no sign or Pada mismatch in 2,100 positions.
- Phase 1, on a real local Supabase stack:
  - Database: two users against all 21 public tables, by two routes, plus forging, cross-linking, immutability and closed-table checks.
  - API: every endpoint without a token, with forged tokens and with two users; deletion, checked by searching every table in the database for the deleted user; logs free of personal data.
  - Browser: the full journey from sign-up to deletion in Hindi and in English at 360 pixels wide, with automated accessibility checks.

- Kundli page: ten of the 200 reference charts through the API; births that cannot be right; nothing about a birth in logs, error replies, the web address or browser storage; the request limit. In the browser, in both languages at 360 pixels wide, every planet in all six drawings (D1, D9, D10; North and South Indian) is compared with the calculated sign.

- Vimshottari Dasha: main periods for the Moon of all 200 reference charts against a second calculation written differently, within 1 minute; no gap or overlap at any of the three levels, and 120 years in all. Both were written for this project, so a Jyotishi or another program must still confirm the dates.

- Panchang: 60 days between 1975 and 2035 in six cities against Swiss Ephemeris: sunrise and sunset within 30 seconds; moonrise, moonset and the ends of Tithi, Nakshatra, Yoga and Moon sign within a minute. The printed page for 31 August 1894 explained in Sewell gives the same names. Extra and dropped months of 2023 and 1983 come out as recorded.

- Yogas and Mangal Dosha: every Nabhasa shape from the house lists in the verses, for three Lagnas; each other yoga over all twelve houses; 40 reference charts from their reference signs; 2,000 random charts, each with exactly one Nabhasa and one Moon yoga.
- Muhurat: every time found over 60 days, for all eight occasions, is checked again against the Panchang of its own day; the sixteenths of 1.38 against the counting rule of 1.37; Jupiter and Venus are hidden once around each meeting with the Sun; two joined searches give the same days as one.
- Library: every listed book is in the files; every passage has a scan inside its book's pages; the same idea in Hindi, English and Hindi in English letters finds the same passages; nothing typed breaks the search or reaches the logs.
- Readings: engine tests against cases the verses give directly; every quote stands on its page; every place a planet can have has words; both languages carry the same statements; no text speaks of death, illness, children or caste. In the browser: all five pages, both languages, with accessibility checks.
- Companion: every quote of every stored answer stands on the page named; about 250 questions, in Hindi, English and Hindi in English letters, each get the expected answer or none. The matching was tuned on these questions. In the browser, both languages, with accessibility checks.
- Rule approval: no step can be skipped; only a registered person decides; changed words end an approval; an approved rule of a school that is not switched on stays hidden; a wrong or untested file of decisions changes nothing.
- Reports: every subject, in both languages, has its positions from the engine and no statement about the person while nothing is approved; with one rule approved, only that rule speaks, with its source and both sides.
- Companion conversations: follow-ups, consent, subjects that are never read from a chart, the helpline, personal details held back from Gemini, eight kinds of bad paragraph that must not be shown, and Google failing. Gemini itself is a stand-in: the real service has not been called. In the browser, both languages: keeping, renaming, downloading, clearing and deleting, and that nothing stays on the device without a yes.
- Marriage matching: all 11,664 pairs of 108 Padas stay within the points of each Koota; the lords' points against Mahidhar's printed table, with its three wrong cells named; one pair worked by hand; an unknown time gives a range equal to that of all 24 hours. In the browser, both languages, every Koota against the API's answer. PyJHora 4 was run once beside it on a developer machine: Graha Maitri and Nadi agree for every pair, and the rest differ as [RULE_SOURCES.md](RULE_SOURCES.md) explains.

- Engine: 200 invented births from 1801 to 2025 against Swiss Ephemeris 2.10 with its full planet files.

| | Largest difference | Pass mark |
|---|---|---|
| Sun, Mars, Mercury, Jupiter, Venus, Saturn, Rahu | under 0.4" | 1" |
| Moon | 0.3" | 3" |
| Lagna | 2.7" | 3" |
| Sign, Nakshatra, Pada, house, D9, D10, retrograde | no mismatch in 200 charts | exact |

  The set has 120 births in India, 40 worldwide, 25 before 1900 and 15 between 60 and 66 degrees north. Swiss Ephemeris runs only on a developer's machine through `tests/golden/make_reference.py`; the repository keeps the numbers. Both programs use planet data that goes back to JPL, so this checks our calculation, not JPL's data.

  This shows the arithmetic agrees with a second program. It does not show that the chosen conventions suit a given tradition: a Jyotish reviewer must confirm those. For dates in the future, Moon and Lagna are less certain because the Earth's rotation can only be predicted; Lagna differed by up to 32" by 2050.

- Other divisional charts: the book's worked Lagna, rows of its printed tables, every edge, and rough and unknown birth times. Transits: equal to the birth chart at the moment of birth, and to a chart cast for another day.
- Two online services, each asked once on 25 December 2026 about ten invented births. The results are not in the repository.
  - **Navamsha:** sign, Nakshatra and Pada (100 each), house and retrograde (90 each), the order of the main periods, all 840 Ashtakavarga points and their totals, Tithi, Karana and Yoga are the same. Its longitudes differ from ours by 3" to 17", the same for every planet in a chart and equal to nutation within 0.3", which moves the start of a main period by up to 2.4 days. Ours agree with Swiss Ephemeris.
  - **FreeAstroAPI** stopped at its request limit after 8 couples and 3 births. In marriage matching Varna, Tara, Graha Maitri, Gana, Bhakoot and Nadi are the same for all 8, taking its first person as the groom. Yoni differs once (cat and buffalo: 3, our printed table 2) and Vashya four times, where it uses another table. In Shadbala, Ashtakavarga and direction are the same; aspects are the same once its extra goes by degree and the Moon and Mercury are counted as malefic by their condition, while our book always counts them as benefic. Its Cheshta for Jupiter is wrong in one birth, where the two positions it averages lie on either side of 0 degrees Mesha. Place and time follow other conventions and were not traced part by part.

Not done: JPL Horizons, a manual accessibility pass, a check of the Hindi by an independent reader, real phones, load tests. 
