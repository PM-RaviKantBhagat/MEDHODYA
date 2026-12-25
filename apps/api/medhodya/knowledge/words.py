"""Reads a question in Hindi, English or Hindi typed in English letters as a list of ideas.

The same idea is found however it is written: "surya", "सूर्य" and "Sun". The list is in data/glossary.txt.
"""

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files

LONGEST = 4  # words in the longest entry of the glossary
# Words that say nothing about the subject.
STOP = frozenset(
    """a an and are as at be by can could did do does for from give has have how i if in into is it its kindly
    me my no not of on or our please should so some tell that the their them then there these they this to us
    was we were what whats which who whose why will with would you your about mean meaning explain kya
    hai hain he h ka ki ke ko kaun kaunsa kaise kyon kyu kyun kis kise kitna kitne kitni me mein mai
    main mera meri mere aur se par ho hota hoti hote hua batao bataiye bataye btao bataen matlab arth
    hum hume mujhe jo ye yeh vo woh wo bhi to hi liye kahte kehte kehlata jata jate jati karta karte
    kare karen ji si sa""".split()
) | frozenset(
    """क्या है हैं का की के को कौन कौनसा कैसे क्यों किस किसे कितना कितने कितनी में मैं मेरा मेरी मेरे और से पर
    हो होता होती होते हुआ बताओ बताइए बताएं बताइये मतलब अर्थ हम हमें मुझे जो ये यह वह वो भी तो ही लिए
    कहते कहा कहलाता जाता जाते जाती करता करते करे करें कर एक या इस उस इन उन सा सी गया चाहिए जी""".split()
)


@dataclass(frozen=True, slots=True)
class Idea:
    key: str
    spellings: tuple[str, ...]  # to look for in the books, which are in English letters


def split(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text).casefold().replace("’", "'")
    return re.findall(r"[^\W_][\w\u0900-\u097f]*(?:'s\b)?", re.sub(r"[।॥]", " ", text))


@lru_cache(4096)
def key(word: str) -> str:
    """One form for the usual spellings of a word."""
    if re.search(r"[\u0900-\u097f]", word):
        word = unicodedata.normalize("NFD", word).replace("\u093c", "").replace("ँ", "ं")
        word = re.sub(r"[ङञणनम]्(?=[क-भ])", "ं", word)
        stem = re.sub(r"(?:ियों|ियां|ाओं|ाएं|वां|वें|वीं|वे|[ािीुूेैोौं])+$", "", word)
        return stem if len(stem) >= 2 else word
    word = word.removesuffix("'s")
    for long, short in (
        ("aa", "a"),
        ("ee", "i"),
        ("oo", "u"),
        ("w", "v"),
        ("sh", "s"),
        ("th", "t"),
        ("chh", "ch"),
    ):
        word = word.replace(long, short)
    return word


@lru_cache
def _glossary() -> dict[tuple[str, ...], Idea]:
    ideas: dict[tuple[str, ...], Idea] = {}
    for line in (files("medhodya") / "data/glossary.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        entries = [split(entry) for entry in line.split(",")]
        latin = tuple(dict.fromkeys(" ".join(e) for e in entries if e[0].isascii()))
        for entry in entries:
            ideas.setdefault(tuple(key(w) for w in entry), Idea(f"={latin[0]}", latin))
    return ideas


def read(text: str) -> list[Idea]:
    """The ideas in the text, once each. The longest entry that fits is taken first."""
    glossary, words, found = _glossary(), split(text), {}
    i = 0
    while i < len(words):
        for size in range(min(LONGEST, len(words) - i), 0, -1):
            entry = tuple(key(w) for w in words[i : i + size])
            # "nakshatron", "yogon": a Hindi plural in English letters
            idea = glossary.get(entry) or glossary.get((*entry[:-1], re.sub(r"on$", "a", entry[-1])))
            if idea and not (size == 1 and words[i] in STOP):
                found[idea.key] = idea
                break
        else:
            size = 1
            word = words[i]
            if word not in STOP and (len(word) > 1 or word.isdigit()):
                plain = key(word)
                if word.isascii() and len(plain) > 4:
                    plain = re.sub(r"(?:es|s)$", "", plain)
                found.setdefault(plain, Idea(plain, (word.removesuffix("'s"),) if word.isascii() else ()))
        i += size
    return list(found.values())
