import os
import json
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.engine import Engine
from app.llm import ModelError
from app.metrics import MetricsStore
from app.models import AskRequest, AskResponse

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def create_app(index_dir: Path = ROOT / "data/index", metrics_path: Path | None = None):
    app = FastAPI(title="Machine Learning Essentials — PDF Chatbot",version="0.2.0",
                  description="Hybrid PDF retrieval, cited model answers and verified Python calculations. Configure a model or use offline preview.")
    app.state.engine = None
    app.state.metrics = MetricsStore(metrics_path or ROOT / "runtime/chat_metrics.sqlite3")
    app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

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
                    chunks=len(engine.store.chunks),embedding="bge-small + tfidf" if engine.store.semantic else "tfidf-lexical",
                    retrieval_mode=engine.retrieval_mode,
                    model_configured=bool(os.getenv("LLM_MODEL","")))

    @app.get("/")
    def chat_page():
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @app.post("/ask",response_model=AskResponse)
    async def ask(request: AskRequest):
        try:
            response, metrics = await get_engine().ask_with_metrics(request.question)
            app.state.metrics.record(metrics)
            return response
        except ModelError as exc:
            raise HTTPException(exc.status_code,str(exc),headers={"Retry-After":str(exc.retry_after)} if exc.retry_after else None) from exc
        except ValueError as exc:
            raise HTTPException(503,"Invalid server configuration or index") from exc

    @app.post("/ask/stream")
    async def ask_stream(request: AskRequest):
        async def events():
            yield "data: " + json.dumps({"type": "start"}) + "\n\n"
            try:
                response, metrics = await get_engine().ask_with_metrics(request.question)
                estimated_cost = app.state.metrics.record(metrics)
            except ModelError as exc:
                yield "data: " + json.dumps({"type": "error", "message": str(exc)}) + "\n\n"
                return
            except HTTPException as exc:
                yield "data: " + json.dumps({"type": "error", "message": exc.detail}) + "\n\n"
                return
            except ValueError:
                yield "data: " + json.dumps({"type": "error", "message": "Invalid server configuration or index"}) + "\n\n"
                return
            for offset in range(0, len(response.answer), 48):
                yield "data: " + json.dumps({
                    "type": "chunk",
                    "text": response.answer[offset:offset + 48],
                }, ensure_ascii=False) + "\n\n"
            yield "data: " + json.dumps({
                "type": "done",
                "sources": [source.model_dump() for source in response.sources],
                "metrics": {**metrics, "estimated_cost_usd": estimated_cost},
            }) + "\n\n"

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/metrics")
    def metrics():
        return app.state.metrics.summary()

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
