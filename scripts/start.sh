#!/bin/sh
# ---------------------------------------------------------------
# start.sh — what the Docker container runs when it starts.
#   1. the FastAPI backend on port 8000 (in the background: '&')
#   2. optional: load the 9 sample documents (if LOAD_SAMPLES=true)
#   3. the Streamlit web UI on port $PORT (default 7860) — the page you open
# ---------------------------------------------------------------
set -e

uvicorn app.api.main:app --host 0.0.0.0 --port 8000 &

if [ "$LOAD_SAMPLES" = "true" ]; then
  # In the background, so the UI opens immediately. Safe to repeat: already-loaded files are skipped.
  (sleep 5 && python -m scripts.load_samples && python -m scripts.load_samples --approve \
    || echo "Sample loading failed (maybe LLM rate limits). Upload files in the UI instead.") &
fi

exec streamlit run ui/app.py --server.port "${PORT:-7860}" --server.address 0.0.0.0 --server.headless true
