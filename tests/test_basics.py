import asyncio
import json
from pathlib import Path

import httpx
import pytest

from app.main import create_app
from app.retrieval import VectorStore
from scripts.ingest import ingest

ROOT = Path(__file__).resolve().parents[1]


def call(app,method,path,**kwargs):
    async def request():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as client:
            return await client.request(method,path,**kwargs)
    return asyncio.run(request())


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("ANSWER_MODE","preview")
    monkeypatch.setenv("RETRIEVAL_MODE","lexical")
    return create_app(metrics_path=tmp_path / "metrics.sqlite3")


@pytest.mark.parametrize("question",["","  ",None,123,"x"*2001])
def test_invalid_question(app,question):
    assert call(app,"POST","/ask",json={"question":question}).status_code == 422


def test_unknown_fields(app):
    assert call(app,"POST","/ask",json={"question":"Hi","key":"secret"}).status_code == 422


def test_house_calculation_and_api_contract(app):
    response = call(app,"POST","/ask",json={"question":"House-price model: 70 m², 5 years old. Price?"})
    assert response.status_code == 200
    data = response.json()
    assert set(data) == {"answer","sources"}
    assert "$179,500.00" in data["answer"]
    assert data["sources"] == [{"section":"3.2 Fitting by Least Squares","page":16,"type":"formula","label":""}]


def test_loan_tree_answer_uses_grounded_llm(app,monkeypatch):
    import app.llm as llm
    monkeypatch.setenv("ANSWER_MODE","openai")
    monkeypatch.setenv("LLM_MODEL","test-model")

    class FakeClient:
        calls = 0
        request_body = None
        def __init__(self,**kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def post(self,url,**kwargs):
            FakeClient.calls += 1
            FakeClient.request_body = kwargs["json"]
            user_message = json.loads(kwargs["json"]["messages"][1]["content"])
            figure = next(item for item in user_message["evidence"] if item["label"]=="Figure 7.1.1")
            return httpx.Response(200,request=httpx.Request("POST",url),json={
                "choices":[{"message":{"content":json.dumps({
                    "supported":True,
                    "answer":"Reject: the debt ratio 0.5 is above the figure's 0.45 threshold.",
                    "citations":[{"id":figure["id"],"quote":figure["text"][:80]}],
                })}}],
                "usage":{"prompt_tokens":120,"completion_tokens":18},
            })

    class FakeHttpx:
        AsyncClient=FakeClient
        HTTPError=httpx.HTTPError
        HTTPStatusError=httpx.HTTPStatusError
        TimeoutException=httpx.TimeoutException
    monkeypatch.setattr(llm,"httpx",FakeHttpx)

    response = call(app,"POST","/ask",json={
        "question":"Loan tree: income above 40k, debt ratio 0.5. Approve?",
    })

    assert response.status_code == 200
    assert response.json()["answer"].startswith("Reject:")
    assert response.json()["sources"][0]["label"] == "Figure 7.1.1"
    assert response.json()["sources"][0]["page"] == 33
    assert FakeClient.calls == 1
    assert "Loan tree: income above 40k" in FakeClient.request_body["messages"][1]["content"]


def test_missing_index(tmp_path):
    response = call(create_app(tmp_path),"POST","/ask",json={"question":"What is dropout?"})
    assert response.status_code == 503


def test_invalid_pdf_does_not_reuse_annotations(tmp_path):
    pdf = tmp_path / "bad.pdf"
    pdf.write_bytes(b"This is not the reference PDF")
    with pytest.raises(ValueError,match="differs"):
        ingest(pdf,tmp_path / "data")


def test_corpus_integrity():
    chunks = json.loads((ROOT / "data/chunks.json").read_text(encoding="utf-8"))
    assert len({c["id"] for c in chunks}) == len(chunks)
    assert sum(c["type"]=="table" for c in chunks)==15
    assert sum(c["type"]=="figure" for c in chunks)==18
    assert all(1<=c["page"]<=48 and c["section"] for c in chunks)
    for chunk in chunks:
        if chunk["type"]=="table":
            assert all(len(row)==len(chunk["columns"]) for row in chunk["rows"])
        if chunk["type"]=="figure":
            assert (ROOT / "data" / chunk["image"]).is_file()


def test_vector_persistence(tmp_path):
    chunks = json.loads((ROOT / "data/chunks.json").read_text(encoding="utf-8"))
    original = VectorStore.build(chunks,tmp_path)
    restored = VectorStore.load(tmp_path)
    assert original.search("Table A.1.1 slow big data") == restored.search("Table A.1.1 slow big data")


def test_figure_allowlist(app):
    assert call(app,"GET","/figures/Figure_7.1.1.png").status_code == 200
    assert call(app,"GET","/figures/annotations.json").status_code == 404


def test_llm_missing_model_returns_503(app,monkeypatch):
    monkeypatch.setenv("ANSWER_MODE","openai")
    monkeypatch.delenv("LLM_MODEL",raising=False)
    response = call(app,"POST","/ask",json={"question":"What is dropout?"})
    assert response.status_code == 503


def test_llm_fabricated_citation(app,monkeypatch):
    monkeypatch.setenv("ANSWER_MODE","openai")
    monkeypatch.setenv("LLM_MODEL","test-model")

    class FakeClient:
        calls = 0
        def __init__(self,**kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def post(self,*args,**kwargs):
            FakeClient.calls += 1
            return httpx.Response(200,request=httpx.Request("POST","http://test"),json={
                "choices":[{"message":{"content":json.dumps({"supported":True,"answer":"invented","citations":[{"id":"fake","quote":"fake quote"}]})}}]})

    import app.llm as llm
    class FakeHttpx:
        AsyncClient=FakeClient
        HTTPError=httpx.HTTPError
        HTTPStatusError=httpx.HTTPStatusError
        TimeoutException=httpx.TimeoutException
    monkeypatch.setattr(llm,"httpx",FakeHttpx)
    response = call(app,"POST","/ask",json={"question":"What is dropout?"})
    assert response.status_code == 502
    assert FakeClient.calls == 2


@pytest.mark.parametrize("question,page",[
    ("What is overfitting?",16),
    ("What is Laplace smoothing?",31),
    ("Does ridge regression set weights to exactly zero?",18),
])
def test_retrieval_regressions(app,question,page):
    result = call(app,"POST","/ask",json={"question":question}).json()
    assert result["sources"][0]["page"] == page


@pytest.mark.parametrize("question",[
    "What is the current price of Bitcoin?",
    "What exact learning rate was used to train GPT-4?",
])
def test_unrelated_topic_with_shared_vocabulary(app,question):
    result = call(app,"POST","/ask",json={"question":question}).json()
    assert result["sources"] == []
    assert "don't know" in result["answer"]


def test_continuation_paragraph_not_removed_as_header():
    chunks = json.loads((ROOT / "data/chunks.json").read_text(encoding="utf-8"))
    text = " ".join(c["text"] for c in chunks if c["page"]==13 and c["type"]=="text")
    assert "A global minimum is the lowest point" in text


def test_invalid_rates(app):
    result = call(app,"POST","/ask",json={"question":"Medical test: prevalence 120%. What fraction of positive results are true cases?"}).json()
    assert result["sources"] == []
    assert "invalid" in result["answer"]


def test_llm_valid_citation_and_provider_timeout(app,monkeypatch):
    import app.llm as llm
    monkeypatch.setenv("ANSWER_MODE","openai")
    monkeypatch.setenv("LLM_MODEL","test-model")

    class FakeClient:
        fail = False
        calls = 0
        def __init__(self,**kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def post(self,url,**kwargs):
            FakeClient.calls += 1
            if self.fail:
                raise httpx.ReadTimeout("provider timeout")
            context = json.loads(kwargs["json"]["messages"][1]["content"])["evidence"][0]
            return httpx.Response(200,request=httpx.Request("POST",url),json={
                "choices":[{"message":{"content":json.dumps({"supported":True,"answer":"Supported test answer","citations":[{"id":context["id"],"quote":context["text"][:40]}]})}}],
                "usage":{"prompt_tokens":20,"completion_tokens":12}})

    class FakeHttpx:
        AsyncClient=FakeClient
        HTTPError=httpx.HTTPError
        HTTPStatusError=httpx.HTTPStatusError
        TimeoutException=httpx.TimeoutException
    monkeypatch.setattr(llm,"httpx",FakeHttpx)
    response = call(app,"POST","/ask",json={"question":"What is dropout?"})
    assert response.status_code == 200
    assert response.json()["sources"][0]["page"] == 41
    metrics = call(app,"GET","/metrics").json()
    assert metrics["input_tokens"] == 20
    assert metrics["output_tokens"] == 12
    FakeClient.fail = True
    response = call(app,"POST","/ask",json={"question":"What is dropout?"})
    assert response.status_code == 504
    assert FakeClient.calls == 2


def test_llm_retries_invalid_grounded_output_once(app,monkeypatch):
    import app.llm as llm
    monkeypatch.setenv("ANSWER_MODE","openai")
    monkeypatch.setenv("LLM_MODEL","test-model")

    class FakeClient:
        calls = 0
        def __init__(self,**kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def post(self,url,**kwargs):
            FakeClient.calls += 1
            context = json.loads(kwargs["json"]["messages"][1]["content"])["evidence"][0]
            citation = {"id":"fake","quote":"Unsupported citation quote."}
            if FakeClient.calls == 2:
                citation = {"id":context["id"],"quote":context["text"][:40]}
            return httpx.Response(200,request=httpx.Request("POST",url),json={
                "choices":[{"message":{"content":json.dumps({
                    "supported":True,
                    "answer":"Supported test answer",
                    "citations":[citation],
                })}}],
                "usage":{"prompt_tokens":20,"completion_tokens":12},
            })

    class FakeHttpx:
        AsyncClient=FakeClient
        HTTPError=httpx.HTTPError
        HTTPStatusError=httpx.HTTPStatusError
        TimeoutException=httpx.TimeoutException
    monkeypatch.setattr(llm,"httpx",FakeHttpx)

    response = call(app,"POST","/ask",json={"question":"What is dropout?"})

    assert response.status_code == 200
    assert response.json()["answer"] == "Supported test answer"
    assert response.json()["sources"][0]["page"] == 41
    assert FakeClient.calls == 2
    metrics = call(app,"GET","/metrics").json()
    assert metrics["input_tokens"] == 40
    assert metrics["output_tokens"] == 24

