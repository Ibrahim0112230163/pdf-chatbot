"""Small persisted TF-IDF vector store. Offline lexical baseline, not a neural embedding."""
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np

STOP = set("a an the is are was were be being been what which who how why when where does do did can could would should will to of in on at for from with and or as it its this that these those by about me tell explain book pdf according using use only please".split())


def tokens(text: str) -> list[str]:
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    text = text.replace("k-nn", "knn").replace("k-nearest", "knn")
    text = re.sub(r"\bneural nets?\b", "neural network", text).replace("regularization", "regularisation")
    return [w for w in re.findall(r"[a-z]+|\d+(?:\.\d+)*", text) if w not in STOP]


class VectorStore:
    def __init__(self, chunks: list[dict], vocabulary: dict, idf: np.ndarray, vectors: np.ndarray):
        self.chunks, self.vocabulary, self.idf, self.vectors = chunks, vocabulary, idf, vectors
        self.semantic = None
        self._row_vectors = {}

    @staticmethod
    def document(chunk):
        return f"{chunk['section']} {chunk['label']} {chunk['text']}"

    @classmethod
    def build(cls, chunks: list[dict], directory: Path):
        documents = [tokens(cls.document(c)) for c in chunks]
        vocab = {token: i for i, token in enumerate(sorted({t for doc in documents for t in doc}))}
        df = Counter(t for doc in documents for t in set(doc))
        idf = np.array([np.log((1 + len(chunks)) / (1 + df[t])) + 1 for t in vocab], dtype=np.float32)
        store = cls(chunks, vocab, idf, np.empty(0))
        store.vectors = np.stack([store.encode(cls.document(c)) for c in chunks])
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "metadata.json").write_text(json.dumps(dict(chunks=chunks,vocabulary=vocab),ensure_ascii=False),encoding="utf-8")
        np.savez_compressed(directory / "vectors.npz", idf=idf, vectors=store.vectors)
        return store

    @classmethod
    def load(cls, directory: Path):
        data = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
        with np.load(directory / "vectors.npz", allow_pickle=False) as arr:
            return cls(data["chunks"], data["vocabulary"], arr["idf"].copy(), arr["vectors"].copy())

    def encode(self, text):
        vec = np.zeros(len(self.vocabulary), dtype=np.float32)
        for token, count in Counter(tokens(text)).items():
            if token in self.vocabulary:
                i = self.vocabulary[token]
                vec[i] = (1 + np.log(count)) * self.idf[i]
        norm = np.linalg.norm(vec)
        return vec / norm if norm else vec

    def search(self, question: str, k: int = 6) -> list[dict]:
        query = self.encode(question)
        scores = self.vectors @ query
        definition_bonuses = np.zeros(len(self.chunks),dtype=np.float32)
        definition = re.match(r"(?:what (?:is|are)|define|explain)\s+(.+?)[?.]?$", question.lower().strip())
        subject = definition[1].strip("?. ") if definition else None
        # Exact asset identifiers should survive long-table length normalisation.
        requested = re.findall(r"(?:table|figure)\s+[a-z0-9]+\.\d+\.\d+", question.lower())
        for i, chunk in enumerate(self.chunks):
            if chunk["label"].lower() in requested:
                scores[i] += 1
            if subject:
                definitions = re.findall(r"Definition [\d.]+ \((.+?)\)\.",chunk["text"])
                subject_terms = set(tokens(subject))
                if (subject_terms and any(subject_terms <= set(tokens(term)) for term in definitions)) or re.search(r"(?:^|\n)"+re.escape(subject)+r"\.",chunk["text"],re.I):
                    scores[i] += .4
                    definition_bonuses[i] = .4
            if chunk["type"] == "table":
                # Compare the question with each complete row: long tables should
                # not lose a relevant comparison merely due to vector length.
                if i not in self._row_vectors:
                    self._row_vectors[i] = np.stack([self.encode(" ".join(map(str,chunk["columns"]+row))) for row in chunk["rows"]])
                scores[i] = max(scores[i],float(np.max(self._row_vectors[i] @ query)))
        lexical_scores = scores.copy()
        if self.semantic is not None:
            semantic_scores = self.semantic.scores(question)
            scores = .55*semantic_scores + .45*scores + .55*definition_bonuses
        indices = np.argsort(-scores)[:k]
        return [dict(self.chunks[i],score=round(float(scores[i]),5),lexical_score=round(float(lexical_scores[i]),5)) for i in indices if scores[i] > 0]

