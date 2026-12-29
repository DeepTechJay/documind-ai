"""
STEP 3 — Use DocuMind's REAL API from Python (like a frontend developer would).

Run (the API must be running in another terminal:  uvicorn app.api.main:app):
    python -m learning.lessons.phase9_backend.step3_api_client

This shows the full flow of an API client:
    1. log in -> get a JWT token
    2. send the token with every request (Authorization: Bearer <token>)
    3. upload a document, list documents, ask questions (with memory via thread_id)
"""

import httpx

from app.config import DATA_DIR, settings

API = settings.api_url

try:
    httpx.get(f"{API}/health", timeout=5)
except httpx.ConnectError:
    raise SystemExit(f"API not running at {API}. Start it first:  uvicorn app.api.main:app")

# 1. Log in (form data, as the OAuth2 standard requires)
r = httpx.post(f"{API}/auth/token", data={"username": settings.demo_username, "password": settings.demo_password})
token = r.json()["access_token"]
print("1. Got a JWT token:", token[:40], "...")
print("   (paste it at https://jwt.io to see what's inside: username + expiry, signed)")

headers = {"Authorization": f"Bearer {token}"}

# What happens WITHOUT the token?
print("\n2. Without token ->", httpx.get(f"{API}/documents").status_code, "(401 = not logged in)")

# 3. Upload a document (multipart file upload)
sample = DATA_DIR / "samples" / "policy_leave.pdf"
r = httpx.post(f"{API}/documents", headers=headers, files={"file": (sample.name, sample.read_bytes())}, timeout=180)
r.raise_for_status()
print("\n3. Upload ->", r.status_code, r.json())
new_id = r.json()["document_id"]

try:
    # 4. List documents
    docs = httpx.get(f"{API}/documents", headers=headers).json()
    print(f"\n4. {len(docs)} documents in DocuMind:", [d["filename"] for d in docs][:5], "...")

    # 5. Chat — the same thread_id keeps the conversation going (memory)
    thread = None
    for question in ["How many sick leave days do employees get?", "And how many annual leave days?"]:
        r = httpx.post(f"{API}/chat", headers=headers, json={"message": question, "thread_id": thread}, timeout=180)
        if r.status_code != 200:  # e.g. 503 = every free model is busy right now
            print(f"\n🙋 {question}\n⚠️  {r.status_code}: {r.json().get('detail')}")
            continue
        data = r.json()
        thread = data["thread_id"]
        print(f"\n🙋 {question}\n🤖 [{data['agent']}] {data['answer']}")
finally:
    # 6. Clean up the uploaded copy (always, even if something above failed)
    httpx.delete(f"{API}/documents/{new_id}", headers=headers)
    print(f"\n6. Deleted document {new_id}")
