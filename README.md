# ReceiptBox AI

An Android app that remembers what you bought: receipts, bank screenshots, installments, warranties and return deadlines, with an AI assistant on top. The app is in Turkish; code and documents are in English.

- **Reads** receipts, e-invoices (PDF and QR code) and bank screenshots. The text is read and personal data is hidden **on the phone**; a bank screenshot never leaves it.
- **Joins** the receipt, the bank row and the installments of one purchase, so it is counted once.
- **Reminds** you before a return period or a warranty ends, and shows what is due this month.
- **Answers** questions such as "Bu ay teknolojiye ne kadar harcadım?". The numbers come from the database, never from the language model.

**Stack:** Flutter (Android only) · FastAPI · PostgreSQL 16 · Docker Compose · Gemini (free tier).
This is a single-semester senior design project. What is done and what is open: [`docs/PROGRESS.md`](docs/PROGRESS.md).

| You want to | Read |
|---|---|
| understand how it works | [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) |
| run it | sections 1 to 3 below |
| put it on a phone | section 3.5 |
| show it (7 minutes, Turkish) | [`docs/DEMO.md`](docs/DEMO.md) |
| try every feature by hand | [`docs/MANUAL_TESTS.md`](docs/MANUAL_TESTS.md) |
| see the measurements | [`docs/report_assets/`](docs/report_assets/README.md), [`ai/experiments/`](ai/experiments/README.md) |

## Project map

| Path | What it is |
|---|---|
| `mobile/` | The Flutter app (Android only) |
| `backend/` | The FastAPI server (`app/` code, `tests/`, `migrations/` for the database) |
| `infra/` | `docker-compose.yml` starts PostgreSQL and the backend; `build_release.ps1` builds the signed app |
| `ai/` | AI experiments and datasets. `ai/datasets/` is git-ignored: never commit real receipts |
| `docs/` | Architecture, specification, phase plans, decisions, progress log, demo |
| `CLAUDE.md` | Rules for Claude Code, which writes the code |
| `.claude/skills/receiptbox-scope/` | The "scope guard" skill: what is in and out of scope |

Read these before changing anything:
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · [`CLAUDE.md`](CLAUDE.md) · [`.claude/skills/receiptbox-scope/SKILL.md`](.claude/skills/receiptbox-scope/SKILL.md) · [`docs/PROGRESS.md`](docs/PROGRESS.md) · [`docs/spec/00_PROJECT_SPEC.md`](docs/spec/00_PROJECT_SPEC.md) · [`docs/phases/`](docs/phases/) · [`docs/DECISIONS.md`](docs/DECISIONS.md)

---

## 1. Install the tools (Windows 11, one time)

Open **PowerShell** for the commands below. After installing a tool, **close and reopen PowerShell** (and VS Code) so it finds the new program.

### 1.1 Git

```powershell
winget install --id Git.Git -e
git --version
```

### 1.2 Docker Desktop (with WSL 2)

1. Turn on virtualization in your PC's BIOS if it is off (most PCs have it on).
2. Install Docker Desktop from <https://www.docker.com/products/docker-desktop/>. Keep **"Use WSL 2 instead of Hyper-V"** ticked.
3. If Windows asks you to install or update WSL, run in an **administrator** PowerShell: `wsl --install`, then restart the PC.
4. Start **Docker Desktop** and wait until the whale icon says **Engine running**.
5. Check: `docker --version` and `docker info` (no error).

### 1.3 uv (Python package manager) and Python 3.12

```powershell
winget install --id astral-sh.uv -e
uv --version
uv python install 3.12
```

You do not need to install Python separately: `uv` downloads Python 3.12 for the backend by itself.

### 1.4 Flutter SDK

```powershell
git clone https://github.com/flutter/flutter.git -b stable C:\src\flutter
```

Then add `C:\src\flutter\bin` to your PATH: **Start menu → "Edit environment variables for your account" → Path → Edit → New**, paste `C:\src\flutter\bin`, OK. Reopen PowerShell and check:

```powershell
flutter --version
```

### 1.5 Android Studio, SDK and emulator

```powershell
winget install --id Google.AndroidStudio -e
```

1. Open **Android Studio** once. In the setup wizard choose **Standard**, accept the licenses (every license on the left), and wait for the downloads to finish.
2. Open **More Actions → SDK Manager → SDK Tools** tab. Tick **Android SDK Command-line Tools (latest)** and click **Apply**.
3. Open **More Actions → Virtual Device Manager**. A device such as *Medium Phone* or a *Pixel* should be listed. If not, click **Create Device** and pick any recent phone with a Google Play system image.
4. Accept the Android licenses (type `y` to each question):
   ```powershell
   flutter doctor --android-licenses
   ```
5. Check everything:
   ```powershell
   flutter doctor
   ```
   The **Android toolchain** line must have a green check. Warnings about *Visual Studio* or *Chrome* can be ignored: this project is Android only.

---

## 2. First-time project setup

```powershell
git clone https://github.com/ebrusenaozsogutt/receiptbox-ai.git
cd receiptbox-ai
copy .env.example .env
```

`.env` holds your local settings. It is git-ignored; never commit it. Two lines matter:

- `GEMINI_API_KEY`: a free key from [Google AI Studio](https://aistudio.google.com/apikey). Without it the app works, but receipts and bank screens are not read and the assistant does not answer.
- `JWT_SECRET`: replace the placeholder with a long random value (the command is in the file).

---

## 3. Run it

**Shortcut:** after the first setup, double-click `start_dev.bat` in the project folder. It starts Docker, the backend, an emulator and the app. The steps one by one:

### 3.1 Database + backend (Docker)

```powershell
docker compose -f infra/docker-compose.yml up -d
```

The first time, and after an update, create or update the tables:

```powershell
docker compose -f infra/docker-compose.yml exec backend alembic upgrade head
```

Check it:

```powershell
curl http://localhost:8000/api/v1/health
```

You should see `{"status":"ok","db":"ok"}`. API docs are at <http://localhost:8000/docs>.

Useful Docker commands:

```powershell
docker compose -f infra/docker-compose.yml logs backend      # see backend logs
docker compose -f infra/docker-compose.yml down              # stop everything (data is kept)
docker compose -f infra/docker-compose.yml down -v           # stop and DELETE the database AND the kept files
docker compose -f infra/docker-compose.yml up -d --build     # rebuild after changing backend code
```

**Where the data lives.** Two named Docker volumes: `receiptbox_db_data` (the database) and `receiptbox_receipt_files` (kept receipt photos, invoices and warranty documents: the backend's `STORAGE_ROOT`, `/app/storage` in the container). Both survive `down` and `up -d --build`; only `down -v` (or `docker volume rm`) deletes them.

**Back up the files and the database together** (a document row in the database points to its file). The backup folder holds your private receipts: keep it outside the repository and never commit it. With Docker running, from the repository root in PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\receiptbox-backup"
docker compose -f infra/docker-compose.yml run --rm --no-deps -v "$HOME\receiptbox-backup:/backup" backend tar czf /backup/receipt_files.tar.gz -C /app/storage .
docker compose -f infra/docker-compose.yml exec -T db pg_dump -U receiptbox -Fc -f /tmp/receiptbox.dump receiptbox
docker compose -f infra/docker-compose.yml cp db:/tmp/receiptbox.dump "$HOME\receiptbox-backup\receiptbox.dump"
```

(The dump is written inside the container and copied out: PowerShell's `>` would change the bytes of a binary dump. The backend's own image does the copying, so nothing new is downloaded.)

**Restore** (into the same volumes; this replaces what is there):

```powershell
docker compose -f infra/docker-compose.yml stop backend
docker compose -f infra/docker-compose.yml run --rm --no-deps --user root -v "$HOME\receiptbox-backup:/backup" backend sh -c "tar xzf /backup/receipt_files.tar.gz -C /app/storage && chown -R appuser /app/storage"
docker compose -f infra/docker-compose.yml cp "$HOME\receiptbox-backup\receiptbox.dump" db:/tmp/receiptbox.dump
docker compose -f infra/docker-compose.yml exec -T db pg_restore -U receiptbox -d receiptbox --clean --if-exists /tmp/receiptbox.dump
docker compose -f infra/docker-compose.yml up -d backend
```

> **Port 5433, not 5432.** The Docker database is reachable from your PC at `localhost:5433`, so it never clashes with a PostgreSQL that is already installed on Windows.

### 3.2 Backend on your PC (for development and tests)

Use this instead of the Docker `backend` while you work on backend code. Start only the database:

```powershell
docker compose -f infra/docker-compose.yml up -d db
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

Backend checks:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest -q          # needs the db container running
```

### 3.2.1 Database tables (migrations)

The tables are created by Alembic migrations (`backend/migrations/versions/`). With the database container running:

```powershell
cd backend
uv run alembic upgrade head      # creates all tables and loads the seed data
uv run alembic current           # shows the current version; "(head)" means up to date
```

Or from inside the Docker backend container: `docker compose -f infra/docker-compose.yml exec backend alembic upgrade head`.

`uv run alembic downgrade base` removes every table again (and **all data** in them). The tests do this to the separate `receiptbox_test` database by themselves; you never need it for `receiptbox`.

**Look at the tables yourself:** install [DBeaver](https://dbeaver.io/download/) (Community), create a **PostgreSQL** connection with host `127.0.0.1`, port `5433`, database `receiptbox`, user `receiptbox`, password `receiptbox`, then open `receiptbox → Schemas → public → Tables`. Compare them with section 6 of `docs/spec/00_PROJECT_SPEC.md`. Handy queries:

```sql
SELECT key, label_tr, sort_order FROM categories ORDER BY sort_order;
SELECT count(*) FROM merchants;                      -- 223 at first, more as new shops are saved
SELECT a.alias_normalized, m.canonical_name
  FROM merchant_aliases a JOIN merchants m ON m.id = a.merchant_id
 WHERE a.alias_normalized = 'MIGROS TICARET AS';     -- Migros
```

### 3.3 The Android app

1. Start an emulator: Android Studio → **Virtual Device Manager → ▶**, or `flutter emulators --launch <emulator_id>`. Wait until you see the Android home screen.
2. Make sure the backend is running (step 3.1).
3. In another PowerShell:
   ```powershell
   cd mobile
   flutter pub get
   dart run build_runner build
   flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
   ```

The first build takes several minutes (Gradle downloads things).

`10.0.2.2` is the emulator's special address for "the PC it runs on".

On the first launch: the consent screen, then **Hesap oluştur**, then **Ana Sayfa**. To fill an account with made-up data see [`docs/DEMO.md`](docs/DEMO.md), section 1. What to try next, step by step: [`docs/MANUAL_TESTS.md`](docs/MANUAL_TESTS.md).

Mobile checks:

```powershell
flutter analyze
flutter test
```

**Design:** all colors, font sizes, spacing, radii and component sizes live only in `mobile/lib/core/theme/` (values from the Figma file, see `docs/design/DESIGN_TRACK.md`). A test (`mobile/test/theme_tokens_guard_test.dart`) fails if a hard-coded value is written anywhere else.

`dart run build_runner build` generates the `*.g.dart` files (Riverpod providers). They are git-ignored, so run it after cloning and after changing a provider.

### 3.4 Your real phone over USB

1. On the phone: **Settings → About phone →** tap **Build number** 7 times, then **Settings → Developer options → USB debugging: on**.
2. Plug in the cable and accept the "Allow USB debugging" prompt. Check: `adb devices` should list your phone as `device`. (`adb` is in `%LOCALAPPDATA%\Android\Sdk\platform-tools`.)
3. Let the phone reach the backend on your PC through the cable:
   ```powershell
   adb reverse tcp:8000 tcp:8000
   ```
4. Run with a different address:
   ```powershell
   flutter run --dart-define=API_BASE_URL=http://localhost:8000
   ```

### 3.5 The release APK (signed, version 1.0.0)

The app for the demo: no debug banner, faster, signed with your own key. Run everything from the project folder.

1. Build it:
   ```powershell
   powershell -ExecutionPolicy Bypass -File infra/build_release.ps1
   ```
   **The first run asks for a password you choose**, twice (8 characters or more, no spaces, no Turkish letters), and makes the signing key. The result is `mobile/build/ReceiptBox-1.0.0.apk`.
2. **Back up the key now:** copy the folder `%USERPROFILE%\receiptbox-keys` to another place (a USB stick) and write the password down. Android accepts an update only when it has the same signature; without the key you would have to uninstall the app first. Key and password never go into git or a chat. `mobile/android/key.properties` holds the password for the next builds and is git-ignored.
3. If the phone has the app from `flutter run`, uninstall it first (its signature is different). Your data is on the server; you only log in again.
4. Plug in the phone (3.4) and install:
   ```powershell
   & "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" install -r mobile/build/ReceiptBox-1.0.0.apk
   ```
5. Connect it to the server on your PC (again each time the cable was out):
   ```powershell
   & "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" reverse tcp:8000 tcp:8000
   ```

The server address is built into the APK; the default is this cable connection. For a demo without a cable see [`docs/DEMO.md`](docs/DEMO.md), section 5. Plain `http://` to any other address is refused, because the password and the token would be readable on the network.

Without `key.properties`, `flutter build apk --release` still works but signs with the debug key and says so.

---

## 4. Troubleshooting

| Problem | Fix |
|---|---|
| `flutter`, `uv` or `docker` "is not recognized" | Close and reopen PowerShell / VS Code. Then check your PATH (see 1.4). |
| `docker ... failed to connect to the docker API` | Docker Desktop is not running. Start it and wait for **Engine running**. |
| `port is already allocated` on 8000 | Something else uses port 8000. Stop it, or change the port mapping in `infra/docker-compose.yml`. |
| `pytest` cannot connect to the database | Start it: `docker compose -f infra/docker-compose.yml up -d db`. Tests use `127.0.0.1:5433`. |
| Database connections are slow (about 2 seconds each) | Use `127.0.0.1` instead of `localhost` in the database URLs (some Windows PCs try IPv6 first). The defaults already do. |
| App shows "Sunucu: bağlantı yok" | Is the backend running? Open <http://localhost:8000/api/v1/health> in your PC browser. On a real phone use `adb reverse` (3.4). |
| `INSTALL_FAILED_UPDATE_INCOMPATIBLE` | The installed app has another signature (debug or another key). Uninstall it, then install again (3.5). |
| Emulator is very slow or does not start | Run `emulator -accel-check` from `%LOCALAPPDATA%\Android\Sdk\emulator`. Make sure virtualization is on in BIOS and "Windows Hypervisor Platform" is enabled in Windows Features. |
| `flutter doctor` complains about Android licenses | `flutter doctor --android-licenses` |

---

## 5. Secrets and private data

- `.env` is never committed. `.env.example` lists every setting with placeholder values only.
- `ai/datasets/` and `backend/storage/` are git-ignored. **Never commit real receipts, real bank screenshots or personal data.**
- Docker Compose uses an obviously fake development JWT secret (`infra/dev-defaults.env`). Put your own in `.env` for anything beyond local development.

## 6. Continuous integration

`.github/workflows/ci.yml` runs on every push to `main` and on pull requests:

- **backend:** `uv sync`, `ruff check`, `ruff format --check`, `pytest` (with a PostgreSQL service)
- **mobile:** `flutter pub get`, `build_runner`, `flutter analyze`, `flutter test`

## 7. Commit messages

`P07: add receipt review confirm endpoint` (phase number first). See [`CLAUDE.md`](CLAUDE.md) for the full conventions.
