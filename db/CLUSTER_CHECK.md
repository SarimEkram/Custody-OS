# Cluster check

> **Migrated 2026-11-23 to a free M0 cluster** (`custody.kmwcqqh`, MongoDB 8.0) because the hackathon M10 was deleted.
> M0 has no custom DB roles, so `agent_svc`, `scanner_svc` and `admin_svc` share one login: layer 2 (database-level ledger
> immutability and scanner-only writes to `custody_events`) is NOT enforced. Layer 1 (only `agent/ledger.py` -> `append()` ->
> `insert_one`; scanner service is the only code writing `custody_events`) still applies. Expected failures: the 5 role checks
> in this file and `test_agent_db_user_cannot_rewrite_its_decisions`. Everything else passes (422 tests).
> The M10 results are in git history.


Run 2026-11-24 04:35 UTC by `python -m db.check_cluster`. 14/19 passed.

| Check | Result | Detail |
|---|---|---|
| connect admin_svc | PASS |  |
| connect agent_svc | PASS |  |
| connect scanner_svc | PASS |  |
| server version / replica set | PASS | 8.0.39-patch-a3d00565977 / atlas-m847mt-shard-0 |
| validator accepts valid ledger entry | PASS |  |
| validator rejects entry w/o on_behalf_of | PASS | code 121 DocumentValidationFailure |
| agent cannot update ledger | FAIL | expect 13 Unauthorized |
| agent cannot delete ledger | FAIL |  |
| agent cannot write custody_events | FAIL |  |
| agent cannot edit grants | FAIL |  |
| scanner cannot write ledger | FAIL |  |
| change stream insert + update | PASS | got ['insert', 'update'] |
| transaction commit (2 collections) | PASS |  |
| transaction abort leaves no writes | PASS |  |
| Voyage embeddings (ai.mongodb.com) | PASS | voyage-3.5, 1024 dims |
| GridFS voice_audio upload/download (agent_svc) | PASS | 1500 bytes |
| vector search index + $vectorSearch | PASS | 3 results, index ready in 29s |
| TTL index deletes expired doc | PASS | deleted after 30s |
| automated embedding text query | PASS | top hit _id=1 (expected 1) |
