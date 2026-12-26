# Sources of Jyotish rules

Where each table and rule in the engine comes from. The texts were read from scans turned into text by a computer, so a person must compare each passage with the page image. **No Jyotish reviewer has approved anything here yet**, and the site says so beside each result.

## How a rule gets approved
On 26 December 2026 the founder reported that a Jyotishi, Dr. Anand Shastri, had read everything and approved all the rules. All 307 are recorded as active on that report. **What the record does not show:** which file or page he read, or that he signed it. He did not use the desk. So nothing here proves that he saw this exact wording, and 95 of the rules have no quote that a test could match to its page. He is asked to confirm the wording on a sheet of all the rules.

```mermaid
stateDiagram-v2
  candidate --> evidence_verified: its quote is found on the page (a test)
  evidence_verified --> expert_review
  candidate --> expert_review
  expert_review --> approved: the reviewer
  expert_review --> rejected: the reviewer, with a reason
  approved --> active: the reviewer
  active --> revoked: the reviewer, with a reason
```

- **Where rules are:** [`rules.toml`](../apps/api/medhodya/data/rules/rules.toml) and the readings' own files. [`rules/`](../apps/api/medhodya/rules/__init__.py) puts them in one list.
- **Who may decide:** only people the founder names in [`reviewers.toml`](../apps/api/medhodya/data/rules/reviewers.toml). An AI is never one.
- **The desk:** `/review` shows each rule beside its page, its words in both languages, open questions and history, and which rules a birth meets. The reviewer's decisions are downloaded as a file. Nothing on the desk changes the site.
- **Approved on paper:** `scripts/approval_file.py` writes the decisions of a named reviewer who read the rules elsewhere, with what they read and when.
- **Applying them:** `uv run python scripts/apply_review.py FILE` checks the file; `--write` adds it to `reviews.jsonl` and takes it out again if the rule tests fail. The change then goes through a pull request, under a person's name. The script checks that a named person is given. It cannot prove who made the file, so whoever merges it confirms that with the reviewer.
- **What an approval covers:** exactly the words, condition and passages at that moment. If any of them changes, the approval ends by itself.
- **What users see:** a rule speaks only when it is active, the rules it depends on are active, and its school is switched on in `reviewers.toml`. All four schools here are on since 26 December 2026. Asked whether Brihat Jataka, which is Varahamihira's, may be used, the founder answered "all". Each rule still names its own book.

## Vimshottari Dasha

Built in [`dasha.py`](../packages/engine/medhodya_engine/dasha.py).

| Rule | Source passages |
|---|---|
| From Krittika, in groups of nine: Sun 6, Moon 10, Mars 7, Rahu 18, Jupiter 16, Saturn 19, Mercury 17, Ketu 7, Venus 20 years | Brihat Parashara Hora Shastra, ed. Shridhar Jatashankar, 1899, chapter 35, verses 12 to 15 (about p. 219). Laghu Parashari, with the Udda Pradipodyota commentary, 1894. T. S. Narayanaswami Iyer, *A Guide to Hindu Astrology*, 1889, chapter XIV, pp. 31 to 33 |
| Share used up at birth: the Moon's arcminutes divided by 800, the remainder over 800 | Brihat Parashara Hora Shastra, same edition, chapter 36, verse 8 (pp. 261 to 262) |
| A part of a period is the product of the two lords' years, divided by 120 | Laghu Parashari and Madhya Parashari, ed. S. R. Jha. Iyer, as above |

**For the reviewer to settle**

1. **Length of the year.** None of these passages states it. We use 365.25 days. Iyer's sums use months of 30 days, which would make a year of 360 days and bring every later date forward by 5.25 days for each year of life. Some programs use the sidereal year of 365.2564 days, or the Sun's true return, which differ from ours by at most a few days.
2. **Arc or time.** Laghu Parashari and Iyer measure the share used up by the *time* the Moon spends in the Nakshatra, not by its arc. The two differ a little because the Moon's speed changes. We use arc, as Brihat Parashara Hora Shastra does.

## Panchang

Built in [`panchang.py`](../packages/engine/medhodya_engine/panchang.py). "Sewell" is Robert Sewell and S. B. Dikshit, *The Indian Calendar*, 1896.

| Rule | Source passages |
|---|---|
| The weekday begins at sunrise | Sewell, article 5 |
| Tithi: 12 degrees of the Moon from the Sun. Nakshatra: 13 degrees 20 minutes. Yoga: the same step in the sum of the two. Karana: half a Tithi | Sewell, articles 7 to 10; names in Table VIII |
| Karanas: seven repeat eight times from the second half of the first bright Tithi; four come once | Sewell, article 40 and Table VIII |
| A lunar month is named from the sign the Sun is in at its first moment, Mina giving Chaitra. No Sankranti makes it Adhika; two drop a name | Sewell, articles 14, 45 and 46 |
| Purnimanta: the dark half takes the name of the following month | Sewell, article 51 |
| Shaka and Vikram years 135 apart; an extra Chaitra begins the year | Sewell, article 52 and the notes to its tables |
| Rahu Kaal and Gulika | C. Venkata Rao, *Astrology and its Connection with Vedanta*, 1899, chapter VI, p. 27, for a day from 6 to 6 |
| Gulika and Yamaganda: eighths of the daylight go to the lords of the days in turn, starting with the lord of the day; Saturn's is Gulika, Jupiter's Yamaghantaka | Brihat Parashara Hora Shastra, ed. Shridhar Jatashankar, 1899, verses 67 to 70 of the chapter on Gulika (p. 11) |

**For the reviewer to settle**

1. **Rahu Kaal source.** The only one found is a modern book of 1899 from South India. No classical passage was found for it.
2. **Unequal days.** The 1899 hours are for a day of twelve hours. We divide the actual daylight, as Parashara does for Gulika.
3. **Dropped months** (1963, 1982-83, 2123-24): regions name them differently.

## Muhurat

Built in [`muhurat.py`](../packages/engine/medhodya_engine/muhurat.py) as `muhurat-2026.1`. A time is shown only when every rule in this table holds. Verses are of Muhurta Chintamani, read from the page images of the editions named under "Marriage matching"; pages are Mahidhar's (1905) unless marked.

| Rule | Source passages |
|---|---|
| Classes of Nakshatra: fixed, moving, fierce, quick, gentle | 2.2 to 2.8, p. 43 |
| For every occasion: no Vyatipata or Vaidhriti Yoga, no Bhadra (Vishti Karana), no new moon, no dropped or repeated Tithi, no Adhika or Kshaya month, not the first 3 ghatis of Vishkambha and Vajra | 1.34, pp. 29 and 30 |
| Not the first half of Parigha, nor the first 5 ghatis of Shula, 6 of Ganda and Atiganda, 9 of Vyaghata | 1.35, p. 30 |
| Tithis 4, 6, 8, 9, 12, 14: not the first 8, 9, 14, 25, 10, 5 ghatis | 1.36, p. 30 |
| Sixteenths of the daylight to avoid on each weekday; no fault at night | 1.37 to 1.39, pp. 30 to 32 |
| Not while Jupiter or Venus is set, young or old: marriage, first haircut, moving into a new house | 1.47, p. 35; 5.26 to 5.28, p. 84 |
| Old before setting: Venus 15 days in the east, 5 in the west. Young after rising: 3 in the east, 10 in the west. Jupiter 15 each | 5.27, p. 84 |
| Set: Jupiter within 11 degrees of rising or setting time from the Sun; Venus 8 at its near meeting, 10 at its far one | Surya Siddhanta, tr. Burgess, 9.6 to 9.8 |
| Naming | 5.11, p. 80 |
| First solid food | 5.17, p. 81 |
| First haircut | 5.29, p. 85 |
| First letters; starting studies | 5.37 and 5.38, p. 87 |
| Opening a shop | 2.17, pp. 46 and 47 |
| Marriage: the Sun's signs; Nakshatras, Tithis and weekdays; the star that spoils each star | 6.13, p. 98; 6.53, p. 113; 6.54, p. 114 |
| Moving into a new house: months and Nakshatras; the dark half to its tenth; Tithis and weekdays | 13.1 with Vasishtha, Piyushadhara pp. 447 and 448; 13.4, p. 452 |

**Printing we did not follow:** Mahidhar's Hindi leaves out sixteenth 14 on Friday and 12 on Saturday, and Tithis 8 and 12 for the first haircut. His verses have them, and the first two also follow from 1.37.

**Not checked, and said so on the page:** the rising sign, birth stars, birth month and birth Tithi, the parents' Shraddha day, Mahapata, eclipses, the finer faults of the marriage chapter (Latta, Jamitra and others), Anadhyaya, and Nakshatras by the direction of the door.

**For the reviewer to settle**

1. **Marriage in Vrishchika.** 6.13 allows the Sun in Vrishchika, but 5.26 rules out the southward half of the year for marriage. We follow 6.13, which is about marriage alone.
2. **Venus and Jupiter.** These limits keep Venus set for longer than some printed Panchangs do. The verse on youth and old age also records shorter periods of 10, 7 or 3 days. We use the first.
3. **Which occasions wait for Venus and Jupiter.** 1.47 does not name shops, first letters or studies. Those days carry a warning instead. Naming and first food are exempt at their own time.
4. **Jupiter in Simha or Makara, or with the Sun** (1.48 to 1.52): the verses limit this by region, so the day carries a warning.
5. **Vedha.** Any planet but the Moon anywhere in the paired Nakshatra spoils the time. The verse also allows counting by Pada, which would open more times.
6. **Months.** Counted to the full moon (Purnimanta), as the commentary on 13.1 does.
7. **Our own choices, without a passage.** Everything but marriage is kept to daylight. Times shorter than one ghati are left out. Tithis and Yogas are divided into 60 equal ghatis.
8. **Tithis 6, 8 and 12** are used after their first ghatis, which 1.36 allows only when needed.
9. **Rahu Kaal** is not in this book and is not cut out. Holashtaka (1.40) is kept only in some regions and is not marked.

## Yogas and Mangal Dosha

Built in [`yogas.py`](../packages/engine/medhodya_engine/yogas.py) as `yogas-2026.1`. Houses are whole signs from the Lagna. Rahu and Ketu take no part.

- "Iyer" is Brihat Jataka, translated by N. Chidambaram Iyer, 1885. Every rule used was also compared with the Sanskrit text in GRETIL (`sa_varAhamihira-bRhajjAtaka`).
- "BPHS" is Brihat Parashara Hora Shastra, Shridhar Jatashankar edition, 1899, first part, chapter 22 ([scan](https://archive.org/details/xpnh_brihat-parashara-hora-shastra-purva-uttara-khanda-subodhini-shridhar-jatash)). Read from the scan's computer text only; the page images could not be reached.
- "Laghu Parashari" is Sitaram Jha's edition ([scan](https://archive.org/details/LaghuParashariSRJha)). Pages 50 to 53 were read from the page images.

| Yoga | Rule used | Passage |
|---|---|---|
| Ruchaka, Bhadra, Hamsa, Malavya, Shasha | Mars, Mercury, Jupiter, Venus, Saturn in own or exaltation sign and in a kendra from the Lagna | Brihat Samhita, GRETIL 68.1 to 68.2 (chapter 69 in Iyer's translation). Exaltation signs: Brihat Jataka 1.13 |
| Nabhasa (32, one per chart) | The shape, kind and number of signs filled by the seven planets | Brihat Jataka 12.2 to 12.19, Iyer pp. 121 to 135 |
| Sunapha, Anapha, Durudhura, Kemadruma | Mars to Saturn in the 2nd, the 12th, both or neither from the Moon | Brihat Jataka 13.3 to 13.6, Iyer pp. 137 to 140 |
| Adhi | Mercury, Jupiter and Venus all in the 6th, 7th or 8th from the Moon | Brihat Jataka 13.2, Iyer p. 136 |
| Benefics in growing houses | All three in 3, 6, 10 or 11 from the Lagna or the Moon | Brihat Jataka 13.9, Iyer p. 141 |
| Gajakesari | Jupiter in a kendra from the Moon | BPHS 22.1 to 22.2, p. 146 |
| Amala | Mercury, Jupiter or Venus in the 10th from the Lagna or the Moon | BPHS 22.3 to 22.5, p. 146 |
| Khadga | Lords of 2 and 9 in each other's houses, Lagna lord in a kendra or trikona | BPHS 22.30 to 22.31, p. 149 |
| Veshi, Voshi, Ubhayachari | Mars to Saturn in the 2nd, the 12th or both from the Sun | BPHS 22.60, pp. 152 to 153 |
| Yogakaraka | One planet rules a kendra (4, 7, 10) and a trikona (5, 9) | Laghu Parashari, yoga chapter, verse 7, p. 51 |
| Dharma-Karma lords | Lord of 9 in 10, lord of 10 in 9, or both | Laghu Parashari, yoga chapter, verse 3, p. 48. Set aside when one also rules 8 or 11: verse 9, p. 53 |
| Mangal Dosha | Mars in 1, 4, 7, 8 or 12 from the Lagna; none if Saturn is in one of those | Muhurta Prakash, Chaturthilal, 1900, Samskara chapter, verses 87 to 89, pp. 61 to 62 ([scan](https://archive.org/details/in.ernet.dli.2015.322509)). Computer text only; its Sanskrit and Hindi agree |

**For the reviewer to settle**

1. **Strength.** Brihat Samhita and several BPHS verses ask for strong planets. Strength is not weighed yet, and the page says so. BPHS yogas that turn on strength alone (Kahala, Chamara, Shankha, Bheri, Mridanga, Lakshmi and others) are left out.
2. **Nabhasa.** Each house of a shape must hold a planet. Vajra and Yava are left out: they need Mercury and Venus three signs from the Sun, which cannot happen, as verse 12.6 says. Order when two fit: shape, Dala, Gola, Asraya, then the count of signs (verses 10 and 12, and the note after 19).
3. **Dala.** Benefics must stand in three different kendras. The Moon is not counted on either side.
4. **Kemadruma.** The exceptions for the Moon in a kendra, or with a planet, are shown and not applied, because verse 13.3 gives them as the view of some teachers. The Sun does not count as the planet with the Moon.
5. **Gajakesari.** The verse has a second form, by the glance of Venus or Mercury on the Moon. It is not used.
6. **Amala.** The waxing Moon is not counted as a benefic.
7. **Dharma-Karma.** The commentary extends verse 3 to every kendra and trikona lord. Only the lords of 9 and 10, which the verse names, are used.
8. **Mangal Dosha.** Other traditions add house 2, count from the Moon or Venus too, and have many more exceptions.
9. **Veshi, Voshi and Ubhayachari** have no meaning on the page, because the scanned text of the verses is unclear.

Kaal Sarp Dosha and Sade Sati: no passage was found in the texts we hold, so neither is shown.

## Career

Built in [`career.py`](../packages/engine/medhodya_engine/career.py) as `career-2026.1`, from Brihat Jataka chapter 10: Iyer pp. 110 to 112, compared with the Sanskrit in GRETIL (BJ 10.1 to 10.4). Iyer was read from computer text of two scans, not from the page images.

| Rule used | Passage |
|---|---|
| A planet in the 10th sign from the Lagna or the Moon gives wealth through the father (Sun), mother (Moon), an enemy (Mars), a friend (Mercury), a brother (Jupiter), the wife or women (Venus), a servant (Saturn) | 10.1 |
| Only if there is none: the lords of the 10th from the Lagna, the Moon and the Sun, then the lords of the Navamsas they stand in | 10.1, with Iyer's note c |
| The work each of those Navamsa lords stands for | 10.2 and 10.3 |
| The planet in a friend's, an enemy's or its own sign; the Sun exalted | 10.4 |
| Mercury, Jupiter and Venus in 11, 1 or 2 | 10.4 |

**For the reviewer to settle**

1. **Strength.** Verse 4 asks for strong planets. Strength is not weighed yet, and the page says so.
2. **Friends and enemies** are the natural ones used in marriage matching. Friendship by place in the chart is not added.
3. **All three benefics** are asked for in 11, 1 or 2. The verse only says "benefics". The Moon is not counted.
4. **Whole signs.** The 10th is the 10th sign, as everywhere in the app.
5. **When.** Iyer adds that the wealth comes in that planet's Dasha. The verse does not say it, so the page does not either.
6. **The 10th house and D10.** Other books read work from the lord of the 10th and from D10. No passage for those has been checked, so the page gives no reading of them.

## Readings: what the books say of one chart

Rules are in [`readings.py`](../packages/engine/medhodya_engine/readings.py) as `readings-2026.1`. The words are in [`readings.toml`](../apps/api/medhodya/data/readings.toml): 195 entries in Hindi and English, each with scan, verse and usually a short quote. Built for Kundli, Career, Life Journey, Marriage matching and the Companion. No AI runs in the app for this. The wording was drafted with Claude from the pages. Its approval is the one reported above.

Readings are shown because their rules are active: see above. Without an approval, users see only which places in their chart the book speaks of, and the pages. The API then leaves the words out unless `MEDHODYA_SHOW_CANDIDATE_READINGS=true`, which is for local work only; the test site refuses to start with it. `candidates()` in [`knowledge/readings.py`](../apps/api/medhodya/knowledge/readings.py) gives each rule as a record for the review: id, tradition, condition, what it needs, interpretation in both languages, passages, edition, textual support, contradictions, status and reviewer fields.

The rules for the kind of Dasha, the shares of verse 20.11, house lords, Rahu and Ketu, and planets lost in the Sun's light are code in the engine. Their records are in `rules.toml`, and they need approval like the rest.

Pages of Brihat Jataka (Iyer, 1885) and Jataka Chandrika (Suryanarain Row, 1900) were compared with their page images. The image of Iyer p. 144 (verse 14.5) is blurred, so that verse rests on the computer text.

| Rule used | Passage |
|---|---|
| Moon in the 27 Nakshatras | Brihat Jataka 16.1 to 16.14, pp. 157 to 160 |
| Moon in the signs | 17.1 to 17.12, pp. 161 to 164 |
| Sun, Mars, Mercury, Jupiter, Venus and Saturn in the signs | 18.1 to 18.19, pp. 165 to 171 |
| Rising sign | Satyacharya, in Iyer's note to 18.20, pp. 171 to 175 |
| Two planets in one sign; three or more are read as pairs | 14.1 to 14.5, pp. 142 to 144 |
| Planets in the houses, with the special rising signs | 20.1 to 20.9, pp. 181 to 184 |
| How much of a house's good and hard effects comes | 20.11 and note, pp. 185 and 186; neutral signs from Garga in the note to 20.10 |
| 7th house held or seen by a benefic planet or its lord | 23.1, p. 193 |
| Kind of Dasha | 8.5 to 8.7 and notes, pp. 79 to 81 |
| Effects of each planet's Dasha | 8.12 to 8.19, pp. 84 to 86 |
| A planet's sign, house and company take effect in its own Dasha | 8.20, p. 87 |
| House lords, Rahu and Ketu in Vimshottari | Jataka Chandrika, stanzas 5 to 8, 10 and 12, pp. 6 to 13 |
| What the houses stand for | Brihat Jataka 1.15 and note, pp. 11 and 12 |
| Planets lost in the Sun's light | Surya Siddhanta 9.6 to 9.9 (Burgess p. 223) and 10.1 (p. 226, computer text) |

**Left out on purpose:** death, illness, disability, children, looks, and insults about caste, sex or women. The entry is then marked `partly`, and the page says that the verse holds more. Jataka Chandrika's stanzas on death are not used.

**For the reviewer to settle**

0. **Tradition.** Brihat Jataka is by Varahamihira. It is not a Parashari text. Whether its rules may stand beside Parashari ones is for the founder and the reviewer. The records carry `tradition = "varahamihira"`.
1. **The Dasha system.** Brihat Jataka gives the effects of chapter 8 with a Dasha system of its own. Iyer notes (p. 90) that astrologers use the Nakshatra Dashas instead. The page uses the effects with Vimshottari and says so.
2. **Kind of Dasha.** Verses 8.5 to 8.7 overlap. A good sign with a bad Navamsa is taken as mixed (8.7) before 8.6 is looked at. "Moving toward" exaltation is read from the place in the zodiac, not from daily motion. Positions the verses do not name are "open", and both sides are shown. Bright discs, Upachaya places and planetary war (note to 8.19) are not weighed.
3. **Strength.** 17.13 wants the planet, its sign and the lord of the sign to be strong. That is not weighed for signs and Nakshatras. The page says so.
4. **Friends and enemies** are the natural ones used elsewhere here.
5. **Moolatrikona** is the whole sign, as in 1.14. Shadbala uses Parashara's degrees.
6. **House lords.** The lord of the 1st counts as a trine lord, from the note to stanza 6. The Moon and Mercury always count as benefics when they rule the 4th, 7th or 10th. The full-Moon and company conditions in the note, and the joint rule of stanza 13, are not applied.
7. **Sights** on the 7th house are the full ones only. The Moon is not counted as a benefic there.
8. **Lost in the Sun's light** is worked out for the stated birth time, and only from the distance in rising or setting time.
9. **Two readings.** For the Sun in the 6th and the 9th house Iyer's notes give opposite readings. The verse is shown, with a note.
10. **Chapter 19** (sights on the Moon) and Jataka Chandrika's rules for each Lagna are not used.
11. **Wording.** Kings and ministers are given as rulers, government or office. Statements about a wife are given for a partner of either sex.

## Ashtakavarga

Built in [`ashtakavarga.py`](../packages/engine/medhodya_engine/ashtakavarga.py) as `ashtakavarga-2026.1`.

- **Tables:** Brihat Jataka 9.1 to 9.7, read from the Sanskrit in GRETIL and compared with Iyer pp. 92 to 94 (computer text). The seven totals, 48, 49, 39, 54, 56, 52 and 39, and their sum of 337 are the ones in Iyer's notes. All 56 rows also equal the table in [jyotishganit](https://github.com/northtara/jyotishganit) (MIT). No code was copied.
- **Meaning of a planet's points:** 9.8, more good places than bad.
- **Meaning of the total:** over 30, 25 to 30, under 25: Iyer's notes to chapter 9, not a verse.

**For the reviewer to settle**

1. The Trikona and Ekadhipatya reductions in Iyer's notes are not applied, so nothing that needs them (such as length of life) is given.
2. Verse 9.8 also weighs whether the sign is an Upachaya, own, friendly or exalted sign for the passing planet. The page gives the count only.

## Shadbala

Built in [`shadbala.py`](../packages/engine/medhodya_engine/shadbala.py) as `shadbala-2026.1`. Everything is from one book: Brihat Parashara Hora Shastra, ed. Shridhar Jatashankar, 1899, read from a computer text of the scan. "Later" is its later part, chapter 2 (pp. 39 to 67); "earlier" its earlier part.

| Rule | Passage |
|---|---|
| Deepest exaltation, Moolatrikona degrees | Earlier 2.46 to 2.52 |
| Friendship by nature, for the moment, and both together | Earlier 2.53 to 2.58 and the table on p. 9 |
| Hora, Drekkana, Saptamsa, Dvadasamsa, Trimsamsa | Earlier 3.55 to 3.78 |
| Aspects, with the extra for Saturn, Jupiter and Mars | Later, verses 3 to 7 |
| Place: exaltation, seven divisions, odd and even, angles, Drekkana | Later, verses 8 to 12 |
| Direction | Later, verse 13 |
| Time: day and night, fortnight, thirds of the day, lords of year, month, day and hour | Later, verses 14 to 20, with the commentary's method for the four lords (p. 53) |
| Half-year (Ayana) | Later, verses 21 to 25 |
| Motion (Cheshta) | Later, verses 28 to 30 |
| Natural strength, aspects added at a quarter | Later, verses 31 to 33 |
| Total each planet needs | Later, verses 39 to 41 |

The commentary works through a birth on 15 February 1844. The tests repeat its exaltation, direction, day and night, fortnight, Ayana, four lords and seven aspects, and agree with it. Mean positions of the planets for Cheshta are modern ones (Meeus, *Astronomical Algorithms*, table 31.A), checked against DE440.

**For the reviewer to settle**

1. **Seven divisions.** The verse scores where the planet stands. The commentary scores where the lord of the division stands. We follow the verse.
2. **Exaltation inside a Moolatrikona sign** (Moon to 3 degrees of Vrishabha, Mercury to 15 of Kanya) counts as Moolatrikona. The commentary gives a full 60 for exaltation; the verse does not mention it.
3. **Own divisions.** Verse 12 adds 30 for a planet in its own six divisions. We read this as the 30 already given in verse 9 and do not add it twice.
4. **Odd and even.** We give 15 for the sign and 15 for the Navamsa. The verse names only the division; the commentary adds the sign from other texts.
5. **Sun and Moon in motion.** We use verse 30 for both. The commentary's total for the Sun counts Ayana alone, and other editions use Ayana for the Sun and the fortnight for the Moon.
6. **Which Cheshta.** Verses 26 and 27 also give fixed points by kind of motion. We use the measured one of verses 28 to 30.
7. **Extra aspects** go by sign, as in the commentary's example, so a value can pass 60. The book sets no limit.
8. **Hour lord.** We follow the commentary: one hour for each 15 degrees between the Sun and the Lagna. Many Panchangs use equal hours from sunrise.
9. **Year and month lords** follow the Graha Laghava count in the commentary. Surya Siddhanta 1.51 and 1.52 gives other lords for the same date.
10. **War between planets** (verse 25) is not applied. The commentary defines it as the same degree, minute and second, which practically never happens; other books say within one degree.
11. **Points for friends and enemies in the seven divisions.** This edition gives a great friend 20, a neutral 10, an enemy 4 and a great enemy 2. PyJHora uses 22.5, 7.5, 3.75 and 1.875.

**Checked against another program.** On 25 December 2026 the parts were compared with PyJHora for 40 invented births, outside this repository. Exaltation, angles, Drekkana, odd and even, and thirds of the day are the same. Seven divisions match in 279 of 280 cases once its points are used (the other is on the edge of a Trimsamsa), and aspects in all 280 once its extra goes by degree and not by sign. Direction matches in all 280 after allowing for PyJHora not folding arcs above 180 degrees. Cheshta of the five planets is close, not equal. PyJHora counts day and night from the clock, doubles the Moon's fortnight strength, uses other year, month and hour lords, and goes back two days for the day lord of a birth before sunrise. This shows our arithmetic is sound; it does not settle the questions above.

## Other divisional charts

Built in [`vargas.py`](../packages/engine/medhodya_engine/vargas.py) as `vargas-2026.1`. No page shows them yet. Everything is from Brihat Parashara Hora Shastra, ed. Shridhar Jatashankar, 1899, earlier part, chapter 3, read from a computer text of the scan.

| Chart | Counted from | Passage |
|---|---|---|
| D2 | Odd signs: Sun, then Moon. Even signs: Moon, then Sun. The table prints these as Simha and Karka | 3.55 to 3.56, pp. 22 to 23 |
| D3 | The sign, its fifth, its ninth | 3.57 to 3.58, p. 23 |
| D4 | The sign, its fourth, seventh and tenth | 3.59, pp. 23 to 24 |
| D7 | Odd signs from themselves, even signs from the seventh | 3.60 to 3.61, pp. 24 to 25 |
| D12 | The sign itself | 3.65, p. 27 |
| D16 | Movable signs from Mesha, fixed from Simha, dual from Dhanu | 3.66, p. 28 |
| D20 | Movable signs from Mesha, fixed from Dhanu, dual from Simha | 3.67 to 3.71, pp. 29 to 30 |
| D24 | Odd signs from Simha, even signs from Karka | 3.72 to 3.73, pp. 30 to 31 |
| D27 | In turn from Mesha, Karka, Tula and Makara | 3.74 to 3.76 and the table, pp. 31 to 32 |
| D30 | Rulers only. Odd signs: Mars 5, Saturn 5, Jupiter 8, Mercury 7, Venus 5 degrees; even signs the reverse | 3.77 to 3.78, p. 32 |
| D60 | The sign itself: double the degrees, take away twelves, add one | 3.90, p. 35 |

**Left out: D40 and D45.** They are on pp. 33 to 34 of the same book, but the computer text of those pages is unreadable and the page images could not be reached.

The book works one Lagna, 3 signs 8°45', through D2 to D27. The tests repeat it for the eight charts whose answer is readable, and rows of the printed tables.

A chart is given only if the Lagna and every planet keep the same place over the whole span the birth could have happened in, so an unknown birth time gives none. `sensitive` marks a chart that half a minute would change; for D60 that is nearly half of all births.

**For the reviewer to settle**

1. **D30 has no sign here.** The verses name a ruling planet for each part. Programs that draw a D30 chart choose one of the ruler's two signs; no passage for that choice has been read.
2. **D16.** N. Chidambaram Iyer's note (Brihat Jataka, 1885, p. 75) counts every sign from itself. We follow the verse.
3. **D27.** The verses name the rulers of the parts as the Nakshatra deities. The signs come from the printed table.
4. **D60 example.** The worked example on p. 35 is only partly readable and seems to round the minutes. We follow the verse.
5. **Edges.** An exact edge belongs to the part that begins there, as everywhere in the engine. The book's D24 example gives it to the part that ends there.

**Checked against another program.** On 25 December 2026, outside this repository, 4,000 random longitudes gave the same sign in PyJHora for all ten charts with signs, and the same D30 ruler.

## Transits

Built in [`transits.py`](../packages/engine/medhodya_engine/transits.py). Positions for a chosen moment, counted from the birth Moon's sign and the birth Lagna's sign, that sign being 1. This is counting, not a rule, and no reading is attached. A count is left out when the birth details allow more than one sign to count from.

## Marriage matching (Ashtakoota)

Built in [`matching.py`](../packages/engine/medhodya_engine/matching.py) as `ashtakoota-2026.1`. All tables were read from the page images, not from the computer's text.

- "Mahidhar" is Muhurta Chintamani with Mahidhar Sharma's Hindi commentary, Lakshmi Venkateshwar Press, 1905, chapter 6 ([page images](https://archive.org/details/wopb-muhurta-chintamani-bhashatika-commentary-by-mahidh)).
- "Piyushadhara" is the same chapter with the Piyushadhara commentary ([page images](https://archive.org/details/in.ernet.dli.2015.272907), part 2). It quotes the points in verse from Daivajna Manohara.
- "Martanda" is Muhurta Martanda with the Martanda Vallabha commentary, Nirnaya Sagar, 1904, chapter on marriage, verses 10 to 12 (pp. 30 to 32).

| Koota | Points | Source passages |
|---|---|---|
| All | 1 to 8, 36 in all | Verse 21; Piyushadhara |
| Varna | 1 if the groom's is equal or higher. Karka, Vrishchika, Meena Brahmin, and so on by element | Verse 22; Mahidhar p. 105 |
| Vashya | Printed table of five kinds | Verse 23; Mahidhar p. 105. Kinds of sign: verse 23 with Piyushadhara p. 252; halves of Dhanu and Makara, and Kumbha as human: Muhurta Prakash, Chaturthilal, 1900, marriage matching, verses 100 to 102 |
| Tara | 3 if both counts are good, 1.5 if one, 0 if neither. 3, 5 and 7 are bad | Verse 24; Piyushadhara p. 252; Mahidhar p. 106 |
| Yoni | 4 same animal, 0 great enmity, otherwise the printed table | Verses 25 and 26; Piyushadhara p. 254; Mahidhar p. 106 |
| Graha Maitri | 5 friends or one lord, 4 friend and neutral, 3 both neutral, 1 friend and enemy, 0.5 neutral and enemy, 0 enemies | Verses 27 and 28; Piyushadhara p. 255; Mahidhar p. 107 |
| Gana | 6 alike, or groom Deva and bride Manushya; 5 the other way; 1 groom Rakshasa and bride Deva; otherwise 0 | Verses 29 and 30; Martanda verse 11 |
| Bhakoot | 0 for 2 and 12, 5 and 9, 6 and 8; otherwise 7 | Verse 31; Mahidhar p. 107 |
| Nadi | 0 for one Nadi, otherwise 8 | Verse 34; Mahidhar p. 107 |

Exceptions named on the page, without changing points: Bhakoot when one planet rules both signs, or their lords are friends, and the Nadis differ (verse 32); Gana when the lords are friends (verse 33); Nadi and Gana for one sign with two Nakshatras, or one Nakshatra with two Padas (verse 36).

**Printing mistakes we did not follow**

- Graha Maitri: Sun and Mercury are printed as 3, but verses 27 and 28 give 4. Venus and the Sun are printed as 5 in one half and 0 in the other; the verses give 0.
- Bhakoot: Vrishabha with Mesha is printed as 7 in one half and 0 in the other; the verse gives 0. The rule is used, not the table.
- Yoni: cow with buffalo is printed as 5 in one half, above the most possible, and 3 in the other. We use 3. Cow and tiger are 1 in one half, but verse 26 makes them great enemies: 0. Lion with cow and with rat are 0 in one half, but they are not great enemies: 1.

**For the reviewer to settle**

1. **Halves that disagree.** For 16 Yoni pairs and 2 Vashya pairs the two halves of the printed table differ by a point or two. We give the lower number and show the other beside it.
2. **Gana.** Mahidhar's table also gives 1 for a Rakshasa bride and Deva groom, and his text 2 and 4 in some cases. Piyushadhara quotes 2 and 1 for a Rakshasa groom. We follow Martanda's verse. PyJHora has bride and groom the other way round.
3. **Vashya.** Piyushadhara counts Kumbha as a water sign and does not divide Dhanu and Makara. Programs differ more here than in any other Koota.
4. **Fewer points for a bad Bhakoot.** Daivajna Manohara takes one point from Graha Maitri when Bhakoot is bad, and Martanda gives 4, 1, 6 or 5 for Bhakoot in special cases. Neither is applied.
5. **How many points are enough.** No passage was found, so the page gives no verdict.
6. Other exceptions in verses 32 and 33, through Navamsha lords, Tara and Vashya, are not named yet.
