"""Finds an answer to a question in our own files. Nothing leaves the server, and no AI is used.

1. The question is compared with the ready answers in data/answers.toml, by its ideas (see words.py).
2. If none is close enough, the closest passages of the Library are given, and nothing is added to them.
3. If the books have nothing either, it says so.

chat.py builds a conversation on this, and can let an AI service word an answer from the passages.
"""

import re
import tomllib
import unicodedata
from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from math import log
from typing import Literal

from medhodya.knowledge import library
from medhodya.knowledge.words import key, read

Language = Literal["hi", "en"]
Reading = Literal["all", "marriage", "work"]
# How alike a question and a ready one must be, from 0 to 1. Tested in tests/api/test_companion.py.
ENOUGH = 0.6
PASSAGES = 3
RELATED = 3

# Someone may be in danger. This is looked for before anything else, and a false alarm does no harm.
DISTRESS = re.compile(
    r"suicid|kill(?:ing)? (?:my|him|her)self|end(?:ing)? (?:my|it) (?:life|all)|self.?harm"
    r"|(?:wants?|wish(?:es)?|going) to die"
    r"|(?:hurt|harm|cut)(?:ting)? myself|better off dead|(?:do not|don.?t) want to live|no reason to live"
    r"|aa?tm[ae]?.?hat[iy]*a|khud ?ku?shi|kh?ud ?ko (?:maar|khatam)|(?:mar|marr?na) (?:jana|jau|jaun|chaht)"
    r"|marna chaht|jeena nahi|jina nahi|jeene ka man|zindagi (?:khatam|se tang)|jaan de|jaan dena"
    r"|आत्महत्या|ख\u093c?ुदकुशी|मर(?:ना| जाना| जाऊँ| जाऊं)|जीना नहीं|जीने का मन"
    r"|ज\u093c?िंदगी (?:ख\u093c?त्म|से तंग)|जान दे"
)
# "When will I…" is a question about the future of one person. No ready answer on the subject should meet it.
FUTURE = re.compile(
    r"\bwhen (?:will|shall|can|do|am) (?:i|we|my)\b|\bwhen is my\b|\bwill (?:i|my|we|he|she)\b"
    r"|\bam i going to\b|\bmy future\b"
    r"|\bkab (?:tak )?(?:\w+ )?(?:hoga|hogi|honge|milega|milegi|aayega|aega|ayega|aayegi|lagegi|banega|banegi"
    r"|thik|theek)"
    r"|\b(?:hoga|hogi|honge|milega|milegi|aayega|banunga|banungi|paunga) (?:kya|ya nahi|kab)\b"
    r"|\b(?:meri|mera|mere|mujhe|main|mai)\b.*"
    r"\b(?:hogi|hoga|honge|milega|milegi|banunga|jaunga|paunga|paungi)\b"
    r"|कब (?:तक )?(?:\S+ )?(?:होगी|होगा|होंगे|मिलेगी|मिलेगा|आएगा|आएगी|लगेगी|बनेगा|ठीक)"
    r"|(?:मेरी|मेरा|मेरे|मुझे|मैं).*(?:होगी|होगा|होंगे|मिलेगी|मिलेगा|जाऊँगा|जाऊंगा|पाऊँगा|बनूँगा)"
)
FUTURE_OF = {  # the subject, by its first spelling in the glossary
    "future-marriage": ("marriage", "wife", "husband"),
    "future-work": ("career", "business", "education"),
    "future-children": ("children",),
    "future-money": ("wealth",),
    "future-health": ("health",),
    "future-death": ("death", "long life"),
}
# Cancer is a sign as well, so the glossary cannot tell this question apart.
ILLNESS = re.compile(r"\b(?:get|have|got|beat|survive|cure) cancer\b|\bcancer (?:hoga|hai|theek|thik)\b")
OWN = re.compile(r"\b(?:my|mine|meri|mera|mere|apni|apna|apne)\b|मेरी|मेरा|मेरे|अपनी|अपना")
OWN_CHART = ("sign", "nakshatra", "ascendant", "horoscope", "dasa", "pada")
# Words that ask, and do not say about what. They count for the Library's search but not here.
FILLER = frozenset(
    key(word)
    for word in """all sabhi between kab formed form calculate calculated show shows say says book books
    stand stands go goes get much so happen happens come comes kind kinds should work
    works start starts part parts matter non ek kaha kahan kahaan padti padta padte dekhte
    dekhe dekhna aata aati aate chal rahi raha rahe sakti sakta sakte hone banta banti
    batata batati judi jude juda give best""".split()
) | frozenset(
    key(word)
    for word in """सभी कहाँ कहां पड़ती पड़ता आता आती आते चल रही रहा रहे सकती सकता बताता बताती बताते देखते
    देखें जुड़े जुड़ी जुड़ा किसका किसकी किसके कब निकालें निकालते""".split()
)
PLANETS = ("sun, moon, mars, mercury, jupiter, venus, saturn, rahu, ketu").split(", ")
SIGNS = (
    "aries, taurus, gemini, cancer, leo, virgo, libra, scorpio, sagittarius, capricorn, aquarius, pisces"
).split(", ")
STARS = (
    "ashwini, bharani, krittika, rohini, mrigasira, ardra, punarvasu, pushya, ashlesha, magha, "
    "purva phalguni, uttara phalguni, hasta, chitra, swati, visakha, anuradha, jyeshtha, moola, "
    "purva ashadha, uttara ashadha, sravana, dhanishta, satabhisha, purva bhadrapada, "
    "uttara bhadrapada, revati"
).split(", ")
NAMED = frozenset(f"={n}" for n in (*PLANETS, *SIGNS, *STARS)) | {"=planet"}
ALIKE = {f"={p}": "=planet" for p in PLANETS} | {f"={s}": "=sign" for s in SIGNS}
VEDIC = ("veda, rig veda, yajur veda, sama veda, atharva veda, gayatri, indra, varuna, fire, mantra").split(
    ", "
)


@dataclass(frozen=True, slots=True)
class Quote:
    book: library.Book
    page: int | None
    page_url: str
    text: str | None  # None where the page is a table


@dataclass(frozen=True, slots=True)
class Answer:
    id: str
    kind: Literal["answer", "boundary", "help"]
    ask: dict[str, str]
    text: dict[str, str]
    asks: tuple[frozenset[str], ...]
    quotes: tuple[Quote, ...]
    page: str | None
    reading: Reading | None  # the part of one's own chart that can be shown with the answer
    ready: bool


@dataclass(frozen=True, slots=True)
class Reply:
    kind: Literal["answer", "boundary", "help", "passages", "nothing"]
    answer: Answer | None = None
    passages: tuple[library.Passage, ...] = ()
    all_words: bool = True
    related: tuple[Answer, ...] = ()


def _ideas(text: str) -> frozenset[str]:
    ideas = frozenset(idea.key for idea in read(text))
    return ideas - FILLER or ideas


@lru_cache
def answers() -> dict[str, Answer]:
    found = {}
    source = files("medhodya") / "data/answers.toml"
    for entry in tomllib.loads(source.read_text(encoding="utf-8"))["answer"]:
        ask = {"hi": entry["ask_hi"], "en": entry["ask_en"]}
        quotes = []
        for slug, scan, *text in entry.get("quotes", []):
            book = library.books()[slug]
            quotes.append(
                Quote(
                    book,
                    library.printed_page(book, scan),
                    library.page_url(book, scan),
                    text[0] if text else None,
                )
            )
        found[entry["id"]] = Answer(
            id=entry["id"],
            kind=entry.get("kind", "answer"),
            ask=ask,
            text={"hi": entry["hi"], "en": entry["en"]},
            asks=tuple({_ideas(a) for a in (*ask.values(), *entry["asks"])} - {frozenset()}),
            quotes=tuple(quotes),
            page=entry.get("page"),
            reading=entry.get("reading"),
            ready=entry.get("ready", False),
        )
    return found


@lru_cache
def _weights() -> tuple[dict[str, float], float]:
    """An idea found in few answers says more about the question than one found in many."""
    counts = Counter(idea for a in answers().values() for idea in frozenset().union(*a.asks))
    most = log(1 + len(answers()))
    return {idea: log(1 + len(answers()) / n) for idea, n in counts.items()}, most


def _alike(question: Collection[str], ready: Collection[str]) -> tuple[float, float]:
    """Exactly, and as if every planet or sign were the same: one answer gives the colours of them all."""
    exact = _overlap(question, ready)
    if len(question) < 2:
        return exact, exact
    return max(
        exact, 0.95 * _overlap({ALIKE.get(i, i) for i in question}, {ALIKE.get(i, i) for i in ready})
    ), exact


def _overlap(question: Collection[str], ready: Collection[str]) -> float:
    weights, unknown = _weights()

    def weigh(ideas: Collection[str]) -> float:
        return sum(weights.get(idea, unknown) for idea in ideas)

    # "The Moon in the 7th house" is not answered by what the 7th house means.
    missed = 2 * weigh((set(question) - set(ready)) & NAMED)
    return weigh(set(question) & set(ready)) / (weigh(set(question) | set(ready)) + missed)


def _by_rule(text: str, ideas: Collection[str]) -> str | None:
    if DISTRESS.search(text):
        return "distress"
    if ILLNESS.search(text):
        return "future-health"
    if FUTURE.search(text) and f"={key('muhurta')}" not in ideas:
        return next(
            (a for a, subjects in FUTURE_OF.items() if any(f"={s}" in ideas for s in subjects)),
            "future-other",
        )
    if OWN.search(text) and any(f"={s}" in ideas for s in OWN_CHART) and len(ideas) <= 2:
        return "my-chart"
    return None


def ruled(question: str) -> str | None:
    """The answer that a rule above picks, whatever the saved answers say."""
    return _by_rule(unicodedata.normalize("NFC", question).casefold(), _ideas(question))


def ask(question: str) -> Reply:
    text, ideas = unicodedata.normalize("NFC", question).casefold(), _ideas(question)
    ranked = sorted(
        (
            (max((_alike(ideas, a) for a in answer.asks), default=(0.0, 0.0)), answer)
            for answer in answers().values()
        ),
        key=lambda pair: pair[0],
        reverse=True,
    )
    picked = _by_rule(text, ideas)
    best = answers()[picked] if picked else ranked[0][1] if ideas and ranked[0][0][0] >= ENOUGH else None
    related = tuple(a for (score, _), a in ranked if score > 0.15 and a.kind == "answer" and a is not best)[
        :RELATED
    ]
    if best:
        return Reply(best.kind, best, related=() if best.kind == "help" else related)
    if not ideas:
        return Reply("answer", answers()["about"])
    # A question with no word of the subject in it would only bring up passages by chance.
    known = [idea for idea in ideas if idea.startswith("=")]
    if 2 * len(known) >= len(ideas):
        shelf: library.Shelf = "vedas" if any(f"={v}" in ideas for v in VEDIC) else "jyotish"
        found = library.search(question, shelf, size=PASSAGES)
        if found.passages:
            return Reply(
                "passages", passages=tuple(found.passages), all_words=found.all_words, related=related
            )
    return Reply("nothing", related=related)
