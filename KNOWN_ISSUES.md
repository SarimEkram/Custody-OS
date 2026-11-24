# Known issues after the hackathon (written 2026-11-23)

The hackathon is over and the shared resources are being torn down. This lists what works, what probably doesn't, and how to bring it back.

## What changed

| Resource | Status | Notes |
|---|---|---|
| **MongoDB Atlas M10** (`cluster0.fmdhjr`) | Deleted 2026-11-24 5 PM ET | Migrated to a free **M0** cluster (`custody.kmwcqqh`). A backup of the old data is in `backups/` (git-ignored). |
| **Groq API key** | **Rejected (verified)** | Groq returns `401 Invalid API Key`. Probably revoked or tied to a hackathon account. |
| **ElevenLabs API key** | **Probably revoked (not verified)** | Not tested since the hackathon ended. Voice features may fail the same way. |
| **Voyage / Atlas AI model key** | Works on M0 (checked 2026-11-23) | `db.check_cluster` passed Voyage embeddings and Automated Embedding. It may be revoked later. |

## What still works (no external keys needed)

- Atlas data layer: collections, validators, indexes, vector indexes, change streams, transactions, TTL, GridFS.
- The five lab services, the scanner, and the policy gate and ledger in the agent.
- The dashboard, reading through the agent API.
- Offline scenarios without a key: see "Run locally without Groq" below. (Beat 1 works with `DEMO_SCRIPTED=1`; see that section.)
- Mock dashboard backend: `node mock-data/server.mjs` (no database, no keys).
- Tests: 422 pass, 1 expected failure (see below).

## What does NOT work, and why

- **Typed requests in live mode** (`POST /transfers` returns **500**): the request parser calls Groq. Traceback ends in `LLMError: LLM returned 401: Invalid API Key`.
- **The agent loop in live mode**: planning and tool use run through the same Groq client (`agent/llm.py`).
- **Audit queries that use the model** (`/audit/query`): may fall back to canned answers or fail.
- **Voice input** (speech-to-text) and **spoken read-backs** (text-to-speech): need a valid `ELEVENLABS_API_KEY`. The typed fallback still works once the LLM works.
- **Database-level ledger immutability**: M0 has no custom roles, so `agent_svc`, `scanner_svc` and `admin_svc` share one login. The app-level rules still hold (only `agent/ledger.py` inserts into `ledger`; only the scanner service writes `custody_events`). The 5 role checks in `db/CLUSTER_CHECK.md` and `test_agent_db_user_cannot_rewrite_its_decisions` fail by design on M0.

## How to bring it back

1. **Groq**: create a free key at https://console.groq.com/keys and set `GROQ_API_KEY` in `.env`. (Or run beat 1 offline with `reset_demo.ps1 -Scripted`; see below.)
2. **ElevenLabs**: create a key at https://elevenlabs.io and set `ELEVENLABS_API_KEY`. Without it, use typed requests.
3. **Restart** the services so they pick up `.env`:
   `powershell -ExecutionPolicy Bypass -File scripts/reset_demo.ps1` (this also reseeds and wipes demo data).
4. **Custom roles**: need a paid cluster (M10 or higher). Recreate them with the steps in `db/roles.md`.

## Run locally without Groq (offline scenarios)

Three options, all verified on 2026-11-23. None needs Groq, ElevenLabs or Atlas except where noted.

**A. Scenario tests (best proof the logic works).** Real lab services, scanner, verifier, loop and intake; only the model
(scripted), speech-to-text (fake) and, for some tests, the gate are stand-ins.
```powershell
.venv\Scripts\python.exe -m pytest -q tests/test_beats.py tests/test_scripted.py tests/test_loop.py   # 17 pass, ~2 s
.venv\Scripts\python.exe -m pytest -q -m "not integration"                                           # all unit tests, no database
.venv\Scripts\python.exe -m pytest -q                                                                # everything incl. Atlas (needs .env)
```
`test_beats.py` covers beat 1 (spoken request ends `received`, every step verified by a scan) and beat 2 (blocked until a
supervisor approves, then resumes where it stopped).

**B. Mock backend with the dashboard (visual walkthrough; no database, no keys).** Everything is simulated, so don't present
it as the real system.
```powershell
node mock-data/server.mjs                 # fake agent API on http://localhost:8000 (stop the real agent first: same port)
cd dashboard; npm install; npm run dev    # http://localhost:5173
```
Beats 1 to 4 can be rehearsed: typed or fake-voice requests, read-back confirm, approval as `user:mokafor`, revoke
mid-transfer, auditor queries. Details in `mock-data/README.md`. Set `MOCK_SPEED=2` to run faster.

**C. Real stack with a scripted model (works for beat 1 only).** `DEMO_SCRIPTED=1` replays `demo/script.json` (now committed)
and parses requests with a regex parser, so the gate, lab services, scanner, ledger and Atlas are all real.
```powershell
powershell -ExecutionPolicy Bypass -File scripts/reset_demo.ps1 -Scripted
```
Then submit "Move TS-1042 from Freezer B to Sequencing Station 3 for 2 PM." as `user:jlee` and confirm the read-back.
Verified 2026-11-24: ends `received`, every step has a decision and a scan-confirmed verification. Limits: it replays one
run, and it is bound to transfer id `TR-0003` (the first transfer after a reset), because the gate rejects calls whose
`transfer_id` doesn't match. Full steps and limits are in the README, "Option C".

## Gotchas

- Free M0 clusters pause after about 60 days of inactivity and have 512 MB of storage.
- Hosted free-tier services and the deployed dashboard keep their own env vars. Update `MONGODB_URI_*` there too, and keep Atlas Network Access open for their IPs.
- `.env` and `atlas-credentials.env` hold secrets. Never commit them.
