"""Local BGE embeddings, persisted as a NumPy vector store with source pointers."""
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = "BAAI/bge-small-en-v1.5"


def fingerprint(chunks):
    return hashlib.sha256(json.dumps(chunks,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def embedding_views(chunks):
    """Short embedding views never replace or cut the atomic answer evidence."""
    texts, owners = [], []
    for index,chunk in enumerate(chunks):
        prefix = f"{chunk['section']}. {chunk['label']}. "
        if chunk["type"]=="table":
            views = [chunk.get("caption",chunk["label"])+" "+"; ".join(chunk["columns"])]
            views += ["; ".join(f"{col}: {value}" for col,value in zip(chunk["columns"],row)) for row in chunk["rows"]]
        else:
            words = chunk["text"].split()
            # Overlap protects meanings near encoder window boundaries. The full
            # original table/formula/example is still returned when any view hits.
            views = [" ".join(words[start:start+200]) for start in range(0,len(words),160)]
        for view in views:
            texts.append(prefix+view)
            owners.append(index)
    return texts,np.asarray(owners,dtype=np.int32)


def encoder(model=MODEL,offline=False):
    from fastembed import TextEmbedding
    return TextEmbedding(model_name=model,cache_dir=str(ROOT / "data/model_cache"),
                         threads=4,providers=["CPUExecutionProvider"],local_files_only=offline)


class SemanticStore:
    def __init__(self,vectors,owners,chunks,model=MODEL):
        self.vectors,self.owners,self.chunks,self.model = vectors,owners,chunks,model
        self._encoder = None

    @classmethod
    def build(cls,chunks,directory):
        texts,owners = embedding_views(chunks)
        model = encoder()
        vectors = np.asarray(list(model.passage_embed(texts,batch_size=32)),dtype=np.float32)
        vectors /= np.maximum(np.linalg.norm(vectors,axis=1,keepdims=True),1e-12)
        directory.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(directory / "semantic.npz",vectors=vectors,owners=owners)
        metadata = dict(model=MODEL,dimensions=int(vectors.shape[1]),views=len(texts),
                        corpus_sha256=fingerprint(chunks))
        (directory / "semantic.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
        return metadata

    @classmethod
    def load(cls,chunks,directory):
        metadata = json.loads((directory / "semantic.json").read_text(encoding="utf-8"))
        if metadata["corpus_sha256"] != fingerprint(chunks):
            raise ValueError("Semantic index is stale; rebuild it from the current chunks")
        with np.load(directory / "semantic.npz",allow_pickle=False) as data:
            vectors,owners = data["vectors"].copy(),data["owners"].copy()
        if vectors.shape != (len(owners),metadata["dimensions"]) or not np.isfinite(vectors).all():
            raise ValueError("Invalid semantic vectors")
        if len(owners)==0 or owners.min()<0 or owners.max()>=len(chunks):
            raise ValueError("Invalid semantic source pointers")
        return cls(vectors,owners,chunks,metadata["model"])

    def scores(self,question):
        if self._encoder is None:
            self._encoder = encoder(self.model,offline=True)
        query = np.asarray(next(iter(self._encoder.query_embed(question))),dtype=np.float32)
        query /= max(float(np.linalg.norm(query)),1e-12)
        scores = np.zeros(len(self.chunks),dtype=np.float32)
        np.maximum.at(scores,self.owners,self.vectors @ query)
        return scores

