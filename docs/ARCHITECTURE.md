# Architecture

How ReceiptBox AI is built, described from the code (version 1.0.0, December 2026). The requirements are in [`spec/00_PROJECT_SPEC.md`](spec/00_PROJECT_SPEC.md), the reasons behind choices in [`DECISIONS.md`](DECISIONS.md), the measurements in [`report_assets/`](report_assets/README.md). Where this document and the specification differ, see section 10.

## 1. The system in one picture

```mermaid
flowchart TB
    subgraph phone["Android phone (Flutter)"]
        input["Camera, gallery, share"] --> pipe["Capture pipeline<br/>resize, QR, OCR (ML Kit)"]
        pipe --> mask["PII masker"]
        mask --> review["Review screens"]
        ui["Home, purchases, products,<br/>installments, assistant"]
        notif["Local notifications"]
    end
    subgraph server["One FastAPI process"]
        api["api/ (routers)"] --> services["services/ (logic)"]
        services --> pure["matching/, qr/, reminders/<br/>(deterministic rules)"]
        services --> repos["repositories/ (SQL per user)"]
        services --> ai["ai/ (provider interface,<br/>validation, assistant tools)"]
    end
    mask -- "masked text, cleaned QR fields" --> api
    review -- "confirmed fields, kept receipt photo" --> api
    ui <-- "JSON, JWT" --> api
    api -- "upcoming reminders" --> notif
    repos --> db[("PostgreSQL 16")]
    services --> files[("Private files<br/>STORAGE_ROOT")]
    ai -- "masked text, tool results" --> gemini["Gemini API<br/>(free tier)"]
```

## 2. Six principles

1. **SQL and Python calculate, the language model reads and phrases.** The model copies text out of a receipt and chooses which query answers a question. It never produces a total, a difference or a deadline.
2. **The phone is the privacy boundary.** OCR runs on the phone and personal data is masked there. A bank screenshot never leaves the phone.
3. **Observations are evidence, transactions are the truth.** A receipt and a bank row of one purchase are two observations of one transaction. Merges are logged and can be undone.
4. **The user has the last word.** Nothing read by the model becomes a purchase before the user saves it. Unknown dates stay empty.
5. **The AI provider can be replaced.** The Gemini SDK is imported in one file, `backend/app/ai/providers/gemini.py`; a test enforces it.
6. **Small on purpose.** One server process and one database: no queue, no Redis, no server push.

## 3. Reading a receipt

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant P as Phone
    participant S as Backend
    participant G as Gemini
    U->>P: photo or PDF
    P->>P: resize, find a GİB QR, OCR, mask
    P->>S: POST /extract/receipt (masked text)
    S->>S: consent, rate limit, daily limit
    S->>G: masked text, prompt receipt_extract.v5
    G-->>S: fields as plain text
    S->>S: parse, check against the text, rate confidence
    S->>S: suggest shop and category
    S-->>P: observation PENDING_REVIEW
    U->>P: corrects and saves
    P->>S: POST /observations/{id}/confirm
    S->>S: matching engine
    S-->>P: new, merged, or "same purchase?"
    P->>S: POST /documents (photo, if the user keeps photos)
```

| Step | Where | What matters |
|---|---|---|
| Capture | `mobile/lib/features/capture/data/capture_pipeline.dart` | First two pages of a PDF; temporary files are deleted, also after an error |
| Masking | `mobile/lib/core/privacy/pii_masker.dart` | Names after a keyword, e-mail, IBAN, card, T.C. identity number, phone; balance lines as a whole. Check digits decide, one OCR error is tolerated |
| Extraction | `backend/app/services/extraction_service.py` | The model returns strings only (`RawReceiptExtraction`) |
| Validation | `backend/app/ai/validation.py` | All parsing happens here. Values are checked against the masked text and against each other; each field gets HIGH, MEDIUM or LOW, and uncertain ones are marked **KONTROL ET** |
| Shop | `backend/app/matching/merchant_normalizer.py` | The user's own aliases, then global aliases, then fuzzy matching |
| Category | `backend/app/services/categorization_service.py` | The user's rule, then the shop's default, then the model (one of 13 keys), then OTHER |

**e-Invoice with a QR code** (`/extract/einvoice-qr`): total, date and invoice number come from the QR without any AI. The phone removes the buyer's identity number first. With AI consent the model adds only shop name and items; it never overrides the QR.

**Bank screenshot** (`/extract/bank-screenshot`, `services/bank_service.py`): one observation per row. The server resolves dates ("Dün", "12 Kas"), drops balance and loyalty lines, refuses current-account screens, and marks a row seen before as DUPLICATE through a fingerprint.

**When reading fails**, the app offers another try or manual entry; the photo is not lost.

## 4. Matching: one purchase, several records

```mermaid
flowchart TD
    new["Confirmed observation"] --> seq{"Has a k/n<br/>installment marker?"}
    seq -- yes --> inst["Installment matcher:<br/>attach to one payment of a plan"]
    seq -- no --> cand["Candidates of the same user:<br/>within 3 days and 2 % of the amount,<br/>no record of this source yet"]
    cand --> score["Score 0 to 100"]
    score --> strong{"Candidates<br/>from 70 up?"}
    strong -- none --> create["New purchase"]
    strong -- "exactly one, from 95" --> merge["Merge, with undo"]
    strong -- otherwise --> ask["Ask the user;<br/>no purchase is made meanwhile"]
```

- **Score** (`matching/features.py`): amount 50, date 20, shop 20, time 10. A feature that is unknown is left out and the rest is scaled to 100.
- **Decision** (`matching/engine.py`): the thresholds are settings (`MATCH_AUTO`, `MATCH_SUGGEST`). These modules are pure functions without a database, so they are easy to test and to evaluate.
- **Merge** (`services/match_service.py`): when sources disagree, e-invoice QR wins over receipt, receipt over bank row, bank row over manual entry. Every candidate from 50 points up is stored in `match_decisions` with its features; a snapshot lets **Ayır** restore two purchases.
- **Installments** (`matching/installment_matcher.py`, `services/installment_service.py`): an installment purchase is one spending in its purchase month, plus N monthly payments that are never added to spending. A row `3/6` without a known purchase creates an *estimated* purchase, which its receipt completes later.
- **Refunds** (`matching/refund_matcher.py`): only ever suggested; they reduce the month of the original purchase.

## 5. The assistant

```mermaid
sequenceDiagram
    autonumber
    participant P as Phone
    participant S as Backend
    participant G as Gemini
    participant D as PostgreSQL
    P->>S: POST /assistant/chat (question)
    S->>G: rules, today's date, last 6 turns, 8 tool descriptions
    loop at most 4 tool calls
        G->>S: tool name and arguments
        S->>S: validate the arguments
        S->>D: query, always for the signed-in user
        D-->>S: rows
        S-->>G: amounts already formatted as text
    end
    G-->>S: answer in Turkish
    S->>S: is every number in the tool results?
    S-->>P: answer and buttons
```

- **Tools** (`backend/app/ai/tools/`): `query_transactions`, `aggregate_spending`, `compare_periods`, `search_products`, `get_product_details`, `get_upcoming_deadlines`, `get_installment_schedule`, `find_documents`. They call the same services as the app's screens, so both show the same numbers.
- **`user_id` is never a tool argument.** The server takes it from the token; unknown arguments are refused.
- **Number check** (`ai/answer_check.py`): a number that is not in the tool results, the question or today's date is sent back once for correction. If it is still there, a template answer is built from the last tool result.
- **"Geçen ay"** (`ai/tools/periods.py`): a call for the same month of another year is refused with the right dates, and the model calls again.
- **Buttons** are made from the tool results, not by the model.
- Text from receipts returns to the model labelled as data, and the prompt tells it never to follow instructions found there. Even if it did, the tools can only read this user's records.

## 6. Numbers, deadlines, reminders

- **Spending** is computed in `services/analytics.py`: purchases by purchase date, minus refunds. Deleted purchases and installment payments are not in it. **Payments due** is a separate view, by due month.
- **Money** is an integer number of kuruş in the code, the API and the database. The spec's extraction format uses exact decimals; `float` is never used for money.
- **Products**: from 1.000 TL in technology, home and clothing the app offers to track a product. The two-year warranty and the 14-day return window (online purchases) are suggestions that show their source.
- **Reminders** (`reminders/scheduler.py`): the server computes them, the phone schedules them as local notifications. After every change the app fetches the list and replaces what is scheduled, so nothing appears twice.
- **Business time zone**: Europe/Istanbul.

## 7. Data model

Twenty-one tables; the main ones:

```mermaid
erDiagram
    users ||--o{ observations : owns
    users ||--o{ transactions : owns
    transactions |o--o{ observations : "is proven by"
    observations ||--o{ receipt_items : has
    observations ||--o{ match_decisions : "is judged in"
    transactions ||--o| installment_plans : "may have"
    installment_plans ||--|{ installment_payments : has
    installment_payments |o--o| observations : "is proven by"
    transactions |o--o{ transactions : "is refunded by"
    transactions |o--o{ products : "is tracked as"
    products ||--o| warranties : has
    products ||--o| return_windows : has
    transactions |o--o{ documents : has
    products |o--o{ documents : has
```

| Group | Tables |
|---|---|
| Account | `users`, `refresh_tokens` |
| Purchases | `transactions`, `observations`, `receipt_items`, `match_decisions` |
| Installments | `installment_plans`, `installment_payments` |
| Products | `products`, `warranties`, `return_windows`, `documents`, `product_suggestion_dismissals` |
| Planning | `budgets`, `reminders` |
| Reference data | `categories`, `merchants`, `merchant_aliases`, `user_category_rules` |
| AI | `assistant_turns`, `ai_daily_requests` |

The schema is created by the Alembic migrations in `backend/migrations/versions/`.

## 8. Privacy and security

**What leaves the phone**

| Data | Our backend | Gemini |
|---|---|---|
| Bank screenshot (image) | never | never |
| Receipt photo or PDF | only if "Fiş görsellerini sakla" is on | never |
| Text before masking | never | never |
| Masked text | yes | only with AI consent |
| Assistant question and tool results (shops, amounts, dates) | yes | only with AI consent |
| Category totals, for the comment on the Analiz screen | computed there | only with AI consent |

Gemini's free tier may use what it receives to improve Google's products. That is why masking is mandatory and why consent is separate and can be withdrawn in the settings.

| Protection | How |
|---|---|
| Passwords | Argon2id |
| Sessions | Access token for 15 minutes; refresh token for 30 days, usable once and stored only as a hash. Reuse ends the session |
| User isolation | Every query filters by `user_id` (`repositories/base.py` makes it a required parameter); another user's record answers 404. A test tries every route in the OpenAPI document as another user |
| Files | JPEG, PNG or PDF up to 10 MB, recognised by content; random names; opened only with a token for one document, valid for 5 minutes |
| Limits | 5 logins, 20 extractions and 20 assistant questions per minute; a daily cap on Gemini requests, counted in the database |
| Logs | JSON with a fixed list of allowed fields: no text, e-mail, token, amount or query string. A test checks the log of a real server |
| Retention | Masked text is removed from records older than 30 days, when the server starts. Deleting the account deletes its data and files |
| Network | The server listens on this PC only. Release builds accept `https`, `localhost` (USB cable) or the PC's own hotspot |

**Known limit:** a name without a keyword in front of it ("Kasiyer: …") is not recognised by the masker (experiment E4).

## 9. Where to find things

```
backend/app/
  api/            routers: input, permissions, response; no logic
  services/       business rules; services commit, repositories never do
  repositories/   SQL, always for one user
  matching/       shop names, scoring, merge, installment and refund rules
  ai/             provider interface, prompts (versioned files), validation, assistant tools
  qr/ reminders/ storage/ security/   one concern each
  models/ schemas/                    database tables / API shapes
  core/           settings, database, errors, logging, money
mobile/lib/
  app.dart        all routes (go_router) and the sign-in redirect
  core/           network, OCR, masking, theme, shared widgets
  features/<x>/   data (API, providers), domain (models, rules), presentation (screens)
ai/experiments/   E1 to E4, their cache and results; not part of the app
infra/            Docker Compose, release build script
```

**State in the app** is kept by Riverpod providers. Every successful write raises one signal that the reminders listen to. An expired access token is renewed by a single interceptor, at most one refresh at a time.

**Errors**: services raise domain exceptions, one handler returns `{"error": {"code", "message"}}`, and the app has a Turkish message for every code; a test compares the two lists.

**Tests**: `pytest` against a real PostgreSQL with `FakeProvider` (never a real model), Flutter unit and widget tests, and emulator tests for real OCR. CI runs everything except the emulator tests.

## 10. Where reality differs from a textbook or the specification

- The aggregate SQL is in `services/analytics.py`, not in a repository, so that all numbers come from one place.
- `ai/tools/` calls services, and services call `ai/`. The two packages depend on each other on purpose: the assistant must use the same numbers as the screens.
- The rate limits and the cache of the comparison comment are kept in memory: they reset on restart and assume one server process. The daily Gemini limit is in the database and survives a restart.
- `extract_receipt` returns plain strings instead of the spec's typed result; `ai/validation.py` makes the typed result.
- For the demo the phone uses a USB cable instead of a shared Wi-Fi (DECISIONS P-137).
- Publishing (a hosted server with HTTPS, cloud storage) is planned separately (DECISIONS D-017 to D-021) and is not part of this version.
