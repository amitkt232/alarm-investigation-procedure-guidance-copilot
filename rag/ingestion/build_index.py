from pathlib import Path
from rag.retrieval.service import DocumentRetriever
from apps.backend.config import settings
if __name__ == "__main__":
    count=DocumentRetriever(settings.vector_store_url,settings.document_path).ingest()
    print(f"Indexed {count} document chunks")
