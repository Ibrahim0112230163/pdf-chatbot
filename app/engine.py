import os
from pathlib import Path

from app.calculations import calculation
from app.evidence import unsupported_precision_or_term
from app.llm import generate
from app.models import AskResponse, Source
from app.retrieval import VectorStore, tokens
from app.semantic import SemanticStore

UNKNOWN = "I don't know based on this book."


class Engine:
    def __init__(self, directory: Path):
        self.store = VectorStore.load(directory)
        self.retrieval_mode = os.getenv("RETRIEVAL_MODE","hybrid")
        if self.retrieval_mode == "hybrid":
            self.store.semantic = SemanticStore.load(self.store.chunks,directory)
        elif self.retrieval_mode != "lexical":
            raise ValueError("RETRIEVAL_MODE must be hybrid or lexical")

    @staticmethod
    def response(answer, chunks):
        sources = []
        for chunk in chunks:
            if chunk is None:
                continue
            source = Source(**{key:chunk[key] for key in ("section","page","type","label")})
            if source not in sources:
                sources.append(source)
        return AskResponse(answer=answer,sources=sources)

    async def ask(self, question: str):
        hits = self.store.search(question,k=8)
        if not hits or hits[0]["score"] < .13:
            return self.response(UNKNOWN,[])
        if unsupported_precision_or_term(question,hits):
            return self.response(UNKNOWN,[])
        if computed := calculation(question,hits):
            return self.response(*computed)
        mode = os.getenv("ANSWER_MODE","preview")
        if mode == "openai":
            return self.response(*await generate(question,hits))
        if mode != "preview":
            raise ValueError("ANSWER_MODE must be preview or openai")
        # The offline mode cannot perform entailment. Abstain on low vocabulary
        # coverage and explicitly label everything it does return as source excerpts.
        terms = set(tokens(question))
        evidence = set(tokens(" ".join(h["text"] for h in hits[:3])))
        meaningful = {w for w in terms if not w.isdigit()}
        if meaningful and len(meaningful & evidence)/len(meaningful) < .75:
            return self.response(UNKNOWN,[])
        chosen = hits[0]
        # Tables and figures are atomic: never truncate their evidence.
        answer = chosen["text"]
        if chosen["type"] == "table":
            answer = answer.split("\nRow relationships:")[0]
        return self.response("Book excerpt (offline preview; no LLM synthesis):\n"+answer,[chosen])

