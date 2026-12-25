"""Makes the Library's files in apps/api/medhodya/data/library/. A developer runs it to add or correct a book.

    python -I scripts/build_library.py OCR_FOLDER

OCR_FOLDER holds one folder for each scanned book in library_books.toml, with a file for each page of
the scan, made with Tesseract 5.3 at 300 dots per inch:

    pdftoppm -r 300 -gray -f 7 -l 7 -singlefile book.pdf 0007
    tesseract 0007.pgm brihat-jataka/0007 --psm 3 -l eng tsv

It also needs a list of English words in /usr/share/dict/words (Debian package wamerican).

Page numbers are the ones printed on the page, worked out from the numbers the computer read at the top or
bottom of it and of its neighbours. Where they do not agree, the page has no number and only the scan
is cited.
Mistakes seen on a page image are corrected in library_books.toml, never in the finished files.
"""

import csv
import re
import sqlite3
import sys
import tomllib
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
OUT = HERE.parent / "apps/api/medhodya/data/library"
SHORT, LONG = 350, 1100  # letters in a passage: join paragraphs below the first, split above the second
SCHEMA = """
create table source (
  id integer primary key, slug text not null unique, title text not null, author text not null,
  translator text, year integer not null, url text not null
);
create table passage (
  id integer primary key, source_id integer not null references source(id),
  page integer, scan integer not null, text text not null
);
create virtual table words using fts5(
  text, content='passage', content_rowid='id', tokenize='porter unicode61 remove_diacritics 2'
);
"""
# Whole words that the computer often misreads in these prints, and that are not words themselves.
MISREAD = dict(
    pair.split("=")
    for pair in (
        "tho=the, tbe=the, thc=the, aud=and, nnd=and, ond=and, wbich=which, whioh=which, bo=be, aro=are, "
        "wili=will, wiil=will, tbat=that, tho'=the, hia=his, tbis=this, havo=have, havc=have, bouse=house, "
        "plancts=planets, planeta=planets, plauets=planets, honse=house, honses=houses, othor=other, "
        "froin=from, frotn=from, wiso=wise, wealtby=wealthy, asccndant=ascendant, ascondant=ascendant, "
        "8rd=3rd, srd=3rd"
    ).split(", ")
)
ALIKE = (
    "oc",
    "ce",
    "oe",
    "nu",
    "bh",
    "li",
    "rt",
    "ft",
    "fs",
    "as",
    "ao",
    "il",
    "yv",
    "ij",
)  # letters misread as each other


def read_page(path: Path) -> list[list[str]]:
    """The lines of each paragraph that the computer was reasonably sure of."""
    paragraphs: dict[tuple[str, str], dict[str, list[tuple[str, float]]]] = {}
    with path.open(encoding="utf-8") as file:
        for row in csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["level"] == "5" and (row["text"] or "").strip():
                lines = paragraphs.setdefault((row["block_num"], row["par_num"]), {})
                lines.setdefault(row["line_num"], []).append((row["text"], float(row["conf"])))
    kept = []
    for lines in paragraphs.values():
        good = [
            " ".join(w for w, _ in line)
            for line in lines.values()
            if sum(c for _, c in line) / len(line) >= 50
        ]
        if good:
            kept.append(good)
    return kept


def heading(line: str) -> bool:
    """A running title: short and mostly capitals, or little more than a number."""
    letters = re.sub(r"[^A-Za-z]", "", line)
    return len(line) < 75 and (len(letters) < 8 or sum(c.isupper() for c in letters) > 0.55 * len(letters))


def edge_numbers(page: list[list[str]]) -> set[int]:
    lines = [line for paragraph in page for line in paragraph]
    found = set()
    for line in lines[:2] + lines[-2:]:
        found |= {int(n) for n in re.findall(r"(?:^\W*|\s)(\d{1,3})(?=\W*$|\s*[A-Z\[(—-])", line)}
    return found


def page_numbers(pages: list[list[list[str]]]) -> list[int | None]:
    """The printed number of each scan. A shift must be read most often, on 3 of 13 scans."""
    shifts = [{n - i for n in edge_numbers(page)} for i, page in enumerate(pages)]
    numbers: list[int | None] = []
    for i in range(len(pages)):
        votes = Counter(s for near in shifts[max(0, i - 6) : i + 7] for s in near)
        best = votes.most_common(2)
        sure = best and best[0][1] >= 3 and (len(best) == 1 or best[0][1] > best[1][1])
        numbers.append(i + best[0][0] if sure and i + best[0][0] > 0 else None)
    return numbers


def tidy(lines: list[str]) -> str:
    text = re.sub(r"(?<=[a-z])[-¬] (?=[a-z])", "", " ".join(lines))
    text = re.sub(r"\s+([,.;:!?)])", r"\1", re.sub(r"[|~_*<>{}\\©®]+|(?<!\w)[‘'`](?=\s)", " ", text))

    def fix(word: re.Match[str]) -> str:
        right = MISREAD.get(word[0].lower())
        return word[0] if right is None else right.capitalize() if word[0][0].isupper() else right

    text = re.sub(r"\b([OoIi]f|[IiOo]n|[Tt]o|[Bb]y|[Aa]nd|[Ff]or|[Ff]rom)the\b", r"\1 the", text)
    return re.sub(r"\s+", " ", re.sub(r"[A-Za-z0-9']+", fix, text)).strip()


def share_known(text: str, known: set[str]) -> float:
    """How much of the text is words, by letters. Tables and badly read pages come out low."""
    words = re.findall(r"[^\W\d_]+", text)
    return sum(len(w) for w in words if w.lower() in known) / (sum(map(len, words)) or 1)


def common_words(texts: list[str]) -> dict[str, str]:
    """Rare words in small letters, and the one common word that differs only by a letter that looks alike."""
    counts = Counter(w for text in texts for w in re.findall(r"\b[a-z]{4,}\b", text))
    swaps = [(a, b) for pair in ALIKE for a, b in (pair, pair[::-1])]
    real = set(Path("/usr/share/dict/words").read_text(encoding="utf-8").split())
    right = {}
    for word, n in counts.items():
        if n > 5 or word in real:
            continue
        near = {word[:i] + b + word[i + 1 :] for a, b in swaps for i, c in enumerate(word) if c == a}
        known = [w for w in near if counts[w] >= 40 * n]
        if len(known) == 1:
            right[word] = known[0]
    return right


def readable(text: str) -> bool:
    words = text.split()
    real = [w for w in words if re.fullmatch(r"[(\"“‘']*[A-Za-z][a-z]{1,}[a-z'’.-]*[)\"”’',.;:!?]*", w)]
    return len(words) >= 5 and len(real) >= 0.5 * len(words)


def passages(paragraphs: list[str]) -> Iterator[str]:
    held = ""
    for text in paragraphs:
        if held and len(held) + len(text) > LONG:
            yield held
            held = ""
        held = f"{held}\n{text}" if held else text
        while len(held) > LONG:
            stops = [m.end() for m in re.finditer(r"[.;:?!][)\"”’]?\s", held[:LONG])]
            cut = stops[-1] if stops and stops[-1] > SHORT else held.rfind(" ", 0, LONG)
            yield held[:cut].strip()
            held = held[cut:].strip()
        if len(held) >= SHORT * 2:
            yield held
            held = ""
    if held:
        yield held


def scanned(book: dict[str, Any], folder: Path) -> Iterator[tuple[int | None, int, str]]:
    files = sorted((folder / book["slug"]).glob("*.tsv"))
    pages = [read_page(f) for f in files]
    numbers = page_numbers(pages)
    fixes: dict[str, list[list[str]]] = book.get("fixes", {})
    used = set()
    for file, page, number in zip(files, pages, numbers, strict=True):
        scan = int(file.stem)
        if not any(first <= scan <= last for first, last in book["scans"]):
            continue
        if page and page[0] and heading(page[0][0]):
            page = [page[0][1:], *page[1:]]
        texts = [tidy(lines) for lines in page if lines]
        joined = "\n".join(t for t in texts if readable(t) and "Phoenix E-Books" not in t)
        for wrong, right in fixes.get(str(scan), []):
            assert wrong in joined, f"{book['slug']} scan {scan}: {wrong!r} is not there to correct"
            joined = joined.replace(wrong, right)
            used.add(str(scan))
        for text in passages(joined.split("\n")) if joined else ():
            if len(text) >= 60:
                yield number, scan, text
    assert used == set(fixes), f"{book['slug']}: corrections for scans that are not used: {set(fixes) - used}"


def main(ocr: Path) -> None:
    books = tomllib.loads((HERE / "library_books.toml").read_text(encoding="utf-8"))["book"]
    found = {b["slug"]: list(scanned(b, ocr)) for b in books}
    texts = [text for rows in found.values() for *_, text in rows]
    right = common_words(texts)
    counts = Counter(w for text in texts for w in re.findall(r"[^\W\d_]+", text.lower()))
    known = {w for w, n in counts.items() if n >= 5 and len(w) > 2}
    known |= {w for w in Path("/usr/share/dict/words").read_text(encoding="utf-8").split() if len(w) > 2}
    known |= {
        "a",
        "i",
        "is",
        "in",
        "of",
        "to",
        "or",
        "be",
        "by",
        "he",
        "as",
        "at",
        "it",
        "on",
        "no",
        "if",
        "an",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for shelf in dict.fromkeys(b["shelf"] for b in books):
        path = OUT / f"{shelf}.sqlite"
        path.unlink(missing_ok=True)
        db = sqlite3.connect(path)
        db.executescript(SCHEMA)
        for n, book in enumerate((b for b in books if b["shelf"] == shelf), 1):
            db.execute(
                "insert into source values (?,?,?,?,?,?,?)",
                (n, *(book.get(k) for k in ("slug", "title", "author", "translator", "year", "url"))),
            )
            rows = [
                (page, scan, re.sub(r"\b[a-z]{4,}\b", lambda w: right.get(w[0], w[0]), text))
                for page, scan, text in found[book["slug"]]
                if share_known(text, known) >= 0.65
            ]
            assert rows, f"no pages for {book['slug']}"
            db.executemany(
                "insert into passage (source_id, page, scan, text) values (?,?,?,?)",
                [(n, *row) for row in rows],
            )
            numbered = sum(1 for r in rows if r[0])
            print(
                f"{shelf:8} {book['slug']:24} {len(rows):6} passages, {numbered / len(rows):4.0%} with a page"
            )
        db.execute("insert into words(words) values ('rebuild')")
        db.execute("insert into words(words) values ('optimize')")
        db.commit()
        db.execute("vacuum")
        db.close()
        print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
