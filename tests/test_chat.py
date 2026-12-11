import asyncio
import json

import httpx
import pytest

from app.main import create_app
from app.metrics import MetricsStore


def call(app, method, path, **kwargs):
    async def request():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(request())


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("ANSWER_MODE", "preview")
    monkeypatch.setenv("RETRIEVAL_MODE", "lexical")
    return create_app(metrics_path=tmp_path / "metrics.sqlite3")


def test_chat_page_and_assets_are_served(tmp_path, monkeypatch):
    monkeypatch.setenv("ANSWER_MODE", "preview")
    monkeypatch.setenv("RETRIEVAL_MODE", "lexical")
    app = create_app(metrics_path=tmp_path / "metrics.sqlite3")

    page = call(app, "GET", "/")
    assert page.status_code == 200
    assert "Ask the book" in page.text
    assert call(app, "GET", "/static/chat.js").status_code == 200


def test_streamed_answer_includes_citations_and_records_speed(app):
    response = call(app, "POST", "/ask/stream", json={"question": "What is overfitting?"})
    assert response.status_code == 200
    events = [
        json.loads(line[6:])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    answer = "".join(event["text"] for event in events if event["type"] == "chunk")
    done = next(event for event in events if event["type"] == "done")
    assert "Book excerpt" in answer
    assert done["sources"][0]["page"] == 16
    assert done["metrics"]["latency_ms"] >= 0

    summary = call(app, "GET", "/metrics").json()
    assert summary["requests"] == 1
    assert summary["average_latency_ms"] >= 0


def test_stream_reports_missing_index_in_band(tmp_path, monkeypatch):
    monkeypatch.setenv("ANSWER_MODE", "preview")
    app = create_app(tmp_path / "missing-index", tmp_path / "metrics.sqlite3")

    response = call(app, "POST", "/ask/stream", json={"question": "What is overfitting?"})

    events = [
        json.loads(line[6:])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    assert events[-1]["type"] == "error"
    assert "Search index is missing" in events[-1]["message"]


def test_metrics_estimate_cost_from_configured_provider_prices(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_INPUT_PRICE_PER_MILLION", "0.5")
    monkeypatch.setenv("LLM_OUTPUT_PRICE_PER_MILLION", "1.25")
    metrics = MetricsStore(tmp_path / "metrics.sqlite3")

    cost = metrics.record({
        "latency_ms": 1250,
        "input_tokens": 2000,
        "output_tokens": 1000,
    })

    assert cost == 0.00225
    summary = metrics.summary()
    assert summary["input_tokens"] == 2000
    assert summary["output_tokens"] == 1000
    assert summary["estimated_cost_usd"] == 0.00225
    assert summary["priced_requests"] == 1


def test_metrics_cost_is_unknown_without_usage_or_prices(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_INPUT_PRICE_PER_MILLION", raising=False)
    monkeypatch.delenv("LLM_OUTPUT_PRICE_PER_MILLION", raising=False)
    metrics = MetricsStore(tmp_path / "metrics.sqlite3")

    assert metrics.record({
        "latency_ms": 10,
        "input_tokens": 100,
        "output_tokens": 50,
    }) is None
    assert metrics.summary()["estimated_cost_usd"] is None


def test_api_records_provider_tokens_and_configured_cost(tmp_path, monkeypatch):
    monkeypatch.setenv("ANSWER_MODE", "openai")
    monkeypatch.setenv("RETRIEVAL_MODE", "lexical")
    monkeypatch.setenv("LLM_INPUT_PRICE_PER_MILLION", "0.5")
    monkeypatch.setenv("LLM_OUTPUT_PRICE_PER_MILLION", "1.25")
    app = create_app(metrics_path=tmp_path / "metrics.sqlite3")

    async def fake_generate(question, hits):
        return "Grounded test response", hits[:1], {"input_tokens": 2000, "output_tokens": 1000}

    monkeypatch.setattr("app.engine.generate", fake_generate)
    response = call(app, "POST", "/ask", json={"question": "What is overfitting?"})

    assert response.status_code == 200
    summary = call(app, "GET", "/metrics").json()
    assert summary["input_tokens"] == 2000
    assert summary["output_tokens"] == 1000
    assert summary["estimated_cost_usd"] == 0.00225
