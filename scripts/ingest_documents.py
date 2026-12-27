from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rag.retrieval.service import DocumentRetriever
from apps.backend.config import settings
if __name__ == '__main__':
    count=DocumentRetriever(settings.vector_store_url,settings.document_path).ingest()
    print(f"Ingested {count} chunks from {settings.document_path}")
