"""Seed a synthetic SME corpus.  Usage: python loadtest/seed.py [documents] [chunks_per_doc]

Each user belongs to one of 5 departments, so may view about a fifth of the documents.
"""
import random
import sys

from common import DEPARTMENTS, PASSWORD, USERS

from authzed.api.v1 import WriteSchemaRequest
from langchain_core.documents import Document

from core.config import settings

# Refuses to write anywhere but the throwaway stack from env.sh.
assert settings.spicedb_address == "localhost:50061", "source loadtest/env.sh first"
assert (settings.chroma_ip, settings.chroma_port) == ("localhost", 8199)

from core import clients
from modules.auth.user_store import UserExistsError, UserStore
from modules.permissions.access_guard_writer import AccessGuardWriter
from modules.permissions.apply_schema import SCHEMA

TOPICS = ["annual leave", "expense claims", "invoice approval", "delivery schedule",
          "laptop requests", "sales targets", "overtime pay", "supplier contracts",
          "password policy", "travel booking", "stock count", "customer refunds"]


def main(n_docs: int = 500, per_doc: int = 10) -> None:
    rng = random.Random(1)
    spice, writer = clients.spice_client, AccessGuardWriter()
    spice.WriteSchema(WriteSchemaRequest(schema=SCHEMA.strip()))

    store = UserStore(settings.auth_db_path)
    members = []
    for i, user in enumerate(USERS):
        try:
            store.create_user(user, PASSWORD)
        except UserExistsError:
            pass
        members += [{"role_id": DEPARTMENTS[i % 5], "user_id": user},
                    {"role_id": "all-staff", "user_id": user}]
    writer.write_role_members(members, spice)
    writer.write_clearance_members(
        [{"clearance_id": "internal", "user_id": u} for u in USERS], spice
    )

    chunks, access = [], []
    for d in range(n_docs):
        doc_id, dept = f"doc-{d}", DEPARTMENTS[d % 5]
        access.append({"document_id": doc_id, "viewer_dept_role_id": dept,
                       "viewer_project_role_id": "all-staff", "required_clearance_id": "internal"})
        for c in range(per_doc):
            topic = rng.choice(TOPICS)
            text = (f"{dept} handbook {d}, section {c}. The rule for {topic} is that staff "
                    f"must file request {rng.randint(100, 999)} within {rng.randint(1, 30)} days.")
            chunks.append(Document(page_content=text, metadata={
                "doc_id": doc_id, "chunk_id": f"{doc_id}_chunk_{c}",
                "source_name": f"{doc_id}.txt"}))
    for start in range(0, len(access), 200):  # SpiceDB caps updates per write
        writer.write_document_access(access[start:start + 200], spice)
    for start in range(0, len(chunks), 200):
        clients.vector_store.add_documents(chunks[start:start + 200])
        print(f"\r{min(start + 200, len(chunks))}/{len(chunks)} chunks", end="", flush=True)
    print()


if __name__ == "__main__":
    main(*map(int, sys.argv[1:3]))
