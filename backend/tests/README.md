# FASME backend tests

Fast tests that need **no** Chroma, SpiceDB, embedding model or LLM. Those are replaced by
in-memory fakes in `tests/fakes.py`, so the suite never touches the shared Oracle server.

## Run
```
cd backend
pip install -r requirements.txt -r requirements-dev.txt
pytest                 # everything
pytest -rx             # also list the known defects (xfail) with their reasons
pytest -k policy       # one area
pytest --runxfail      # show the real failure behind every known defect
```
`tests/results.csv` is rewritten on every run (test, requirement IDs, outcome) for your traceability table.

## Reading the result
| Outcome | Meaning |
|---|---|
| passed | requirement behaves as specified |
| xfailed | **known defect** (DEF-n in the reason). Expected to fail today |
| XPASS(strict) = FAILED | a defect was fixed: delete its `xfail` marker and keep the test as a regression test |
| failed | a new regression |
| skipped | optional provider package not installed |

## Files
| File | Covers |
|---|---|
| test_document_loader / test_chunker / test_ingestion_indexer | FR-14, FR-15, FR-16, Ingest-1A/1B, document update, UC-8 |
| test_policy_filter / test_access_guard / test_access_guard_writer | FR-11, FR-12, FR-13, FR-19, FR-20 |
| test_vector_search / test_chunk_fetcher / test_retrieval_pipeline | FR-5, FR-7, FR-13, Chat-1B, Perm-1A/1B |
| test_documents_api / test_permissions_api / test_chat_api | HTTP contract, rejection paths, rollback |
| test_auth / test_app_wiring / test_config / test_response_provider | FR-1, FR-2/3, FR-17, FR-18, NFR-3, Sec-4A |

Tag each test with `@pytest.mark.req("FR-x", "Case-ID")` so it appears in results.csv.

## Integration tests with real SpiceDB (optional)
`tests/integration/` checks your real permission schema (dept AND project AND clearance, hierarchy, revoke).
They are skipped by default. Run them only against the LOCAL throwaway container, never the Oracle server
(they apply the schema, which replaces the whole schema):
```
docker compose -f docs/spicedb/docker-compose.yml up -d
FASME_SPICEDB_INTEGRATION=1 pytest tests/integration -v     # takes about 1 minute (waits for SpiceDB revisions)
```
Their xfail markers are non-strict: an XPASS means the suspected defect did not reproduce.

## Known defects (xfail)
DEF-1 no real authentication · DEF-2 no admin role checks · DEF-3 document list ignores permissions ·
DEF-4 no structured sources in chat response · DEF-5 citation leaks server temp path ·
DEF-6 whitespace-only doc_id / role ids accepted · DEF-7 default config points at a public IP ·
DEF-8 no revoke endpoint · DEF-9 chat and permissions routers not registered in main.py ·
DEF-10 no ingest-status or user-management endpoints · DEF-11 no tenant concept · DEF-12 clearance hierarchy written backwards · DEF-13 top_k setting/argument ignored

## If collection fails with "Test tried to reach a remote host"
Some module imports `core.clients`, which connects at import time. The suite blocks non-local
connections on purpose. Start local SpiceDB/Chroma (see docs/spicedb) and keep
`CHAT_SPICEDB_ADDRESS` / `CHAT_CHROMA_IP` pointing at localhost (conftest sets these by default).
