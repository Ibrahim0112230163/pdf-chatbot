import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from app.engine import Engine
from app.llm import ModelError
from app.models import AskRequest, AskResponse

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def create_app(index_dir: Path = ROOT / "data/index"):
    app = FastAPI(title="Machine Learning Essentials — PDF Chatbot",version="0.1.0",
                  description="Offline retrieval preview and Python calculations. LLM configuration is deferred.")
    app.state.engine = None

    def get_engine():
        if app.state.engine is None:
            try:
                app.state.engine = Engine(index_dir)
            except (OSError, ValueError, KeyError):
                raise HTTPException(503,"Search index is missing or unreadable. Run: python -m scripts.ingest")
        return app.state.engine

    @app.get("/health")
    def health():
        engine = get_engine()
        return dict(status="ok",answer_mode=os.getenv("ANSWER_MODE","preview"),
                    chunks=len(engine.store.chunks),embedding="tfidf-lexical",
                    model_configured=bool(os.getenv("LLM_MODEL","")))

    @app.post("/ask",response_model=AskResponse)
    async def ask(request: AskRequest):
        try:
            return await get_engine().ask(request.question)
        except ModelError as exc:
            raise HTTPException(502,str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(503,"Invalid server configuration or index") from exc

    @app.get("/figures/{name}")
    def figure(name: str):
        # An allowlist from ingested metadata prevents arbitrary file reads.
        engine = get_engine()
        allowed = {Path(c["image"]).name for c in engine.store.chunks if "image" in c}
        if name not in allowed:
            raise HTTPException(404,"Figure not found")
        path = ROOT / "data/figures" / name
        if not path.is_file():
            raise HTTPException(404,"Figure image is missing; rebuild the index")
        return FileResponse(path,media_type="image/png")

    return app


app = create_app()
