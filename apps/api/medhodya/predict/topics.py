"""What a question about one's own chart is about, and where in the chart the books look for it.

The houses are those of Brihat Jataka 1.15 with Iyer's note (pp. 11 and 12). Choosing where to look is not a
reading: what a place means for a person comes only from an approved rule.
"""

import re
from dataclasses import dataclass
from typing import Literal, get_args

from medhodya.knowledge.readings import Area
from medhodya.knowledge.words import read
from medhodya.rules import Category

Topic = Literal[
    "chart", "dasha", "navamsha", "transits", "career", "marriage", "personal", "family", "education",
    "finance", "timeline", "outlook",
]  # fmt: skip
TOPICS: tuple[Topic, ...] = get_args(Topic)
Years = Literal[1, 5, 10]


@dataclass(frozen=True, slots=True)
class HousesAt:
    book: str
    scan: int
    quote: str


HOUSES_AT = HousesAt(
    "brihat-jataka",
    45,
    "The significations of the 12 houses from the rising sign (ascendant) are respectively (a native’s) "
    "body, family, brothers, relations, sons, enemies, wife, death, deed of virtue, avocation, gain and loss",
)


@dataclass(frozen=True, slots=True)
class Look:
    houses: tuple[int, ...] = ()
    division: Literal[9, 10] | None = None  # the chart shown beside the birth chart
    areas: tuple[Area, ...] = ()
    categories: tuple[Category, ...] = ()
    search: str = ""  # for the Library


LOOK: dict[Topic, Look] = {
    "chart": Look((1,), None, ("nature",), ("nature", "houses", "yogas"), "ascendant lagna body houses"),
    "dasha": Look((), None, (), ("mahadasha", "antardasha"), "dasa period of a planet effects"),
    "navamsha": Look((), 9, (), ("divisional_charts",), "navamsa vargottama"),
    "transits": Look((), None, (), ("transits",), "transit gochara from the moon"),
    "career": Look((10,), 10, ("work", "name"), ("career",), "10th house avocation"),
    "marriage": Look((7,), 9, ("marriage",), ("marriage",), "7th house wife marriage"),
    "personal": Look(
        (1,), None, ("nature", "comfort", "friends", "travel"), ("nature",), "ascendant character"
    ),
    "family": Look((2, 3, 4, 9), None, ("family",), ("family",), "4th house mother relations brothers"),
    "education": Look((4, 5), None, ("learning",), ("education",), "4th 5th house education learning"),
    "finance": Look((2, 11), None, ("money",), ("finance",), "2nd 11th house wealth gain"),
    "timeline": Look((), None, (), ("mahadasha", "life_period"), "dasa period of a planet effects"),
    "outlook": Look((), None, (), ("mahadasha", "antardasha", "transits"), "dasa period of a planet effects"),
}

# The first idea found decides, in this order. The spellings are the glossary's.
IDEAS: tuple[tuple[Topic, tuple[str, ...]], ...] = (
    ("navamsha", ("navamsa",)),
    ("marriage", ("marriage", "wife", "husband")),
    ("education", ("education",)),
    ("career", ("career", "business")),
    ("finance", ("wealth",)),
    ("family", ("family", "mother", "father", "brother")),
    ("transits", ("transit",)),
    ("dasha", ("dasa",)),
)
WORDS: tuple[tuple[Topic, re.Pattern[str]], ...] = (
    ("navamsha", re.compile(r"\bd-?9\b")),
    ("education", re.compile(r"\b(?:stud(?:y|ies|ying)|exams?|college|school|padh?ai)\b|पढ़ाई|परीक्षा|शिक्षा")),
    ("career", re.compile(r"\b(?:career|job|work|profession|naukri|kaam|promotion|d-?10)\b|करियर|नौकरी|काम")),
    ("marriage", re.compile(r"\b(?:marri\w+|spouse|partner|shaa?di|vivah|relationship)\b|शादी|विवाह|रिश्त")),
    ("finance", re.compile(r"\b(?:money|financ\w+|income|earn\w*|paisa|dhan|salary)\b|पैसा|पैसे|धन|आय|कमाई")),
    ("family", re.compile(r"\b(?:family|parents?|siblings?|parivar|ghar)\b|परिवार|माता|पिता|घर")),
    ("transits", re.compile(r"\b(?:transits?|gochar)\b|गोचर")),
    (
        "dasha",
        re.compile(r"\b(?:mahadasha|antardasha|dasha|current period|planetary period)s?\b|महादशा|अंतर्दशा|दशा"),
    ),
    ("timeline", re.compile(r"\b(?:past|last \d+ years|life journey|pichhl\w+)\b|पिछल|बीते")),
    (
        "outlook",
        re.compile(
            r"\b(?:next|coming|agl[ea]) (?:\w+ )?(?:years?|saal)\b|\boutlook\b|\bfuture\b|\bbhavishya\b"
            r"|अगल|आने वाल|भविष्य"
        ),
    ),
    ("personal", re.compile(r"\b(?:personality|nature|myself|swabhav|personal life)\b|स्वभाव|व्यक्तित्व")),
    (
        "chart",
        re.compile(
            r"\b(?:birth chart|kundli|kundali|horoscope|my chart|lagna|ascendant|rashi|nakshatra|moon sign)\b"
            r"|कुंडली|लग्न|राशि|नक्षत्र"
        ),
    ),
)
NUMBERS = {
    "one": 1, "ek": 1, "एक": 1, "five": 5, "paanch": 5, "panch": 5, "पाँच": 5, "पांच": 5,
    "ten": 10, "das": 10, "दस": 10,
}  # fmt: skip


def find(text: str) -> Topic | None:
    """`text` in lower case."""
    ideas = {idea.key for idea in read(text)}
    for topic, spellings in IDEAS:
        if any(f"={s}" in ideas for s in spellings):
            return topic
    return next((topic for topic, pattern in WORDS if pattern.search(text)), None)


def years(text: str) -> Years | None:
    """The nearest of the spans we have, when the question names one."""
    named = re.search(r"(\d+|" + "|".join(NUMBERS) + r")\s*-?\s*(?:years?|yrs?|saal|sal|साल|वर्ष)", text)
    if named:
        count = int(named[1]) if named[1].isdigit() else NUMBERS[named[1]]
        return 1 if count <= 1 else 5 if count <= 5 else 10
    return 1 if re.search(r"\b(?:this|next|agle|is) (?:year|saal)\b|इस साल|अगले साल", text) else None
