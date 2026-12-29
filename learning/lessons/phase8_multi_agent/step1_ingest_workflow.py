"""
STEP 1 — Watch DocuMind's Workflow 1 (document processing) run, node by node.

Run:   python -m learning.lessons.phase8_multi_agent.step1_ingest_workflow
(It will ask you to approve a big invoice: type y or n.)

This is the REAL app code: app/agents/ingest_graph.py
    load -> classify -> extract -> (big invoice? -> human_review ⏸️) -> save -> index

We stream the graph (stream_mode="updates") so you can SEE each node finish.
At the end the demo document is deleted, so your database stays clean.
"""

import shutil
import uuid

from langgraph.types import Command

from app.agents.ingest_graph import get_ingest_graph
from app.config import DATA_DIR, UPLOAD_DIR
from app.database import Document, SessionLocal, init_db
from app.services import delete_document

init_db()
graph = get_ingest_graph()
print("The workflow (paste at https://mermaid.live to see it):")
print(graph.get_graph().draw_mermaid())

# Prepare a document the same way the API does: save the file + create a database row
source = DATA_DIR / "samples" / "invoice_xyz_logistics.pdf"  # INR 1,85,000 -> will need approval
path = UPLOAD_DIR / f"demo_{uuid.uuid4().hex[:6]}_{source.name}"
shutil.copy(source, path)
with SessionLocal() as db:
    doc = Document(filename=source.name, status="processing")
    db.add(doc)
    db.commit()
    doc_id = doc.id

config = {"configurable": {"thread_id": f"ingest-{doc_id}"}}


def show(events) -> None:
    for event in events:
        for node, update in event.items():
            if node == "__interrupt__":
                print(f"\n⏸️  PAUSED for a human: {update[0].value['question']}")
                print(f"    extracted data: {update[0].value['extracted']}")
            else:
                short = {k: (v if len(str(v)) < 80 else str(v)[:77] + "...") for k, v in (update or {}).items()}
                print(f"✔ {node:13} -> {short}")


print(f"\n=== Processing {source.name} (document id {doc_id}) ===")
try:
    show(graph.stream({"document_id": doc_id, "file_path": str(path), "filename": source.name}, config,
                      stream_mode="updates"))

    if graph.get_state(config).next:  # the graph is waiting at human_review
        answer = input("\nApprove this invoice? (y/n): ").strip().lower()
        show(graph.stream(Command(resume={"approved": answer in ("y", "yes")}), config, stream_mode="updates"))

    with SessionLocal() as db:
        print(f"\nFinal status in the database: {db.get(Document, doc_id).status}")
finally:  # always clean up, even if a free-tier model limit stopped the workflow halfway
    delete_document(doc_id)
    path.unlink(missing_ok=True)
    print("(demo document deleted)")
