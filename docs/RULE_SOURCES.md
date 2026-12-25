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
