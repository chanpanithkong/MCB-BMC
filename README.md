# Money Changer Business Licensing System (MBL)

Implementation of **MBL SRS**, phase 1: staff access, administrative geography, Access migration, oversight and retention,
jurisdiction policies, languages and formats, privacy, enterprise operations. **No licence can be issued yet**: applicants, intake,
review and letters are phases 2 and 3. Built from the SRS with the `srs-app-builder` skill; see
`docs/TRACEABILITY.md` for the requirement → code → test map and `docs/BUILD_PLAN.md` for delivery phases.

## Architecture
- **Frontend (`frontend/`)**: Next.js App Router, TypeScript, Tailwind CSS, Lucide icons, English and Khmer, further languages as locale packs, also from right to left.
- **Backend (`backend/`)**: FastAPI, async SQLAlchemy 2.0, Pydantic v2, Argon2id, authenticator app and single sign-on, sessions, rights per role and record type. `services/engine.py` turns the definitions in `resources/` into endpoints; after a change run `python -m app.export_resources`, which writes the definitions for the screens, PDF (fpdf2) & Excel (openpyxl) exports.
- **Database**: PostgreSQL 16 in Docker/production, with row-level security: the `prepare` container makes the tables as the owner, and the application runs as a role that sees one authority and cannot change a recorded event; SQLite for zero-config local development and tests.
- **Storage & edge**: MinIO (S3-compatible) object storage with local-disk fallback, Nginx reverse proxy with https and rate limits. Nginx is the only entrance; no other container is open to the network.
- **Staff alerts**: Telegram, webhook, SMS and email, set up in Settings > Messaging.

## Quick start (Docker Compose)
```powershell
powershell -ExecutionPolicy Bypass -File ops\setup.ps1
docker compose exec backend python -m app.set_password admin
```

The first command makes random secrets (`.env`), an https certificate and starts everything. It prints the addresses. Run it
again when the address of the computer changes. The second one sets the password of the first administrator.

- **On this computer:** http, on the printed port (8080 if it is free).
- **On other devices:** https only. Open `/certificate.crt` there once and install it as a trusted certificate authority.
- **Linux or macOS:** copy `.env.example` to `.env`, fill in the secrets, make the certificate with
  `docker compose run --rm --no-deps -v ./nginx/certs:/certs backend python -m app.make_certificate /certs <address>`, then
  `docker compose up -d --build`.

### After the first sign-in
- Every member of staff connects an authenticator app. Approvals and exports ask for a fresh code.
- Keep a copy of `.env` **apart from the backups**. Without `DATA_ENCRYPTION_KEY` the staged Access rows and the authenticator keys in a backup cannot be read.
- Old Access database: set `ACCESS_IMPORT_ENABLED=true` in `.env`, run `docker compose up -d`, upload a copy of the file in Batches, and switch it off when the migration is signed.
- Set `SERVICE_REGION` and `DATA_REGIONS` in `.env` when service sites and residency rules are in use.

### Backups
The `pg_backup` container saves the database and the stored files every 10 minutes, keeps them for 14 days, copies them to
`BACKUP_FOLDER` (`backups/`, best on another disk) and practises a restore every day. When this fails, the staff get an alert.

```powershell
powershell -ExecutionPolicy Bypass -File ops\restore.ps1          # choose a backup from a list
powershell -ExecutionPolicy Bypass -File ops\restore.ps1 -Undo    # go back to the data from before the restore
```

## Local development
### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# ALLOW_DEMO_LOGINS=true in backend/.env lets the demo accounts below sign in
uvicorn app.main:app --reload --port 8000
pytest            # foundation + SRS acceptance tests, on SQLite
# on PostgreSQL: prepare an empty database with app.prepare_db, then set TEST_DATABASE_URL and TABLES_READY=true
```

### Frontend
```bash
cd frontend
npm install
npm run dev          # http://localhost:3000 (proxies /api/v1 to the backend on :8000)
```

## Demo accounts
Published passwords: they work only with `ALLOW_DEMO_LOGINS=true`, for testing. The sign-in page lists them then.
Sample records are loaded with them on a new database. All accounts are in `backend/app/services/seed_users.py`, for example
`administrator`, `registrar`, `policy`, `language`, `privacy`, `operations`, `migration`, `auditor`.
<!-- __SEED_ACCOUNTS__ -->
