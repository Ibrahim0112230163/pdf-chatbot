import asyncio
import json
from pathlib import Path

import numpy as np
import pytest

from app.calculation_tools import model_calculation
from app.llm import validate_answer
from app.semantic import SemanticStore, embedding_views
from app.evidence import unsupported_precision_or_term

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def chunks():
    return json.loads((ROOT / 'data/chunks.json').read_text(encoding='utf-8'))


def test_model_calculation_uses_book_coefficients(chunks):
    answer,sources = model_calculation({'operation':'house_price','arguments':{'area':70,'age':5}},
                                      'Estimate a 70 square metre home aged 5 years.',chunks)
    assert '$179,500.00' in answer
    assert sources[0]['page']==16


def test_model_cannot_invent_calculation_inputs(chunks):
    answer,sources = model_calculation({'operation':'house_price','arguments':{'area':70,'age':5}},
                                      'What is the price of a 70 square metre house?',chunks)
    assert sources==[]
    assert "don't know" in answer


def test_model_requires_retrieved_formula():
    answer,sources = model_calculation({'operation':'house_price','arguments':{'area':70,'age':5}},
                                      '70 square metres, 5 years',[])
    assert not sources


def test_percentage_arguments(chunks):
    answer,sources = model_calculation({'operation':'bayes','arguments':{'prevalence':.1}},
                                      'At 10% prevalence, what is the positive predictive value of the book test?',chunks)
    assert '67.86%' in answer


@pytest.mark.parametrize('value',[float('inf'),float('nan'),True,10**20,10**1000,'__import__("os")'])
def test_invalid_tool_numbers(chunks,value):
    answer,sources=model_calculation({'operation':'sigmoid','arguments':{'z':value}},'sigmoid at 0',chunks)
    assert not sources


def test_tool_names_are_allowlisted(chunks):
    with pytest.raises(ValueError):
        model_calculation({'operation':'exec','arguments':{}},'run code',chunks)


def test_quote_is_required_for_supported_answer(chunks):
    with pytest.raises(ValueError):
        validate_answer({'supported':True,'answer':'invented','citations':[]},chunks[:1])


def test_retrieval_id_alone_does_not_validate_quote(chunks):
    with pytest.raises(ValueError):
        validate_answer({'supported':True,'answer':'invented','citations':[{'id':chunks[0]['id'],'quote':'This quote is not in the document.'}]},chunks[:1])


def test_abstention_discards_answer_and_sources(chunks):
    answer,sources=validate_answer({'supported':False,'answer':'unsupported content','citations':[{'id':chunks[0]['id']}]},chunks)
    assert answer=="I don't know based on this book."
    assert sources==[]


def test_embedding_views_keep_atomic_source_pointers(chunks):
    texts,owners=embedding_views(chunks)
    assert len(texts)==len(owners)
    assert set(owners)==set(range(len(chunks)))
    index=next(i for i,c in enumerate(chunks) if c['label']=='Table A.1.1')
    assert sum(owners==index)==1+len(chunks[index]['rows'])


def test_semantic_index_rejects_stale_corpus(chunks):
    changed=[dict(c) for c in chunks]
    changed[0]['text']='changed reference data'
    with pytest.raises(ValueError,match='stale'):
        SemanticStore.load(changed,ROOT / 'data/index')


def test_semantic_windows_map_to_complete_table(chunks):
    store=SemanticStore.load(chunks,ROOT / 'data/index')
    scores=store.scores('Which algorithms are slow to scale to big data?')
    assert chunks[int(np.argmax(scores))]['label']=='Table A.1.1'


def test_exact_chart_value_requires_exact_evidence(chunks):
    chart=next(c for c in chunks if c['label']=='Figure 5.5.1')
    assert unsupported_precision_or_term('What is the exact loss value in the figure?',[chart])
    assert not unsupported_precision_or_term('Approximately when should training stop?',[chart])


def test_explicit_figure_numbers_are_still_answerable(chunks):
    chart=next(c for c in chunks if c['label']=='Figure 5.3.1')
    assert not unsupported_precision_or_term('What is the exact AUC value in this figure?',[chart])


def test_compound_metric_requires_more_than_individual_words():
    hits=[dict(type='text',text='Report precision, recall, F1 and AUC.')]
    assert unsupported_precision_or_term('Explain precision-recall AUC.',hits)
    hits[0]['text']='Precision-recall AUC is explicitly described here.'
    assert not unsupported_precision_or_term('Explain precision-recall AUC.',hits)


def test_scientific_notation_is_not_silently_truncated(chunks):
    from app.calculations import calculation
    answer,sources=calculation('What is sigmoid z = 1e3?',chunks)
    assert 'sigmoid(1000)' in answer
    assert '1.000000' in answer


def test_bayes_respects_rate_before_parameter_name(chunks):
    from app.calculations import calculation
    answer,sources=calculation('Medical test with 10% prevalence, 80% sensitivity and 10% false positive rate. What fraction of positives are true?',chunks)
    assert '47.06%' in answer


def test_unknown_percentage_is_not_ignored(chunks):
    from app.calculations import calculation
    assert calculation('Medical test has 80% accuracy. What fraction of positives are true?',chunks) is None
