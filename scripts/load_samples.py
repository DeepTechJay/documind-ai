"""
load_samples.py — upload all 9 sample documents into DocuMind (a quick demo setup).

Run:   python -m scripts.load_samples

What you'll see:
    - 8 documents become "ready"
    - the XYZ Logistics invoice (INR 1,85,000) is "pending_approval" -> Workflow 1 PAUSED
      for a human. Approve it in the web UI (Documents tab) or with:
          python -m scripts.load_samples --approve
"""

import sys

from app.config import DATA_DIR
from app.database import Document, SessionLocal, init_db
from app.documents import SUPPORTED_TYPES
from app.services import delete_document, review_document, upload_document

sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    init_db()

    if "--approve" in sys.argv:
        with SessionLocal() as db:
            pending = db.query(Document).filter(Document.status == "pending_approval").all()
        for doc in pending:
            print(f"✅ Approving {doc.filename} ->", review_document(doc.id, approved=True)["status"])
        if not pending:
            print("Nothing is waiting for approval.")
        return

    with SessionLocal() as db:
        docs = db.query(Document).all()
    # Documents that FAILED before (e.g. a free-tier rate limit) are removed and tried again.
    for d in docs:
        if d.status == "failed":
            print(f"🔁 {d.filename} failed last time -> trying again")
            delete_document(d.id)
    existing = {d.filename for d in docs if d.status != "failed"}

    for path in sorted((DATA_DIR / "samples").iterdir()):
        if path.suffix.lower() not in SUPPORTED_TYPES:  # e.g. the hidden .DS_Store file macOS creates
            continue
        if path.name in existing:
            print(f"⏭️  {path.name} already loaded")
            continue
        result = upload_document(path.name, path.read_bytes())
        icon = {"ready": "✅", "pending_approval": "⏸️ "}.get(result["status"], "❌")
        print(f"{icon} {path.name:32} -> {result['status']}", result.get("error", ""))

    print("\nDone! Start the app and open the Documents tab to see them.")


if __name__ == "__main__":
    main()
