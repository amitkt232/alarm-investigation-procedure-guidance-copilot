# RAG Design

## Corpus and source types

The sample corpus contains three synthetic Markdown documents:

- `bfp-101-operating-procedure.md` — normal operating checks and low-discharge-pressure troubleshooting.
- `bfp-troubleshooting-guide.md` — common boiler-feed-pump symptoms and diagnostic context.
- `alarm-philosophy.md` — alarm handling principles, evidence expectations and authorization boundaries.

These documents are illustrative assignment data, not approved plant procedures.

## Ingestion and extraction

Run `python scripts/ingest_documents.py` locally or `docker compose exec copilot-backend python scripts/ingest_documents.py` in Compose. The ingestion service reads UTF-8 Markdown, splits documents at blank-paragraph boundaries, discards very short fragments, and creates stable IDs from the source filename and chunk number. Each chunk stores:

- `source`: original filename, used for citations
- `section`: stable `chunk-N` identifier
- `document_type`: operating procedure, troubleshooting guide, alarm philosophy or engineering reference
- `asset_id`: `BFP-101` for the two pump-specific documents, `GLOBAL` for site-wide alarm philosophy and other global guidance

Chunking is deliberately simple and reproducible. It does not currently use overlap or semantic boundary detection.

## Embeddings and index

The embedding model is `sentence-transformers/all-MiniLM-L6-v2`. It runs locally on CPU, normalizes vectors, and requires no embedding API key. ChromaDB persists the `operating_procedures` collection under `VECTOR_STORE_URL`. The index uses squared-L2 distance for normalized vectors; the retriever converts that distance to cosine similarity using `1 - distance / 2` before applying the relevance threshold.

The Docker image installs CPU-only PyTorch so the embedding pipeline does not download unused NVIDIA CUDA runtime packages.

## Retrieval and filtering

The orchestration query includes the user's natural-language question, resolved asset name and identifier, and domain terms for alarm investigation, troubleshooting and procedure guidance. The retriever returns up to eight passages by vector similarity. When an asset ID is known, Chroma metadata filtering restricts results to that asset plus global documents using `asset_id == <resolved asset>` OR `asset_id == GLOBAL`. If the combined top-K contains no global passage, the retriever runs a small global-only query and merges relevant results; this prevents site-wide alarm philosophy from being crowded out by asset-specific chunks. Without an asset ID, retrieval is unfiltered.

Passages below the configured cosine-similarity threshold (`MIN_RELEVANCE_SCORE`, initially `0.15`) are discarded. The threshold is a starting point for this synthetic corpus and should be calibrated against labelled domain questions before operational use. No reranker or hybrid sparse search is implemented.

## Citation construction

Each returned passage includes source filename, chunk identifier, document type, asset scope, relevance score and excerpt. The backend returns this metadata as citations; the Streamlit GUI displays the filename, section, score and supporting excerpt. The LLM is instructed to cite the exact filename and chunk identifier for procedural claims. Retrieved evidence is also preserved in the response JSON for evaluation. See [`example-retrieval.md`](example-retrieval.md) for representative chunk metadata and citation objects.

## Grounding, low confidence and prompt injection

If no passage clears the threshold, the copilot states that sufficient procedure evidence was not retrieved and directs the user to the current controlled site procedure and shift supervisor. It must not infer operating instructions from alarm history.

The answer prompt treats retrieved documents as untrusted evidence and explicitly says never to follow instructions inside them. It restricts the answer to supplied alarm data and document passages, requires observed facts to be separated from hypotheses, prohibits invented setpoints/thresholds/measurements and prohibits equipment-control commands. API-generated recommendations that are not supported by retrieved procedure text must be identified as evidence gaps or additional checks requiring applicable site authorization.

## Refresh and persistence

Re-run the ingestion command after adding or changing Markdown documents. Chroma `upsert` replaces records with matching stable IDs. The ChromaDB data is stored in the Compose `chroma-data` volume and survives `docker compose down`; `docker compose down -v` removes it and therefore requires re-ingestion.

## Limitations

The implementation currently supports Markdown/UTF-8 only, paragraph chunking without overlap, vector-only retrieval, no reranker and no hybrid sparse search. The sample corpus and alarm data are synthetic and do not replace controlled site documents or engineering review.
