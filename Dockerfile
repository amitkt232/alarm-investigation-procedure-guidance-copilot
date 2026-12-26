FROM python:3.11-slim

WORKDIR /app

# Keep NumPy on the 1.x ABI and use CPU-only PyTorch.
# Transformers 5.27.x requires PyTorch 2.6 or newer.
RUN pip install --no-cache-dir "numpy==1.26.4"
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch==2.6.0"

COPY pyproject.toml ./
COPY apps ./apps
COPY connectors ./connectors
COPY mcp-servers ./mcp-servers
COPY rag ./rag
COPY scripts ./scripts

RUN pip install --no-cache-dir .

ENV PYTHONPATH=/app
