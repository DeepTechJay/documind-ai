# ---------------------------------------------------------------
# Dockerfile = a recipe for a "box" (container) that has everything DocuMind needs:
# Linux + Python + packages + our code. Same box on every computer and on the cloud.
#
# Build & run (easiest):   docker compose up --build
# ---------------------------------------------------------------

# 1. Start from a small official Linux image that already has Python 3.12
FROM python:3.12-slim

# 2. Settings: print logs immediately, don't keep pip's download cache (smaller image),
#    and keep downloaded Hugging Face models inside the app folder
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface

# 3. Small Linux libraries that OCR (OpenCV) and torch need
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 4. Install the CPU-only version of torch FIRST (~200 MB instead of ~2 GB with GPU code).
#    We have no GPU on free servers, so the GPU version would be wasted space.
RUN pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu

# 5. Install the other packages. (Copied before the code so Docker can reuse this
#    slow step when only our code changes.)
COPY requirements.txt .
RUN pip install -r requirements.txt

# 6. Copy our code, and run as a normal user (safer; Hugging Face Spaces requires user 1000)
COPY . .
RUN useradd -m -u 1000 user && mkdir -p storage .cache && chown -R user /app
USER user

# 7. Download the two small local models now, so the app starts fast later
#    (names come from app/config.py, the same place the app reads them from)
RUN python -c "from sentence_transformers import SentenceTransformer, CrossEncoder; \
from app.config import settings; \
SentenceTransformer(settings.embedding_model); CrossEncoder(settings.reranker_model)"

# 8. The web UI port (7860 = the port Hugging Face Spaces expects)
EXPOSE 7860 8000
CMD ["sh", "scripts/start.sh"]
