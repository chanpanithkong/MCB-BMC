# Money Changer Business Licensing System (MBL)

Implementation of **MBL SRS**, all four phases: staff access, administrative geography, Access migration, oversight and retention,
jurisdiction policies, languages and formats, privacy, enterprise operations, applicant register, business premises,
application intake, case review, licence letters, annual renewal, document production and monthly reporting. Built from the SRS with the `srs-app-builder` skill; see
`docs/TRACEABILITY.md` for the requirement → code → test map and `docs/BUILD_PLAN.md` for delivery phases.

## Architecture
- **Frontend (`frontend/`)**: Next.js App Router, TypeScript, Tailwind CSS, Lucide icons, English and Khmer, further languages as locale packs, also from right to left.
- **Backend (`backend/`)**: FastAPI, async SQLAlchemy 2.0, Pydantic v2, Argon2id, authenticator app and single sign-on, sessions, rights per role and record type. `services/engine.py` turns the definitions in `resources/` into endpoints; after a change run `python -m app.export_resources`, which writes the definitions for the screens, PDF (fpdf2) & Excel (openpyxl) exports.
- **Database**: PostgreSQL 16 in Docker/production, with row-level security: the `prepare` container makes the tables as the owner, and the application runs as a role that sees one authority and cannot change a recorded event; SQLite for zero-config local development and tests.
- **Storage & edge**: MinIO (S3-compatible) object storage with local-disk fallback, Nginx reverse proxy with https and rate limits. Nginx is the only entrance; no other container is open to the network.
- **Malware scanner**: ClamAV looks at every file that is handed in. It needs about 1.5 GB of memory and internet access for its daily updates. Until it answers (some minutes after the first start) files wait and nobody can accept or open them.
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
- Keep files of the office in `data/`: git ignores this folder, because they hold personal data.
- Old Access database: set `ACCESS_IMPORT_ENABLED=true` in `.env`, run `docker compose up -d`, upload a copy of the file in Batches, and switch it off when the migration is signed.
- Set `SERVICE_REGION` and `DATA_REGIONS` in `.env` when service sites and residency rules are in use. As soon as a service site is registered, no letter can be issued without `SERVICE_REGION`. The sample records of a test system have one, so set `SERVICE_REGION=KH-PNH` there.

### Before the first application
1. Operation years: make the year with its first and last day for applications, then **Open**.
2. Requirements: make the items for new applications and for renewals (a renewal needs `PRIOR_LETTER`), then **Publish** each list.
3. Then: applicant, company, store, application, evidence, **Submit**. The panel of each record has buttons for the next one.

### From the application to the letter
1. Intake binds the licence class of the case (Case policies, **Bind**).
2. An approver makes the number series of the year with the last number of the paper register, then **Approve and open**.
3. A reviewer **claims** the case in Assignments, raises findings or not, writes a recommendation and **forwards** it.
4. An approver who took no part before **decides** it in Decisions, then **issues** the letter in Letters.
5. Renewal: make the Renewal record with the old letter number and **Find the old letter**, check owner, year and changes in its panel, then submit the application.

### Before the first print
1. The language lead makes a proof of each template in every official language (Template reviews, **Make the proof**) with the longest name and address that occur.
2. The registrar reads the proof on paper, **signs** it, and **publishes** the template in Templates. Letters, renewal letters, request forms and acknowledgements have their own templates.

### From the letter to paper
1. Certificate: choose the letter, **Make the PDF** and check the marked preview.
2. Print job: **Release for printing**, open the original and print it at 100%. It opens for 15 minutes.
3. Lost or damaged: a Reprint with a reason gives a copy marked COPY.
4. Payment receipts stay off until finance approves them. Then set `COLLECTIONS_ENABLED=true` in `.env` and run `docker compose up -d`.

### Closing a month
1. Periods: make the month, **Fill in now** to look at it, and **Close the month** after its last day.
2. Report runs: **Freeze** a report, then make an Export (PDF, Excel or CSV). The file can be fetched for 15 minutes.

### Update from an earlier phase
Make a backup, copy the new files over the old ones and run `ops\setup.ps1` again. It adds the new tables and columns; records stay.

### Backups
The `pg_backup` container saves the database and the stored files every 10 minutes, keeps one of each day for 35 days and one of each month for 12 months, copies them to
`BACKUP_FOLDER` (`backups/`, best on another disk) and practises a restore every day. When this fails, the staff get an alert.

Every file is encrypted (AES-256, GnuPG) with `BACKUP_KEY` from `.env`. **Without this key no backup can be restored.** `ops\setup.ps1` makes the key;
copy `.env` right after that to a safe place that is not on this computer and not with the backups. Plain backups from an earlier version are encrypted by themselves.

- **New computer:** put the saved `.env` into the project folder and the backup files into `BACKUP_FOLDER`, run `ops\setup.ps1`, then `ops\restore.ps1`.
- **Change the key:** move the value of `BACKUP_KEY` to `BACKUP_PREVIOUS_KEY`, empty `BACKUP_KEY`, run `ops\setup.ps1` and save `.env` again. The earlier key opens the older files; keep it for 12 months.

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
Sample records are loaded with them on a new database. Two licence years of made-up history and work for every desk (192 letters, 129 applicants) come with

```powershell
docker compose exec backend python -m app.services.demo_year --load
```

Only chosen licence years, with shops in one province (here branch code 21, Banteay Meanchey), next to real records. The present year stops before the month of the first real letter:

```powershell
docker compose exec backend python -m app.services.demo_year --history 2024 2025 --province 21 --load
```

Without `--load` it only shows what it would add. The first command runs once per database, the second once for each year; import an Access file first, then the shops get villages of that file.
Made-up people have telephone numbers that begin with `000`. All accounts are in `backend/app/services/seed_users.py`, for example
`administrator`, `registrar`, `intake`, `reviewer`, `policy`, `language`, `privacy`, `operations`, `migration`, `auditor`.
<!-- __SEED_ACCOUNTS__ -->
