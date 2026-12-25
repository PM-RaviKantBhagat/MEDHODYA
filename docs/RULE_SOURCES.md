# Sources of Jyotish rules

Where each table and rule in the engine comes from. The texts were read from scans turned into text by a computer, so a person must compare each passage with the page image. **No Jyotish reviewer has approved anything here yet**, and the site says so beside each result.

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
