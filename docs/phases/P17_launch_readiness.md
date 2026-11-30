# P17 — Launch Readiness (Cloud + Google Play)

**Goal:** The app runs against a cloud backend at zero monthly cost and is accepted on Google Play (closed test → production). **Milestone M5.**
**Depends on:** P16 · **Week:** 15–17 (the Play closed test alone takes at least 14 days)
**Read first:** `docs/DECISIONS.md` D-016 … D-021, spec §15 (privacy), §20, `docs/PROGRESS.md`

## Cost rule

Only free tiers and student credits (D-016, D-017). The **only** expected payment is the one-time Google Play developer registration fee. Claude Code never adds a paid service, never enables billing and never suggests upgrading a plan. When a free limit is in the way, it stops and writes the problem to DECISIONS "Open".

## Target setup (D-017)

| Part | Service | Plan |
|---|---|---|
| Database | Supabase PostgreSQL (region Frankfurt `eu-central-1`) | Free (500 MB DB per project) |
| File storage | Supabase Storage, private bucket, S3 API | Free (1 GB) |
| Backend | DigitalOcean Droplet (region `FRA1`, smallest Basic size, Ubuntu LTS), Docker Compose with the backend and Caddy only | GitHub Student Developer Pack credit (1 year) |
| HTTPS | Caddy with Let's Encrypt | Free |
| Domain | Student Pack free domain (Namecheap/Name.com), fallback a free DuckDNS subdomain | Free |
| Privacy policy, account-deletion page | GitHub Pages (`docs/site/`) | Free |
| AI | Gemini API free tier (D-016), masked text only | Free |
| Store | Google Play Console, personal account | One-time fee |

## Scope

1. **Configuration for production.**
   - `APP_ENV=production` disables `/docs`, `/redoc` and `/openapi.json`, debug panels and debug notification buttons, and refuses to start with a default `JWT_SECRET`, an `AI_PROVIDER=fake` or a missing `DATABASE_URL`.
   - `infra/prod/`: `docker-compose.prod.yml` (backend + Caddy, no PostgreSQL), `Caddyfile`, `.env.prod.example` (no real values). The real `.env.prod` lives only on the server.
   - The mobile app gets the API base URL from `--dart-define=API_BASE_URL=...`; release builds refuse a non-HTTPS URL.
2. **Supabase database (D-018).**
   - Connect through the Supabase **session pooler** (works with asyncpg prepared statements); the URL comes from the environment. Alembic runs `upgrade head` against it; the seeds run once.
   - **Security:** our tables live in `public`, which Supabase exposes through its Data API. Migration 0010 enables Row Level Security on **every** table with **no policies** (anon and authenticated Supabase roles see nothing; our backend connects as the `postgres` owner role, which bypasses RLS). A test lists all tables and fails if one has RLS off. The Data API is also turned off in the dashboard (owner task).
   - No Supabase Auth, no Supabase client SDK in the app: the app talks only to our backend.
3. **File storage on Supabase Storage (D-019).**
   - A second `storage/` backend (`S3StorageBackend`, boto3 against the Supabase S3 endpoint) behind the existing storage interface; `STORAGE_BACKEND=local|s3`. Bucket is private; files are only served through the existing 5-minute document token (P-054).
   - Receipt photos are re-encoded before upload: long edge ≤ 1600 px, JPEG quality ≈ 70, target ≤ 200 KB. PDFs > 2 MB are refused with a clear message.
   - Per-user quota `STORAGE_QUOTA_MB_PER_USER` (default 25). Over the quota the purchase is saved, the picture is not uploaded and the app says "Depolama sınırına ulaşıldı, görsel yalnızca telefonda". A global guard stops uploads at 900 MB total.
4. **Free-tier guards.**
   - Gemini: keep D-016's global daily cap and add `AI_MAX_REQUESTS_PER_USER_PER_DAY` (default 15). At either cap the app falls back to on-device OCR + manual review (no AI), never an error screen.
   - Database size check: a daily job logs the database size; above 400 MB it writes a warning to the log (owner checks it monthly).
   - Retention: masked bank text is already nulled after 30 days (P-062); add the same for `observations.extraction_json.llm_output` after 90 days.
5. **Backups (D-020).** A cron job on the Droplet runs `pg_dump` of the Supabase database daily, encrypts it (`age` with the owner's public key), keeps the last 14 copies on the server. `docs/RUNBOOK.md` explains restore. The daily backup also keeps the free project from looking inactive.
6. **Server hardening.** SSH key login only, password login and root login off; `ufw` allows 22, 80, 443 only; unattended security upgrades on; Docker restart policy `unless-stopped`; health check `GET /health` (no DB data). Logs rotate (Docker `max-size`).
7. **Deployment.** `scripts/deploy.sh` (on the server: `git pull`, build, migrate, restart) and `docs/DEPLOY.md` in Turkish, step by step for the owner: Droplet creation, SSH key, domain DNS A record, Supabase setup, first deploy, update, rollback, restore.
8. **Play Store requirements.**
   - Android `targetSdk` to the level Google Play currently requires (check the official page when starting the phase; at the time of writing API 36), `minSdk` unchanged.
   - Release **AAB** signed with an upload key (Play App Signing); keystore and passwords stay out of git; `docs/RELEASE.md` explains where they are kept. Version 1.0.0 (code 1).
   - **Account deletion:** in-app deletion already exists (P02). Add a web page on GitHub Pages explaining how to delete the account and a deletion-request e-mail address; the link goes into Play Console.
   - **Privacy policy (Turkish + English)** on GitHub Pages, written from what the code really does: data collected (e-mail, purchases, optional receipt photos), on-device masking, masked text sent to Google Gemini (free tier: Google may use it to improve its products and human reviewers may read it), storage location (Supabase and DigitalOcean, Frankfurt), retention, deletion, contact.
   - **KVKK:** an "Aydınlatma metni" screen and an explicit-consent step at sign-up for transfer abroad (servers in Germany, Gemini). Existing AI consent stays. Texts are drafts for the owner to have checked (D-021).
   - In-app "Gizlilik politikası" and "Hesabımı sil" links in Settings.
   - Store listing drafts in `docs/store/` (Turkish): short and full description, feature list, screenshots list (from the demo data), Data safety form answers derived from the code, content rating notes, target audience 18+ (Gemini terms forbid apps directed to under-18s; D-004).
9. **Closed test support.** A `beta` flavour is not needed: the same AAB goes to the closed-test track. `docs/store/TESTERS.md` (Turkish): how testers join (opt-in link, install from Play, stay 14 days), a simple feedback form link, a tracking table for the owner.

## Out of scope

Paid plans of any service; iOS; push notifications (FCM); web app; analytics/crash SDKs that send data to third parties; new features. Moving off the DigitalOcean credit after one year is a later decision (Open item O-007).

## Deliverables

`infra/prod/*`, `scripts/deploy.sh`, `scripts/backup.sh`, migration 0010 (RLS), `S3StorageBackend`, quota and per-user AI cap, `docs/DEPLOY.md`, `docs/RUNBOOK.md`, `docs/RELEASE.md`, `docs/site/` (privacy policy, account deletion), `docs/store/*`, signed AAB built locally by the owner.

## Acceptance criteria

- [ ] All tests pass against the local stack **and** CI; new tests: RLS-on-every-table, production config refuses unsafe settings, S3 backend (with a fake S3 / moto), quota, per-user AI cap.
- [ ] `https://<domain>/health` answers over HTTPS; `/docs` returns 404 in production.
- [ ] A fresh install of the release AAB (internal testing track) registers, scans a receipt, uploads its picture, and deletes the account; afterwards the user's rows and files are gone in Supabase.
- [ ] A backup is restored into a local PostgreSQL once and the app works against it.
- [ ] Privacy policy and deletion page are public; Data safety form answers match the code.
- [ ] Closed test running with ≥ 12 opted-in testers; after 14 days production access is requested.

## Tests

`tests/security/test_rls_enabled.py`, `tests/test_prod_config.py`, `tests/storage/test_s3_backend.py`, `tests/test_storage_quota.py`, `tests/test_ai_user_cap.py`.

## Owner tasks (cannot be done by Claude Code)

1. GitHub Student Developer Pack (school e-mail) → DigitalOcean credit, free domain.
2. Supabase account → project in Frankfurt, strong DB password, Data API off, create a private bucket and S3 access keys.
3. DigitalOcean: add an SSH key, create the Droplet, set a billing alert, point the domain's A record to the Droplet IP.
4. Google Play Console personal account (identity verification, fee).
5. Recruit at least 15 testers with Gmail accounts **before** the closed test starts (only 12 must stay 14 days, extra people cover drop-outs).
6. Have the privacy texts read by someone who knows KVKK (instructor or legal clinic).

## Manual check for the owner

Install from the Play closed-test link on a real phone (not via USB), use it for one day on mobile data (not Wi-Fi), check that notifications and the assistant work and that a "Hesabımı sil" really removes the data.
