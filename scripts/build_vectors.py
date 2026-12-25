"""Makes the files for searching the Library by meaning: apps/api/medhodya/data/library/*.npz.

    uv run --with scipy python scripts/build_vectors.py

Run it after scripts/build_library.py. No AI service or downloaded model is used. Words that keep the same
company in our own books get similar numbers (latent semantic analysis: TF-IDF, then a truncated SVD), so a
passage can be found without sharing a word with the question. Words are read with the glossary, so a Hindi
question meets an English page.
"""

import hashlib
import sqlite3
from collections import Counter
from pathlib import Path

import numpy as np
from medhodya.knowledge.words import read
from scipy.sparse import csr_matrix  # type: ignore[import-untyped]
from scipy.sparse.linalg import svds  # type: ignore[import-untyped]

SIZE = 160  # numbers for each word and passage
FEWEST = 3  # a word in fewer passages says too little
LIBRARY = Path(__file__).parents[1] / "apps/api/medhodya/data/library"


def small(matrix: np.ndarray) -> np.ndarray:
    unit = matrix / np.maximum(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-9)
    return np.round(unit * 127).astype(np.int8)


def build(shelf: str) -> None:
    path = LIBRARY / f"{shelf}.sqlite"
    rows = sqlite3.connect(path).execute("select id, text from passage order by id").fetchall()
    counts = [Counter(idea.key for idea in read(text)) for _, text in rows]
    seen = Counter(term for count in counts for term in count)
    terms = sorted(t for t, n in seen.items() if FEWEST <= n <= len(rows) / 3)
    column = {t: i for i, t in enumerate(terms)}
    idf = np.array([np.log(len(rows) / seen[t]) for t in terms])
    cells = [(r, column[t], 1.0) for r, count in enumerate(counts) for t in count if t in column]
    at, of, one = zip(*cells, strict=True)
    weights = csr_matrix((one, (at, of)), shape=(len(rows), len(terms))).multiply(idf).tocsr()
    lengths = np.sqrt(np.asarray(weights.multiply(weights).sum(axis=1)).ravel())
    weights = weights.multiply(1 / np.maximum(lengths, 1e-9)[:, None]).tocsr()
    rng = np.random.default_rng(1)
    _, _, directions = svds(weights, k=SIZE, v0=rng.standard_normal(min(weights.shape)))
    np.savez_compressed(
        LIBRARY / f"{shelf}.npz",
        library=hashlib.sha256(path.read_bytes()).hexdigest(),
        terms=np.array(terms),
        rarity=idf.astype(np.float32),
        # A word's own direction, with its weight: a question is the sum of its words.
        words=(directions.T * idf[:, None]).astype(np.float16),
        ids=np.array([i for i, _ in rows], dtype=np.int32),
        passages=small(weights @ directions.T),
    )
    print(shelf, len(rows), "passages,", len(terms), "words")


if __name__ == "__main__":
    for name in ("jyotish", "vedas"):
        build(name)
