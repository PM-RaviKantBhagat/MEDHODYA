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
