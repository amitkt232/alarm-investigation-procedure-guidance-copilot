"""Chroma retrieval with local sentence-transformer embeddings and source metadata."""
from __future__ import annotations

from pathlib import Path
from typing import Any


EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "operating_procedures"
MIN_RELEVANCE_SCORE = 0.15


def _document_metadata(path: Path, chunk_index: int) -> dict[str, str]:
    """Build stable metadata used for filtering and citations."""
    stem = path.stem.lower()
    is_bfp_document = stem.startswith(("bfp-101", "bfp-troubleshooting"))
    if "operating-procedure" in stem:
        document_type = "operating_procedure"
    elif "troubleshooting" in stem:
        document_type = "troubleshooting_guide"
    elif "alarm-philosophy" in stem:
        document_type = "alarm_philosophy"
    else:
        document_type = "engineering_reference"

    return {
        "source": path.name,
        "section": f"chunk-{chunk_index}",
        "document_type": document_type,
        "asset_id": "BFP-101" if is_bfp_document else "GLOBAL",
    }


class DocumentRetriever:
    def __init__(self, persist_dir: str = "./.chroma", document_dir: str = "./rag/documents"):
        self.persist_dir = persist_dir
        self.document_dir = Path(document_dir)
        self._collection = None

    def _get_collection(self):
        if self._collection is None:
            import chromadb

            self.client = chromadb.PersistentClient(path=self.persist_dir)
            # Normalized embeddings use Chroma's squared-L2 distance. Retrieval
            # converts that distance back to cosine similarity below.
            self._collection = self.client.get_or_create_collection(
                COLLECTION_NAME, metadata={"hnsw:space": "l2"}
            )
        return self._collection

    def ingest(self) -> int:
        """Read Markdown documents, paragraph-chunk, embed, and upsert metadata."""
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(EMBEDDING_MODEL)
        collection = self._get_collection()
        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str, str]] = []

        for path in sorted(self.document_dir.glob("**/*.md")):
            text = path.read_text(encoding="utf-8")
            chunks = [part.strip() for part in text.split("\n\n") if len(part.strip()) > 40]
            for index, chunk in enumerate(chunks):
                ids.append(f"{path.stem}-{index}")
                documents.append(chunk)
                metadatas.append(_document_metadata(path, index))

        if not documents:
            return 0

        vectors = model.encode(documents, normalize_embeddings=True).tolist()
        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=vectors,
        )
        return len(documents)

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        asset_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve relevant chunks, optionally scoped to one asset plus global docs."""
        if not query.strip() or top_k < 1:
            return []

        collection = self._get_collection()
        collection_count = collection.count()
        if collection_count == 0:
            return []

        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(EMBEDDING_MODEL)
        query_args: dict[str, Any] = {
            "query_embeddings": [
                model.encode(query, normalize_embeddings=True).tolist()
            ],
            "n_results": min(top_k, collection_count),
        }
        if asset_id:
            query_args["where"] = {
                "$or": [
                    {"asset_id": asset_id},
                    {"asset_id": "GLOBAL"},
                ]
            }

        query_vector = model.encode(query, normalize_embeddings=True).tolist()
        query_args["query_embeddings"] = [query_vector]
        result = collection.query(**query_args)

        def convert_result(raw_result: dict[str, Any]) -> list[dict[str, Any]]:
            documents = raw_result.get("documents", [[]])[0] or []
            metadatas = raw_result.get("metadatas", [[]])[0] or []
            distances = raw_result.get("distances", [[]])[0] or []
            ids = raw_result.get("ids", [[]])[0] or []
            converted: list[dict[str, Any]] = []
            for document, metadata, distance, document_id in zip(
                documents, metadatas, distances, ids
            ):
                # For unit-normalized vectors, squared L2 distance = 2 - 2*cosine.
                cosine_similarity = max(-1.0, min(1.0, 1.0 - float(distance) / 2.0))
                converted.append(
                    {
                        "id": document_id,
                        "text": document,
                        "source": metadata["source"],
                        "section": metadata["section"],
                        "document_type": metadata.get("document_type", "unknown"),
                        "asset_id": metadata.get("asset_id", "GLOBAL"),
                        "score": round(cosine_similarity, 4),
                    }
                )
            return converted

        hits = convert_result(result)
        # Keep site-wide alarm philosophy eligible even when several asset-specific
        # chunks rank ahead of it in the combined asset/global query.
        if asset_id and not any(hit["asset_id"] == "GLOBAL" for hit in hits):
            global_result = collection.query(
                query_embeddings=[query_vector],
                n_results=min(3, collection_count),
                where={"asset_id": "GLOBAL"},
            )
            hits.extend(convert_result(global_result))

        unique_hits = {hit["id"]: hit for hit in hits}
        ranked_hits = sorted(
            unique_hits.values(), key=lambda hit: hit["score"], reverse=True
        )
        return [
            hit for hit in ranked_hits if hit["score"] >= MIN_RELEVANCE_SCORE
        ][:top_k]
