"""RAG ingestion and retrieval contracts using fakes (no model download required)."""
from __future__ import annotations

import sys
from types import SimpleNamespace

from rag.retrieval.service import DocumentRetriever


class FakeArray(list):
    def tolist(self):
        return list(self)


class FakeEmbeddingModel:
    def __init__(self, *_args, **_kwargs):
        pass

    def encode(self, value, normalize_embeddings=True):
        if isinstance(value, list):
            return FakeArray([FakeArray([0.1, 0.2]) for _ in value])
        return FakeArray([0.1, 0.2])


class FakeCollection:
    def __init__(self):
        self.upsert_payload = None
        self.query_payload = None
        self.query_payloads = []

    def upsert(self, **kwargs):
        self.upsert_payload = kwargs

    def count(self):
        return 14

    def query(self, **kwargs):
        self.query_payload = kwargs
        self.query_payloads.append(kwargs)
        if kwargs.get("where") == {"asset_id": "GLOBAL"}:
            return {
                "documents": [["Repeated alarms should be investigated using alarm philosophy principles."]],
                "metadatas": [[{
                    "source": "alarm-philosophy.md",
                    "section": "chunk-1",
                    "document_type": "alarm_philosophy",
                    "asset_id": "GLOBAL",
                }]],
                "distances": [[0.5]],
                "ids": [["alarm-philosophy-1"]],
            }
        return {
            "documents": [["Procedure evidence for BFP-101."]],
            "metadatas": [[{
                "source": "bfp-101-operating-procedure.md",
                "section": "chunk-2",
                "document_type": "operating_procedure",
                "asset_id": "BFP-101",
            }]],
            "distances": [[0.4]],
            "ids": [["bfp-101-operating-procedure-2"]],
        }


def install_fake_model(monkeypatch):
    monkeypatch.setitem(
        sys.modules,
        "sentence_transformers",
        SimpleNamespace(SentenceTransformer=FakeEmbeddingModel),
    )


def test_ingestion_captures_asset_and_global_metadata(tmp_path, monkeypatch):
    install_fake_model(monkeypatch)
    docs = tmp_path / "documents"
    docs.mkdir()
    (docs / "bfp-101-operating-procedure.md").write_text(
        "# Normal checks\n\nCheck the approved suction and discharge operating limits.",
        encoding="utf-8",
    )
    (docs / "bfp-troubleshooting-guide.md").write_text(
        "# Troubleshooting\n\nReview suction supply and strainer differential pressure.",
        encoding="utf-8",
    )
    (docs / "alarm-philosophy.md").write_text(
        "# Alarm handling\n\nRepeated alarms should be investigated using process evidence.",
        encoding="utf-8",
    )

    collection = FakeCollection()
    retriever = DocumentRetriever(str(tmp_path / "index"), str(docs))
    retriever._get_collection = lambda: collection

    count = retriever.ingest()

    assert count == 3
    metadata_by_source = {
        metadata["source"]: metadata
        for metadata in collection.upsert_payload["metadatas"]
    }
    assert metadata_by_source["bfp-101-operating-procedure.md"]["asset_id"] == "BFP-101"
    assert metadata_by_source["bfp-troubleshooting-guide.md"]["asset_id"] == "BFP-101"
    assert metadata_by_source["alarm-philosophy.md"]["asset_id"] == "GLOBAL"
    assert metadata_by_source["alarm-philosophy.md"]["document_type"] == "alarm_philosophy"


def test_retrieval_applies_asset_and_global_filter(tmp_path, monkeypatch):
    install_fake_model(monkeypatch)
    collection = FakeCollection()
    retriever = DocumentRetriever(str(tmp_path / "index"), str(tmp_path / "docs"))
    retriever._get_collection = lambda: collection

    hits = retriever.retrieve("alarm procedure for BFP-101", top_k=5, asset_id="BFP-101")

    assert collection.query_payloads[0]["where"] == {
        "$or": [{"asset_id": "BFP-101"}, {"asset_id": "GLOBAL"}]
    }
    assert collection.query_payloads[1]["where"] == {"asset_id": "GLOBAL"}
    assert hits[0]["source"] == "bfp-101-operating-procedure.md"
    assert hits[0]["section"] == "chunk-2"
    assert any(hit["source"] == "alarm-philosophy.md" for hit in hits)
    # Chroma's default L2 distance is squared; normalized vectors map to cosine as 1-d/2.
    assert hits[0]["score"] == 0.8


def test_retrieval_without_asset_does_not_add_filter(tmp_path, monkeypatch):
    install_fake_model(monkeypatch)
    collection = FakeCollection()
    retriever = DocumentRetriever(str(tmp_path / "index"), str(tmp_path / "docs"))
    retriever._get_collection = lambda: collection

    retriever.retrieve("generic alarm philosophy", top_k=3)

    assert "where" not in collection.query_payload


def test_retrieval_returns_empty_when_relevance_is_below_threshold(tmp_path, monkeypatch):
    install_fake_model(monkeypatch)
    collection = FakeCollection()
    original_query = collection.query

    def low_relevance_query(**kwargs):
        result = original_query(**kwargs)
        result["distances"] = [[2.0]]
        return result

    collection.query = low_relevance_query
    retriever = DocumentRetriever(str(tmp_path / "index"), str(tmp_path / "docs"))
    retriever._get_collection = lambda: collection
    assert retriever.retrieve("unrelated text", top_k=3) == []


def test_retrieval_returns_empty_for_blank_query(tmp_path):
    retriever = DocumentRetriever(str(tmp_path / "index"), str(tmp_path / "docs"))
    assert retriever.retrieve("   ") == []
