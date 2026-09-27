import pytest
import os
from data_ingestion.retrieval import query
from data_ingestion.pipeline import ingest
from data_ingestion.config import DATABASE_PATH
from data_ingestion.database import metadata_db
from data_ingestion.vector_store.qdrant_store import LocalQdrantBackend

@pytest.fixture(scope="module")
def setup_dataset():
    # Clear the database and vector store before running
    metadata_db.clear_database()
    qdrant = LocalQdrantBackend()
    qdrant.reset_collection()
    qdrant.close()
    
    # Ingest the test PDF
    fixture_path = os.path.join(os.path.dirname(__file__), "fixtures", "sample.pdf")
    res1 = ingest(fixture_path)
    
    # Ingest a second one for dataset isolation tests
    fixture_path_2 = os.path.join(os.path.dirname(__file__), "fixtures", "sample.txt")
    res2 = ingest(fixture_path_2)
    
    yield res1['dataset_id'], res2['dataset_id']

def test_relevant_query_returns_result(setup_dataset):
    ds1, _ = setup_dataset
    results = query("What is the revenue in 2025?", dataset_id=ds1)
    assert len(results) > 0
    assert results[0].score >= 0.60

def test_relevant_analytical_query_returns_result(setup_dataset):
    ds1, _ = setup_dataset
    results = query("What was the revenue growth from 2024 to 2025?", dataset_id=ds1)
    assert len(results) > 0
    assert results[0].score >= 0.60

def test_relevant_employees_query_returns_result(setup_dataset):
    ds1, _ = setup_dataset
    results = query("How many employees did Example Corporation have in 2025?", dataset_id=ds1)
    assert len(results) > 0
    assert results[0].score >= 0.60

def test_unrelated_query_returns_no_result(setup_dataset):
    ds1, _ = setup_dataset
    results = query("Who is Ronaldo?", dataset_id=ds1)
    assert len(results) == 0

def test_unsupported_fact_returns_no_result(setup_dataset):
    ds1, _ = setup_dataset
    results = query("What was the profit in 2025?", dataset_id=ds1)
    assert len(results) == 0

def test_dataset_filter_is_respected(setup_dataset):
    ds1, ds2 = setup_dataset
    # Query a fact known to be in ds1, but filter to ds2
    results = query("What is the revenue in 2025?", dataset_id=ds2)
    # Shouldn't find anything in ds2 because it's in ds1
    assert len(results) == 0

def test_threshold_is_applied(setup_dataset):
    ds1, _ = setup_dataset
    # A query that has a low score, lower than 0.60 but higher than 0
    results_no_threshold = query("What is the capital of France?", dataset_id=ds1, similarity_threshold=0.0)
    assert len(results_no_threshold) > 0
    
    # With default threshold it should be 0
    results_with_threshold = query("What is the capital of France?", dataset_id=ds1)
    assert len(results_with_threshold) == 0
