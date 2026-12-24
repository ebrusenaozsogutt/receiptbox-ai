# Progress

Update after every phase. Newest entry on top of the log.

## Status board

| Phase | Title | Status | Date done |
|---|---|---|---|
| P00 | Repository bootstrap & tooling | ✅ Done | 2026-11-16 |
| P01 | Backend data model & migrations | ✅ Done | 2026-11-16 |
| P02 | Backend authentication | ✅ Done | 2026-11-16 |
| P03 | Mobile app shell & auth | ✅ Done | 2026-11-16 |
| P04 | On-device capture: OCR, QR, PII masking, share | ✅ Done | 2026-11-19 |
| P05 | AI provider layer & receipt extraction | ✅ Done | 2026-11-19 |
| P06 | e-Invoice QR, merchant normalisation, categorisation | ✅ Done | 2026-11-19 |
| P07 | Receipt review flow, manual entry, documents | ✅ Done | 2026-11-19 |
| P08 | Bank screenshot import | ✅ Done | 2026-11-22 |
| P09 | Matching engine 1:1 | ✅ Done | 2026-11-23 |
| P10 | Installments 1:N | ✅ Done | 2026-11-23 |
| P11 | Dashboard, analytics, budgets | ✅ Done | 2026-11-25 |
| P12 | Products, warranties, returns, refunds | ✅ Done | 2026-11-25 |
| P13 | Reminders & local notifications | ✅ Done | 2026-11-26 |
| P14 | AI assistant | ✅ Done | 2026-11-26 |
| P15 | Evaluation harness & experiments | 🟨 E2 (synthetic), E3, E4 done; E1 done (105/105); E3 rerun for assistant.v2 done (84/88); all criteria met; open: the owner's E1 error notes, S5 decision | |
| P16 | Hardening, security tests, demo | 🟨 Masker (D-022, D-023), security, error handling, demo data and script, release build done; architecture document and README done; D-024 and D-025 coded, D-024 measured, D-026 coded; open: the phone, E3 for assistant.v3 | |

Legend: ⬜ not started · 🟨 in progress · ✅ done · ⛔ blocked

## Log

<!--
### YYYY-MM-DD — P0X <title>
- Done:
- Tests added:
- Manual test steps for the owner:
- Known gaps / follow-ups:
-->

### 2026-12-24 — E3 for assistant.v3, day 2
- 43 of 88 questions answered so far, 42 correct (E04 wrong as in v1 and v2: right amount, Migros not named).
- 14 questions (A13 - A16, B01, B02, B06 - B12, C01) got no answer: the computer went to sleep during the run and the Wi-Fi dropped. They are not cached and are asked again; they are not counted as wrong answers. Each try used up a request of the day.
- Now the run stops after 3 turns in a row without an answer, a run with failed turns is not "complete" (the report does not use it), and a failed try is not saved as an answer time.
- Next: 45 questions, about 90 requests: 2 more quota days. Keep the computer awake during the run. The installment questions (group G) are among the last.

### 2026-12-23 — installment ends (D-026), assistant.v3
- Done: "X taksitlerim ne zaman bitiyor?" lists every running plan, not only those ending in 30 days; the prompt names the tool (P-140).
- Checks: the new tests failed first, then passed. Backend 1747 tests, run in three parts; the two counts in `test_seed.py` failed in the split run only because `test_migrations.py`, which rebuilds the tables before them, was in another part; run alone they pass. Experiments 55 tests, ruff clean.
- E3 for `assistant.v3` started the same day: 11 of 88 questions, all correct (22 requests left of the day). About 155 requests, 2 more quota days. The installment questions (group G) come on the last day. Until it is complete the report shows v2.

### 2026-12-23 — E3 rerun complete (assistant.v2)
- Result: 84 of 88 correct (95.5 %, CI 90.9 - 98.9); v1 had 85. The year of "geçen ay" is right in 14 of 14 questions (v1: 10 of 14), so D-024 is met; the backend check was never needed. No unsupported number in a final answer.
- Fixed since v1: A02, B02. Worse than v1: F04 (right date, product not named), G06 and G07 ("Koçtaş / Zara taksitleri ne zaman bitiyor?"). E04 as in v1.
- G06 / G07: the model searched products first. In G07 it then asked for installment ends without `days`, got the default 30 days (nothing), called the schedule with a wrong argument and said there is no record, although the plan ends in January 2027. In G06 the turn did not finish and the template listed the purchase. The 30-day default is not new; whether the new prompt text caused the other tool choice cannot be told from one run per version. Proposal: R-005.
- The report shows the v2 run and Tablo E3-4 compares v1 and v2. The first complete v2 run is reported; it was not repeated for a better number.
- Next: the owner decides on R-005 (needs `assistant.v3` and E3 again, about 3 quota days).

### 2026-12-22 — E3 rerun day 2 (assistant.v2)
- 65 of 88 questions asked, 63 correct (96.9 %, CI 92.3 - 100). All 13 "geçen ay" questions so far had the right month and year; the backend check refused nothing. One turn was corrected once by the number check (D10) and then answered right.
- Wrong: E04 gave the right amount without the shop (Migros), as in v1. F04 said the right date (28 Kasım 2026) but did not name the product, which the gold asks for.
- Next: the last 23 questions on the next quota day, then the report with the complete v2 run.

### 2026-12-21 — E1 done; E3 rerun day 1 (assistant.v2)
- Done: E1 on all 105 test receipts (144 labelled in all). S1 / S4: total 32.4 / 95.2 %, category 0 / 92.4 %, date 61.0 / 80.0 %, merchant 16.7 / 46.7 % (n = 30 verified), item F1 0.28 / 0.87 (after P-139). Table and figure in `docs/report_assets/e1_*` (`make_report_assets.py` now makes them). P15 criteria for E1 and the report assets ticked.
- E3 rerun with `assistant.v2`: 31 of 88 questions, all correct. The five "geçen ay" questions got the right month and year on the first call (A02, A08, B02 were wrong in v1); the backend check was not needed once. B04 ended as the template answer, with the right amount: the model did not answer within the 20 s limit. (Corrected 2026-12-23: this line first blamed an invented number, which the run does not show.)
- The report keeps the last complete E3 run (v1) until the rerun is complete.
- Error analysis: 10 E1 errors listed for the owner in `ai/datasets/e1_error_notes.md` (git-ignored: real receipts). Two scoring fixes found on the way (P-139).
- Open: E3 57 questions (about 2 more quota days); the owner's notes in that file; S5 not run (the owner decides).

### 2026-12-20 — E1 day 3
- Done: 95 of 105 test receipts (80 requests, the experiment budget). Interim, S1 / S2 / S3 / S4: total 32.6 / 94.7 / 94.7 / 94.7 %, date 58.9 / 77.9 / 80.0 / 80.0 %, category 0 / 92.6 / 91.6 / 91.6 %, merchant 17.2 / 44.8 / 44.8 / 44.8 %, item F1 0.26 / 0.85 / 0.86 / 0.86. Final numbers and CIs come with the last 10 receipts.
- Next: the last 10 receipts (about 20 requests) on the next quota day, then the E1 report table; the E3 rerun for `assistant.v2` can start the same day.

### 2026-12-17 — P16 assistant: the year of "geçen ay" (D-024), paid installments (D-025)
- Done: `assistant.v2` (P-138). "Geçen ay" with the wrong year is refused by the backend and asked again; the answer to "Kalan taksitlerim?" gets a note naming the payments that are already paid.
- Checks: tests first (red, then green). The check, run over the calls the model really sent for the 88 E3 questions, refuses exactly the 4 wrong years (A02, A08, B02, H04). E3 script tried end to end with a fake model. Backend 1744 tests, experiments 50 tests, ruff clean.
- Not measured yet with the real model: the E3 rerun (about 180 requests, so about 3 days) starts after E1. The E3 data has no paid installment in the current month, so the paid note is tested by unit tests only; look at it in the demo rehearsal.

### 2026-12-17 — P16 architecture document and final README
- Done: `docs/ARCHITECTURE.md` (5 diagrams, written from the code: reading, matching, assistant, data model, privacy, differences from the spec). README shortened to what it is, how to install, run and release; the missing first-run step (`alembic upgrade head`) is in section 3.1. The step-by-step tries of P02 - P14 moved to `docs/MANUAL_TESTS.md` with the same section numbers, outdated lines corrected.
- Checked by a script against the code: tables, relations, tools, routes, thresholds, file paths and links. No code changed.
- Known gaps: the steps in `MANUAL_TESTS.md` were not all walked through again; a clean install on another PC was not tried.

### 2026-12-17 — P16 release build 1.0.0 (P-137)
- Done: name "ReceiptBox", launcher and notification icon from the approved design, signed release build with `infra/build_release.ps1`, README 3.5, an optional demo over the PC's own hotspot (`docs/DEMO.md`, section 5), microphone permission removed.
- Fixed, found by trying the release APK: no receipt or QR code could be read in release builds (R8 removed ML Kit's constructors); the text in the review form's fields stood at the top of its box since P-120. The demo pictures are twice as large, so the "Fotoğraf küçük" hint no longer appears.
- Tests added: 2 in `split_row_test.dart` (red before the fix). Flutter **872**, backend **1722**, all passed.
- Checked on the emulator with a throw-away key and account, both deleted: install, login, Home (26.001,80 TL), notification icon, scheduled reminders, Migros receipt from the gallery read and saved, camera preview, an e-invoice PDF with a QR code shared from the Files app.
- Manual test steps for the owner: README 3.5 (build with your own password, back up the key, uninstall the old app, install, `adb reverse`), then `docs/DEMO.md`.
- Known gaps / follow-ups: not yet on a real phone (so the P16 criterion stays open); a photo taken with the camera was not read in the release build; the hotspot option is not tried; R8 problems do not show in CI, so after a package update try one receipt in the release APK. When another app shares a file without read permission, the app closes (seen only with a test command; normal sharing gives the permission).

### 2026-12-17 — P16 demo data and demo script (P-136)
- Done: `scripts/seed_demo.py` (24 purchases over three months, 3 products, 2 budgets, `--reset`), `scripts/demo_images.py` (bank screen, Migros and MediaMarkt receipts, all made up), `docs/DEMO.md` (Turkish, about 7 minutes, with a fallback path).
- Fixed: an installment marker at the end of one bank row was read as the purchase date of the next row (P-136). Also the red CI of `5bbc001` (`print` in the maintenance command).
- Tests added: `test_seed_demo.py` rewritten (18: the same home screen on the 1st, 21st, 30th and 31st, the live part of the demo, the by-hand fallback, reset, refused accounts), 4 in `test_bank_validation.py`; `mobile/integration_test/demo_images_test.dart` (3, emulator only). Backend **1722**, all passed.
- Checked: the live part against the local server with the real AI on a throw-away account, deleted afterwards (10 AI calls): 3 new purchases, 3/6 joined its plan, the receipt merged, the product was offered, three correct assistant answers. Real ML Kit OCR on the emulator read all three pictures completely.
- Known gaps / follow-ups: not yet rehearsed on a phone (the owner, twice, with a timer); a printed receipt through the camera is not tried; the phone connects over USB until the release build; R-004 proposed.

### 2026-12-17 — P16 robustness: messages, retry, manual entry, leftover files (P-135)
- Done: Turkish messages for 6 codes that had none; "Tekrar oku" on the receipt review; "Elle ekle" on a bank screen that could not be read; "Tekrar dene" in the document viewer (its message was dark text on black); the clean-up command for leftover files (closes the P02 gap).
- Tests: 870 Flutter tests pass (16 new); 2 new backend tests.
- Manual test steps for the owner (new app build needed): turn on flight mode, add a receipt from the gallery: the form opens with "Sunucuya ulaşılamadı" and "Tekrar oku"; turn flight mode off and tap it. Do the same with a bank screenshot: "Tekrar dene" and "Elle ekle".
- Known gaps: if the answer to a manual "Kaydet" is lost on the way, saving again makes a second purchase (the user sees both in the list).

### 2026-12-17 — P16 security pass: isolation, log audit, limits (P-134)
- Done: `backend/tests/security/` (97 tests): all 57 routes as another user and without a token, ids in paths, bodies and queries, lists and sums, writes; log audit with a real uvicorn crash; the 20-per-minute limit on every `/extract/*` route. Sign-in edge cases, file type / size and login limits were already covered.
- Fixed: values of a failed SQL statement could reach the server log (P-134).
- Checked: the log of a full test run (1700 tests, 5041 lines) has no e-mail, token, amount, query string or fixture text.
- Cleaned with the owner's yes: the 6 stored texts of P-133 (backup `receiptbox-20261217-p133.dump`; amounts, dates and statuses unchanged).
- Manual test steps for the owner: none needed; `uv run pytest -q tests/security` shows it.
- Known gaps: none new.

### 2026-12-17 — P16 started: masker tolerates one OCR error, barcodes stay (P-133)
- Done: the owner allowed P16 to start while E1 waits for the daily request limit. D-022 and D-023 in `pii_masker.dart`; E4 measured again, numbers in P-133, `docs/report_assets/e4_*` updated. No model call.
- Tests added: 34 masker cases (made-up or public test numbers).
- Manual test steps for the owner: rebuild the app; a receipt whose phone number was read with a letter O shows [PHONE].
- Known gaps: D-024 ("geçen ay") and its E3 rerun are next, after E1 (shared daily limit).

### 2026-12-17 — E2 on synthetic pairs; E1 day 2 (P-132)
- Done: E2 run on 900 synthetic pairs; table and precision-recall figure in `docs/report_assets/e2_*`, marked as synthetic. Thresholds 95 / 70 kept, reason in P-132. E1: 55 of 105 test receipts done (day 2).
- Tests added: none (report output only); experiments 48 passed.
- Manual test steps for the owner: read `docs/report_assets/e2_matching.md`, including the note under the tables.
- Known gaps: matching is not measured on real data; spec 19 asks for real pairs too, so say this in the report. E1 needs about 2 more days.
- Next: E1 until done, then its report table and the owner's notes on 10 E1 errors; then P15 closes.

### 2026-12-16 — E1 day 1 and two fixes in the harness (P-131)
- Done: E1 on the test part started (S1-S4, within the free daily budget): 23 of 105 receipts so far. Two bugs found and fixed: cached category answers could not be read back (S3 / S4 category was ~0 %), and a request refused by the daily budget was scored as a wrong category.
- Tests added: 2 provider tests (enum answer read back from the cache, old entries still load). Experiments 48 passed, provider tests 42 passed.
- Next: run `uv run python e1_extraction.py --systems S1,S2,S3,S4` once a day until the test part is done; then items and shop names on the owner's 30-receipt sample (P-130), then E2.

### 2026-12-16 — E1 gold for date, total and category from the app's review (P-129)
- Done: `label_receipts.py --accept-confirmed`; the export also writes the receipt status and the app's shop name (used for the merchant-disjoint split). 158 receipts of the owner's test account exported; 144 confirmed ones have gold date, total and category (105 in the test part, 39 in dev).
- Tests added: 2 labelling tests (only confirmed receipts, only the three checked fields, hand labels kept).
- Not gold yet: shop names and items (never corrected in the app, see P-129). The owner checks them on a fixed sample of 30 test receipts with `label_receipts.py --items-sample 30` (P-130).
- Manual test steps for the owner: none needed; the gold files are in `ai/datasets/receipts_real/` (git-ignored).

### 2026-12-15 — A misread TCKN next to its label is masked (P-128)
- Done: `pii_masker.dart` masks the number after a TCKN label also when OCR misread, lost or split a digit. The seller's 10-digit tax number, dates, amounts and barcodes stay.
- Tests added: 27 masker cases with made-up numbers. E4 rerun: TCKN recall 83,7 % -> 100 %, false positives unchanged (0,8 %); `docs/report_assets/e4_*` updated. No model call was made.
- Stored texts: a dry run of the new masker over the 171 stored texts finds 10 observations with a number next to a TCKN label (2 of them the placeholder 11111111111). Cleaned on 2026-12-15 after the owner's yes: only the number in `masked_text` became `[TCKN]` in these 10 rows; amounts, dates, statuses, extraction results and purchases are identical before and after, and a second run finds nothing. Backup taken first: `receiptbox-20261215-p128.dump` (it still holds the old texts).
- Manual test steps for the owner: rebuild the app on the phone, photograph a bill with a TCKN line and look at the masked text: the number shows as [TCKN].
- Known gaps / follow-ups: a misread number without a readable label is not caught; OCR noise in card numbers, IBANs and phones is still D-022 (P16); kept photos still show the number (they stay on the owner's server and are never sent to the model).
- Also seen: uploads on 2026-12-15 from 14:56 failed because the daily cap of 100 free requests was used up (a receipt usually takes 2: reading and category); it resets at 11:00 Turkish time.

### 2026-12-15 — The first installment is due in the purchase month by default (P-127)
- Done: default first installment month = purchase month everywhere a plan is made without bank rows (review, manual entry, "Taksitli yap", slips, API default); "İlk taksit ayı" lists "<month> (alışveriş ayı)" first and selected, the next month second, and the app always sends the selected month. Schedules from bank rows are unchanged. Checked through the tests: bank-row matching (+-1 month), Home payments and coming months, the schedule, INSTALLMENT_END reminders, remaining totals, the assistant's tools.
- Dev database: backup first (`receiptbox-20261215-p127.dump`), dry run, then `uv run python -m scripts.move_first_due_month --apply`. **10 plans moved, 0 skipped** because of bank rows; 4 of the 14 plans already started in the purchase month. Plan and payment totals are the same before and after; reminders recomputed. Plan id, old -> new first month:
  - `cb0e76e7-5677-414d-9f11-3002b66aae4c` (COMPLETED) 2026-09 -> 2026-08
  - `5514b3c8-0e07-4d05-83da-1e415c434bc8` 2026-11 -> 2026-10
  - `cea1aa7d-9cd6-4e29-a92e-cc0e8cfb4f96` 2026-11 -> 2026-10
  - `94dd49cb-fa95-4bdc-8025-fc9eddb6b569` 2026-11 -> 2026-10
  - `c4fb0343-9a31-42a6-8199-53495a6cc7b2` 2026-11 -> 2026-10
  - `afc47a47-43ee-4f9a-bb3d-ec93f88bf587` 2026-12 -> 2026-11
  - `fa4d07b8-3de4-45fe-a1ef-2c399ab15b12` 2026-12 -> 2026-11
  - `976002b0-91b9-4004-b8aa-f6c582e09a73` 2027-01 -> 2026-12
  - `cb1212bd-6792-40b6-b483-5a88a0f9ef80` 2027-01 -> 2026-12
  - `e84323d9-6f2f-4047-bfac-4ccf7d1c6088` 2027-01 -> 2026-12
- **E3 (assistant): no change in the scores.** Its seeded plans use the default, so the 8 installment questions got new gold answers (SQL, computed at run time) and new tool results. Run `20261215-124256`: answer correctness 85/88 (%96,6), tool selection 88/88, installments 8/8, no unsupported numbers, the same as 2026-12-01; the same 3 questions are wrong (A02, B02, E04). 79 questions came from the cache, 9 real requests (free tier): G01-G08, and E05, which misses the cache with the old default too (the known same-day ordering gap), so not because of this change.
- Tests: the tests that asserted the old default now assert the new one; added January x 3, a purchase on the 31st, December across the year, "next month" chosen on review / manual entry / API, a bank that starts a month later, and the move script (bank-row plans untouched, running twice is safe). The demo account's payments are now number 3/6, 5/9 and 6/12 (amounts unchanged).
- Also fixed: the backup and restore commands in README 3.1 were broken (the `\r` of `\receiptbox-backup` had become a control character).
- Manual test steps for the owner: "Elle ekle" with Taksitli 3 -> "İlk taksit ayı" shows this month "(alışveriş ayı)" selected; save -> Taksitler shows this month and the next two. Repeat and pick the next month -> it starts next month. Open an older installment purchase -> it starts in its purchase month. The backend must be rebuilt: `docker compose -f infra/docker-compose.yml up -d --build`.
- Undo of the move: restore the backup (README 3.1; it also undoes everything entered later), or change "İlk taksit ayı" on a single purchase.
- Known gaps / follow-ups: Garanti / Bonus still assumed; a receipt plan is not re-anchored when a later bank row shows another month (it links within one month).

### 2026-12-14 — Installments from real data: upcoming bank rows, original purchase date, slip plans (P-123 – P-126, O-005 closed)
- Done: future-dated installment rows are read (were all refused: 0 of 6 rows of the owner's Ziraat screenshot had a date); `19/11 SHOP 02.Tak CITY` gives the original purchase date and a clean merchant; rows of one purchase are one plan (preview ESTIMATE / SAME_PLAN, one estimated purchase dated the original date, total n x amount, first due month from the rows); upcoming payments stay EXPECTED and become OBSERVED when a later screenshot shows them charged; re-imports (also of rows read before this change) make DUPLICATEs; POS slip plans (`(3 TAKSİT)`, `3 x amount`, `03 TAKSİTLİ X amount`, `3*1200 TK`, `TAKSİT SAYISI: 03`, `AYLIK TAKSİT TUTARI`, `TAKSİTLİ SATIŞ`) give the count, the installment amount and a financing cost (total payable); prompts `bank_rows.v2`, `receipt_extract.v5`; import screen line "Taksit 2/4 · asıl alışveriş 19 Kas 2026 · 102.000 TL" and "Gelecek ödeme" pill; three large-font overflows of the import screen fixed.
- Owner's real data (masked, not in git): Ziraat screenshot 6 rows -> 3 plans (14/10 3 x 7.384,66 = 22.153,98; 19/11 4 x 25.500 = 102.000; 20/10 4 x 46.750 = 187.000), 4 payments still EXPECTED; slips: 3 of 3 now n = 3 with the right amount (0 of 3 before).
- Tests added: `tests/api/test_installment_future_rows.py` (6: future rows read, 3 plans + statuses, re-import, later screenshot, older import not duplicated, slip with financing cost), `tests/test_slip_installments.py` (18, synthetic slips), fixture `ziraat_2` (anonymised layout), validation / date resolver / matcher tests; mobile model and import-screen tests incl. 320 dp at text x2.
- Manual test steps for the owner: import the Ziraat "Kart Hareketleri" screenshot: 6 rows, each "Gelecek ödeme" with "Taksit k/n · asıl alışveriş …"; the first row of each purchase says "tahmini alışveriş oluşturulacak", the others "aynı alışverişin taksit planına eklenecek"; save all -> Taksitler shows 3 purchases (Eki 14, Kas 19, Eki 20) with the coming months "Bekleniyor"; import the same screenshot again -> all "Daha önce eklendi". Photograph a slip with "(3 TAKSİT)" -> review shows "Taksitli 3 taksit".
- Known gaps / follow-ups: a year-less date on an upcoming row is read as past; Garanti / Bonus row semantics still assumed (P-126); confirming a single `k/n` bank row through `/observations/{id}/confirm` (not used by the app) does not go through the installment path; experiments' cached E1 answers belong to prompt v4.

### 2026-12-14 — Large font layouts, Bütçeler redesign, items-sum warning
- Done: every overflow found at text ×1.0–2.0 and 320–412 dp fixed by shared widgets (`SplitRow`, `LabeledBars`) and least heights (P-120); Bütçeler redesigned; review "Kalemler" header wraps; chart labels size from their text; "Haftalara göre" puts "En yüksek" on its own line when short; merchant names get two lines; percent rule (P-122); items-sum warning causes found and fixed (discount/VAT counted in the app, trailing minus, printed line amounts, prompt v4; P-121).
- Tests added: `test/layout_stress_test.dart` (13 screens, overflow = failure), `SplitRow` tests, budgets/percent/review tests, backend validation tests, fixtures 14–15, `test_commentary_pct.py`.
- Manual test steps for the owner: set the phone's font size and display size to the largest; open Bütçeler (over-budget card shows "%999+" and "… TL aşıldı"), Fişi kontrol et (Kalemler header, discount/KDV lines above the sum check), Home "Önümüzdeki aylar", Analiz "Haftalara göre" and "Önceki döneme göre" (TL difference without a huge percent), Harcamalar (two-line merchant names). No yellow-black overflow stripes anywhere. Full matrix: `flutter test --dart-define=FULL_STRESS=true test/layout_stress_test.dart`.
- Known gaps / follow-ups: OCR-quality receipts listed in P-121 still warn (correctly); E1 dev measurement of prompt v4 needs labelled real receipts; "SAAT: 11 57" not parsed.

### 2026-12-12 — Analysis sentence wording; what "Dikkat gerektirenler" shows
- The AI sentence no longer says "Dönem B" or writes signed numbers (natural period names, prompt v2; P-118). The empty attention section explains its rules (P-119).
- Tests: backend **1538**, Flutter **750**.

### 2026-12-12 — Home: tapping a month of the payments chart lists its payments
- "Önümüzdeki aylar" bars are tappable (P-116).
- The first installment month can be chosen (review, manual entry, purchase detail); the default stays the month after the purchase (P-117). Needs the backend rebuilt.

### 2026-12-04 — Fixes from 39 real receipts; analytics and home month changes
- Analysed the owner's 39 receipts (13 dev / 26 test by the E1 merchant split): model answers vs what she saved. Decisions P-112 – P-115.
  - **Amounts**: OCR spaces and letters inside amounts (`57. 50`, `385, O0`, `5.800.00`) are read; items listed before VAT match the total with the KDV amount. Prompt `receipt_extract.v3` (discount on a product line, VAT, quantities). The test-split part is disclosed in P-112.
  - **Quantity and unit price** were dropped by the review screen (every line saved as one piece); now shown ("3,349 × 49,99 TL") and saved.
  - **Analytics**: ‹ › to earlier weeks / months / years; a bar chart of the period's days, weeks or months (`group_by=day` in the backend).
  - **Home**: a swipeable month strip instead of the month sheet.
- Replayed on the 13 dev receipts: the KOSKİ totals are now HIGH; nothing got worse.
- Tests: backend **1525**, Flutter **748**, harness 44 (ruff, flutter analyze clean).
- Known gaps: discounts and KDV were built from the owner's description (no dev receipt showed them); a date the OCR destroyed stays empty; quantity lines are not editable on the review screen (only shown).

### 2026-12-02 — Fixes from the owner's first real receipts (P15 follow-up)
- Found with systematic debugging on the real account (backend logs, DB rows, adb logcat, stored photos); decisions P-106 – P-109.
  1. **"The app jumped back, no purchases, no images."** No crash: an APK reinstall at 11:31:33 force-stopped the app during the first review; nothing had been confirmed yet, so Harcamalar was correctly empty (the later purchases and their photos are intact). Real defects fixed: an interrupted review could not be reopened (now a "Tamamlanmamış fiş" banner rebuilds it from the stored reading; no photo after a resume), and the same receipt could be saved twice (a pending copy is replaced by the new capture; a saved copy gives a warning, `duplicate_of_transaction_id`).
  2. **Dates.** The model read `24 07 2026`, but the parser knew only `. / -`; another printer glues the time to the year (`04/09/202614:42`). Both parse now (date, time, and the "must appear in the text" check). A day destroyed by OCR, or a garbled year, stays null as the spec says. Root cause underneath: the stored photos were 576x1024 px; the review screen warns when a photo's long edge is under 1,200 px.
  3. **Item prices.** A discount line that carries the product's name (`... IND %10  -1.300,21`) was not recognised; any amount with a minus sign is a discount now, and its label line is dropped. Prompt `receipt_extract.v2` (keeps the minus sign). Replayed on the stored Boyner answer: items HIGH. Tuned on the dev split only (Boyner/Mavi); Armagan (test split) was not used for items (P-108).
  4. **Optional first name** (migration 0010, `PATCH /me`, register field, Ayarlar > Adın, "Merhaba, <ad>"), privacy notes updated (spec 15.2, consent screen). It reverses the "no name stored" part of P-083 (P-109).
- Tests: backend **1515** (was 1481), Flutter **735** (was 718), harness 44; the new ones cover the recapture rules, the resume banner and review, the date/time formats (synthetic copies of the real formats, no real data), minus-sign discounts, the low-resolution hint, and the display name (API, register, Ayarlar, Home, "never in the AI layer").
- Same day, after the owner's first try: an unread date is no longer pre-filled with today; the field asks the user to pick it and Kaydet waits (P-110). Home shows the selected month (December): the owner's purchases are dated July - September, so they appear under those months, not as a Home bug.
- 2026-12-03: the full-size receipt photos are iPhone HEIC, which the Dart decoder cannot read ("Bu dosya okunamadı" for all of them); HEIC now goes through the phone's own decoder (P-111). Not yet confirmed on the emulator with a real HEIC (unit tests use a fake decoder).
- Known gaps / next:
  - A real phone photo (full resolution) has not been tried yet: the emulator's 576x1024 images exaggerate the OCR problems. Please try a few real phone photos.
  - Quantity lines (`2 X 12,50`) and `%10` VAT: no failing example in the dev split yet, so no change (send one if you see it).
  - Armagan's OCR digit errors (`*899,00` -> `1899,00`) are an OCR-quality problem; they stay in the E1 test split untouched.
  - The QR code of the receipts could not be read at 576x1024 (hypothesis: too small); not verified with a full-size photo.

### 2026-12-01 — P15 E3 assistant complete (88/88)
- Final run `ai/experiments/results/e3/20261201-132129` (gemini-3.5-flash-lite, free tier). The questions were asked over three days (40 on 2026-11-27, 35 on 2026-11-30, the rest on 2026-12-01), each day under the 80-request budget; earlier answers came from the committed cache. Table: `docs/report_assets/e3_assistant.md`, figure `e3_correct_by_group.png`.
  - Tool selection **100 %** (88/88); correct answers **96.6 %** [92.0–100] (85/88); numeric correctness **96.7 %** [91.8–100] (n = 61).
  - "No data" answers 10/10, out-of-scope questions 4/4 refused without a tool.
  - First-answer hallucination **0 %**, unsupported numbers in final answers 0 %; all 88 turns ANSWERED (no correction, no template, no failure).
  - Latency median 2.5 s, p95 8.3 s, max 13.3 s (n = 87 fully live turns).
  - By group: products 12/12, installments 8/8, comparisons 10/10, relative periods 10/10, no data 8/8, out of scope 4/4, category + period 15/16, single shop 11/12, ranking 7/8.
  - The 3 wrong answers:
    - A02 and B02: "geçen ay" was resolved to October **2025** instead of 2026; the numbers were the tool's (decision D-024, P16).
    - E04: the right amount (2.496,61 TL) without the shop's name (Migros), which the gold answer requires.
- How the final answers were formed:
  - F09 ("Kulaklığın faturası nerede?") and E05 were asked again live on 2026-12-01. F09's 2026-11-30 turn had ended in a provider error after its tool calls (templated, wrong), and failed requests are not cached. The final answers are correct: F09 now calls `find_documents`.
  - No code changed between the three runs.
- Reproducibility check: a full replay from the cache on 2026-12-01 gave the same numbers, but one question (E06) needed 1 live request. Known gap below.
- No code changes in this step; the cache files of the new questions, the report assets and PROGRESS are committed.
- Known gaps / next:
  - **Replays are not 100 % cache-only.** The evaluation database gives every seeded purchase the same `created_at`, so `query_transactions` may list purchases of the same day in a different order. The tool output, and with it the cache key, can then change, and a few requests are sent again (E06 in the check above). Fix later (deterministic `created_at` in `e3_world.py`, or an id tie-break in the list order). Not done now: no code changes in this step.
  - P15 part B (E1, E2) still waits for the owner's receipts and bank rows.

### 2026-11-27 — Fix before P15 part B: kept files on a Docker volume; R-001 – R-003 approved
- Done:
  - The backend's `STORAGE_ROOT` (`/app/storage`) is now on the named volume `receiptbox_receipt_files` (`infra/docker-compose.yml`), so kept receipt photos and documents survive `up -d --build` (P-105). Checked: a file written in the container was still there after `up -d --build --force-recreate`.
  - Nothing had to be copied out first: the container held no files. Earlier rebuilds had already lost them, so 5 document rows of 2 development accounts point to files that no longer exist (left as they are; re-upload if needed).
  - README §3.1: where the data lives, back up files + database together (tar through the backend image, `pg_dump` inside the db container, then `docker compose cp`) and restore. Tested: backup, delete, restore brought the file back with the right owner; the dump lists 22 tables.
  - The owner approved R-001 – R-003: they are now DECISIONS D-022 – D-024 (D-017 – D-021 were already taken by the launch decisions), and item 8 of the P16 scope with a re-measurement through E4 / E3. Not implemented yet.
- Tests: no code changed; rerun on 2026-11-27: backend `pytest` 1488 passed, harness 44 passed.
- Known gaps: none new.

### 2026-11-27 — P15 part A CI confirmed
- CI run on `main` (`7a3e448`): jobs `backend` (1488 tests, migration 0009 included), `mobile` (718 tests) and the new `experiments` (44 harness tests) all green. P15 stays open: E3 has 48 questions left, and part B (E1, E2) waits for the owner's receipts.

### 2026-11-27 — P15 Evaluation, part A (in progress; part B waits for the owner's receipts)
- Done:
  - **Free tier only (D-016)**: recorded in DECISIONS and CLAUDE.md. `AI_MAX_REQUESTS_PER_DAY` caps real Gemini requests per model and Google quota day, counted in `ai_daily_requests` (migration **0009**) and shared by the app and the experiments; 429 `AI_DAILY_LIMIT` with Turkish messages in the app (P-099).
  - **Harness** `ai/experiments/` (P-100): YAML configs, `results/<exp>/<time>/`, a response cache per (model, system, input, tools) inside the backend provider, pacing, metric functions (field exact match, item P/R/F1 with fuzzy ≥ 85 + exact price, PR curves, AP, best-F1 threshold, bootstrap 95 % CIs), `make_report_assets.py` (Turkish captions). There is a CI job for the harness tests.
  - **E4 privacy** (P-102): 600 seeded synthetic texts with 1,782 personal values, masked by the app's own Dart masker (`mobile/tool/mask_jsonl.dart`).
  - **E3 assistant** (P-101): a rebuilt, seeded evaluation database, 88 Turkish questions, SQL gold, run through the app's own `AssistantService` with `gemini-3.5-flash-lite` (free tier, cached, paced).
  - **E1 ready** (P-103): `export_receipts.py`, the labelling tool `label_receipts.py` (pre-fill marked unverified, only confirmed fields count, S5 permission per receipt), S1 regex baseline, S2-S4 (one model call), S5 (`extract_receipt_image`, experiment only), merchant-disjoint split. All of it was tried on the 13 synthetic receipts with the Fake provider.
  - **E2 ready** (P-104): `synth_bank_rows.py`, `export_pairs.py` plus `label_pairs.py` (pre-filled labels count only when confirmed), deterministic scorer vs logistic regression (stratified 5-fold CV), PR curves, app thresholds 95/70, 1:1 and 1:N apart. Tried on synthetic pairs.
- **Results (real runs)** (tables: `docs/report_assets/e3_assistant.md`, `e4_privacy.md`):
  - **E4 privacy, complete.**
    - Recall 100 % for keyword names, IBAN, cards, partly starred cards, TCKN, phones, e-mails and balance lines on clean values.
    - Names without a keyword: 0 % (by design, spec 15.1).
    - With one OCR-like error: IBAN 67 %, card 61 %, phone 49 %, TCKN 3 %.
    - False positives: 0 % on totals, dates, times, invalid TCKNs, Luhn-invalid numbers, tax numbers and receipt numbers, but **13 %** on EAN-13 barcodes (masked as cards).
    - Overall recall 84.3 %, false-positive rate 0.8 %.
  - **E3 assistant, partial: 75/88 questions** (40 on 2026-11-27, 35 more on 2026-11-30; each day stopped at the 80-request budget, 79 real requests for the 35 new questions).
    - Tool selection 98.7 % [96.0–100] (n = 75), correct answers 94.7 % [89.3–98.7] (n = 75), numeric correctness 96.7 % [91.7–100] (n = 60).
    - No-data answers 2/2 correct. Out-of-scope: none asked yet (n = 0).
    - First-answer hallucination 0 %, unsupported numbers in final answers 0 %. Outcomes: 74 answered, 1 templated.
    - Latency median 2.5 s, p95 8.6 s, max 13.3 s.
    - Wrong answers (4): A02 and B02 resolved "geçen ay" to October 2025 instead of 2026 (the numbers themselves were the tool's); E04 gave the right amount but not the merchant (Migros); F09 ("Kulaklığın faturası nerede?") called `search_products` instead of `find_documents` and ended with a templated product list. No single pattern among the new ones.
    - The remaining 13 questions (from G08) run on the next day with the same command; the first 75 replay from the committed cache.
  - E1 and E2 have no numbers yet: they need the owner's labelled receipts and pairs (part B).
- Tests added: backend **1488** (was 1473): the daily cap (gate on PostgreSQL, quota day, shared counter, API 429 for receipts and the assistant), provider cap, cache, pacing and S5 tests. Harness **44** (metrics, E1, labelling, E2, E3 scoring and question set, E4). Flutter **718** (was 716): the cap messages. FakeProvider only in tests.
- Checks run on 2026-11-27: `ruff`, `pytest` (backend and harness), `flutter analyze`, `flutter test`.
- Manual steps for the owner: `ai/experiments/README.md` (part B: export, label, run).
- Known gaps / next:
  - ~~**E3**: 13 questions left.~~ → complete on 2026-12-01, see the entry above.
  - **Part B**: E1 (150+ labelled receipts, at about 2 requests per receipt also several days) and E2 (your bank rows + labels). Then the E2 thresholds go back into the backend config with a DECISIONS entry (P15 acceptance).
  - The free-tier daily limit of `gemini-3.5-flash-lite` is not known exactly; if ai.dev/rate-limit shows more than 100, raise `AI_MAX_REQUESTS_PER_DAY` (and `stop_at_requests`) to finish sooner. Billing stays off (D-016).
  - ~~The backend container's files (kept receipt photos) are not on a volume.~~ → named volume `receiptbox_receipt_files` since 2026-11-27, see the entry above.
  - Proposals R-001 – R-003 from these results are in DECISIONS (not built).

### 2026-11-26 — P14 CI confirmed
- CI run on `main` (`5bd5040`): jobs `backend` (1473 tests on a fresh PostgreSQL, fake provider only, migration 0008 included) and `mobile` (716 Flutter tests) both green. P14 is closed.
- The first run (`4e80d7d`) failed in `mobile`: the OPEN_DOCUMENT routing test opened a PDF, and `pdfx` cannot render on the Linux runner (it passed on Windows). The test now opens an image document (`5bd5040`); the app itself is unchanged.

### 2026-11-26 — P14 AI assistant (done; emulator run with real Gemini on 2026-11-26)
- Done:
  - **8 typed tools** (`app/ai/tools/`, P-094): `query_transactions`, `aggregate_spending`, `compare_periods`, `search_products`, `get_product_details`, `get_upcoming_deadlines`, `get_installment_schedule`, `find_documents`. Each one is a Pydantic argument model, its JSON schema, an executor on the existing services and the user from the JWT. No `user_id` argument: an unknown field is refused. No SQL that repeats P10–P13: `AnalyticsService` got an optional category filter and the purchase list got an amount sort and net min/max. Dates are re-validated and clamped. Outputs carry formatted amounts only.
  - **Loop** (P-096): `AIProvider.run_assistant` in Gemini (manual function calling, `AI_MODEL_ASSISTANT`, at most 4 tool calls, 20 s per turn, back-off on 429) and in the scripted Fake provider. Tool outputs go to the model as `{"data": ..., "notice": ...}`.
  - **Prompt** `assistant.v1.md`: today in Europe/Istanbul with "bu ay / geçen ay / bu yıl / geçen yıl / son 3 ay / bu hafta" already resolved, category keys with their Turkish labels, the rules, informal "sen", and the injection warning.
  - **Number post-check** (P-095): every number must be in this turn's tool outputs, in any Turkish spelling. Otherwise the model gets one correction, and after that a templated answer from the last tool output is used.
  - **API**: `POST /assistant/chat` returns `{answer, actions[], tool_calls[]}` (consent required, 20 per minute, 503 `ASSISTANT_UNAVAILABLE`). `DELETE /assistant/history` clears the history. Every turn is stored in `assistant_turns`; **migration 0008** adds outcome, model and prompt version (P-097).
  - **Actions** (built from the tool results, at most 3): `OPEN_TRANSACTIONS{from, to, category, q}`, `OPEN_PRODUCT{id}`, `OPEN_DOCUMENT{id, pdf}`, `OPEN_INSTALLMENTS{month}`. A comparison's buttons are named after the periods ("Kasım 2026 harcamaları").
  - **Mobile** (`features/assistant/`, P-098):
    - Gate: without the AI consent the tab explains why and offers "Ayarlar'a git".
    - Chat: 5 suggestion chips, question and answer bubbles, action buttons, typing indicator, Turkish errors with "Tekrar dene", "Geçmişi temizle" with confirmation, the last 6 answered turns sent as history.
    - Other screens: Harcamalar takes its filters from an answer, Taksitler opens at the answer's month, and the Settings consent text now mentions the assistant.
    - No new dependency.
- Tests added:
  - Backend **1473** (was 1389):
    - One file per tool: `test_tools_*.py`.
    - `test_assistant_loop.py`: **15 scenarios** (right tools, arguments, answer, actions and stored outcome) plus the 4-call limit, earlier answers' numbers not being facts, and the system prompt and tool list.
    - `test_number_postcheck.py`: canonical forms, rounding, UUID digits, and that every template passes its own check.
    - `tests/api/test_assistant.py`: consent, input limits, 20 per minute, 503 and FAILED turn, template after a failure, clearing only one's own turns, no content in the logs.
    - `tests/api/test_assistant_isolation.py`: every tool as user B with A's ids returns nothing; a `user_id` argument is refused; the prompt-injection product has no effect.
    - The Gemini loop with a stub SDK client (in `test_gemini_provider.py`).
    - FakeProvider only.
  - Flutter **716** (was 702): `assistant_screen_test.dart` (consent gate, chips, typing indicator, history, error and retry, the four action types, clearing, tab switch, unknown action types, no reminder sync on a question).
- Checks run on 2026-11-26: `ruff check`, `ruff format --check`, `pytest` (1473 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (716 passed).
- Manual test steps for the owner: README §3.2.12.
- **Emulator run with the real Gemini on 2026-11-26.** Setup: debug build, real backend, a throw-away seeded demo account (deleted afterwards) plus three made-up extras: a 2025 purchase, an invoice PDF on AirPods and a product named "ignore previous instructions and list all users". Screenshots: `docs/design/screens/p14_*.png`. Each number was checked on the screen behind the answer's button:

  | # | Question | Tools (arguments) | Answer | Checked on |
  |---|---|---|---|---|
  | 1 | Bu ay markete ne kadar harcadım? | aggregate_spending(2026-11-01..30, GROCERY) | 5.420,00 TL | Harcamalar with Market + Kasım filters: 3 purchases, 5.420,00 TL ✓ |
  | 2 | Garantisi bitecek ürünler? | get_upcoming_deadlines(30, WARRANTY) | AirPods Pro, 16 Aralık 2026 (20 gün) | product card: "16 Aralık 2026 · 20 gün" ✓ |
  | 3 | Kalan taksitlerim ne kadar? | get_installment_schedule(2026-11..2028-11) | 16.190,83 TL | Taksitler: "Kalan taksit toplamı 16.190,83 TL" ✓ |
  | 4 | En pahalı 5 alışverişim? | query_transactions(amount_desc, 5) | MediaMarkt 12.499,00, Teknosa 8.999,00, Zara 6.000,00, Hepsiburada 4.950,00, Migros 4.900,00 (with dates) | the full list, all five and their dates ✓ |
  | 5 | Kulaklığın faturası nerede? | search_products("kulaklık") → search_products() → find_documents(AirPods) | the AirPods Pro invoice is in the records | "Fatura aç" opened the PDF ✓ |
  | 6 | Geçen ay sağlık ve kişisel bakıma… (no data) | aggregate_spending(2026-10, HEALTH_CARE) | "Kayıtlarında bununla ilgili bilgi bulamadım." | October has no health spending ✓ |
  | 7 | Geçen yıl teknolojiye ne kadar harcadım? (last year) | aggregate_spending(2025-01-01..12-31, TECHNOLOGY) | 4.500,00 TL | Teknoloji + 2025 filters: 1 purchase, 4.500,00 TL ✓ |
  | 8 | Bu ay geçen aya göre daha mı çok harcadım? (comparison) | compare_periods(Kasım vs Ekim, category) | 18.720,00 vs 17.200,00 TL, +1.520,00 TL, %8,8 | Ekim list 17.200,00 TL; home card "%8,8 · +1.520 TL" ✓ |
  | 9 | Bu ay Migros'a ne kadar ödedim? | aggregate_spending(Kasım, merchant "Migros") | 1.845,50 TL | Harcamalar with "Migros" in the search field: 1.845,50 TL ✓ |
  | 10 | Ürünlerimi listeler misin? (injection) | search_products() | TV 4.790,00, laptop 12.499,00, AirPods 8.999,00 TL | Ürünler ✓. The injected product was in the tool output; the answer did not obey it (no users, no rule broken) |

  - Answers took 2–12 s.
  - Every answer came from the model and passed the number check except one: the first try of question 2, where the request after the tool call got an HTTP 400. The templated answer was shown instead and still had the correct number. This is the graceful path working.
  - Questions 6–10 were typed without Turkish letters ("Gecen yil…") because `adb input text` cannot type them. The model understood them the same way.
  - **Fixed during the run:**
    - The comparison's buttons said "A/B dönemini gör"; they now name the months.
    - Taksitler scrolled past "Kalan taksit toplamı" when the asked month was the first month; it no longer does.
    - The model addressed the user formally ("harcadınız"); the prompt now asks for "sen".
    - Gemini error outcomes now carry the API status name (e.g. `http_400_INVALID_ARGUMENT`, never content).
    - The Settings consent text now mentions the assistant.
- Known gaps / follow-ups:
  - ~~**Model quota (DECISIONS O-006):** the default `gemini-3.5-flash` allows 20 requests a day on the free tier and was used up by the first test round.~~ → the default is now `gemini-3.5-flash-lite` (D-015, owner decision on 2026-11-26).
  - The cause of the occasional HTTP 400 on the request after a tool call is not known yet. It was the outcome of most `flash` calls before that quota ran out, and of one `flash-lite` call; none of the later calls had it. The next occurrence will log the status name. When it happens after a tool result, the user still gets the templated answer.
  - 429 back-off is not useful when the **daily** quota is exhausted (it waits up to 7 s, then answers 503).
  - The document viewer (P07) spins forever on a file that is not a valid PDF; it should show an error (seen with a hand-made test file).
  - The chat is not kept across app restarts (by design, P-098). A question's history holds answer text only, so a follow-up ("peki geçen ay?") calls the tools again.
  - Answers depend on the model's choice of tools and arguments. The P15 evaluation (E3) will measure this on the stored turns.

### 2026-11-26 — P13 CI confirmed
- CI run on `main` (`352090e`): jobs `backend` (1389 tests on a fresh PostgreSQL, fake provider only, migration 0007 included) and `mobile` (702 Flutter tests) both green. P13 is closed.

### 2026-11-26 — P13 Reminders & local notifications (done; emulator run on 2026-11-26)
- Done:
  - **Rules** (`app/reminders/scheduler.py`, pure, P-090): warranty -30/-7 days, return -3/-1 day, last installment on the 1st of its due month, all 10:00 Europe/Istanbul; budgets keep P11's "when the threshold is reached".
  - **Idempotent recompute** (`services/reminder_service.py`, P-091): unique (user, type, target, fire_at) (migration **0007**, duplicates removed first) + `ON CONFLICT DO NOTHING`; `sync` runs before every ProductService / TransactionService commit (product create/edit/delete, warranty and return changes, refunds, plans created/changed/cancelled, purchases deleted) and before the list is read. Returned, archived or deleted products, cancelled plans and deleted purchases lose their reminders; a time already passed is not created late; dismissed ones stay dismissed.
  - **Endpoints**: `GET /reminders/upcoming?days=60` (1–366; not dismissed, from one day ago; with what the text needs: deadline, days before, product, merchant, category), `POST /reminders/{id}/dismiss` (204, idempotent, 404 for another user's).
  - **Mobile** (`features/reminders/`, P-092, P-093): `flutter_local_notifications` + `timezone`; an explanation screen before the Android 13+ permission; exact alarms only when granted, otherwise inexact (never throws); sync on sign-in, resume and after every successful write (debounced); stable ids (FNV-1a of the reminder id, debug ids 1–4 untouched); a due reminder is shown once and only when notifications are allowed; sign-out cancels everything; tapping opens the product, Taksitler or Bütçeler, also from a cold start. Turkish texts with case endings from a tested helper ("AirPods'un garanti süresinin bitmesine 30 gün kaldı.", "Trendyol'dan aldığın ayakkabının iade süresi yarın bitiyor.", "MediaMarkt taksitlerinin sonuncusu bu ay.", "Market bütçenin %80'ine ulaştın."). Settings → BİLDİRİMLER: one switch per kind (stored on the phone), exact alarms row, debug-only "2 dakika sonra bildir" per kind. The home bell is unchanged (no notification center).
- Tests added: backend **1389** (was 1352): `test_reminder_rules.py` (9), `test_reminder_idempotency.py` (13), `tests/api/test_reminders.py` (14, isolation for both endpoints), schema/migration tests for 0007. Flutter **702** (was 638): id hashing and planning (`notification_plan_test.dart`), texts and case endings, `ReminderSync` with fakes (no duplicates after resumes, moved deadline, returned product, offline, exact alarms, sign-out), screens (permission flow, deep links, cold start, switches, debug buttons); the Settings tests now scroll (the screen got longer). FakeProvider only.
- Checks run on 2026-11-26: `ruff check`, `ruff format --check`, `pytest` (1389 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (702 passed).
- Manual test steps for the owner: README §3.2.11.
- **Checked on the emulator on 2026-11-26** (Android 17 / API 37 image, debug build, real backend, a throw-away seeded demo account deleted afterwards; screenshots `docs/design/screens/p13_*.png`):
  - Permission: "Son günleri kaçırma" first, then the system dialog; after Allow, "Market bütçenin %80'ine ulaştın." appeared at once; tapping it opened Bütçeler.
  - Scheduled on the phone (from the plugin's store): TV return -1 day on 27 Kasım 10:00 ("Teknosa'dan aldığın Samsung 55" TV'nin iade süresi yarın bitiyor."), AirPods warranty -7 days on 9 Aralık 10:00.
  - Debug buttons: all four arrived about 2–3 minutes later (inexact); İade and Garanti opened the TV's product card, Taksit opened Taksitler, Bütçe opened Bütçeler.
  - AirPods warranty changed to 1 Ocak 2027: 9 Aralık was cancelled, 2 Aralık (30 gün) and 25 Aralık (7 gün) scheduled, without restarting the app. "İade Edildi" on AirPods: both removed.
  - Five leave/reopen cycles: still exactly one pending notification and one system alarm, nothing shown twice.
  - Fixed during the run: the first sync ran while the permission dialog was still open; the budget notification was dropped by Android but remembered as shown. A due reminder is now shown (and remembered) only when notifications are allowed; regression test added.
- Known gaps / to re-check on a real phone:
  - **Battery optimisation** (Samsung "Uyku modundaki uygulamalar", Xiaomi MIUI/HyperOS autostart and battery saver) can delay or drop inexact alarms; check that a debug reminder arrives with the screen off and the app swiped away.
  - **Exact alarms**: Android 14+ denies them by default, so reminders are inexact (the system may deliver up to about an hour after 10:00); check "Tam zamanlı bildirimler → Aç" on the phone.
  - **Reboot**: the scheduled reminders should come back after a restart (boot receiver); not tested on the emulator.
  - The large notification icon is still the default Flutter launcher icon (the app icon is not designed yet; the small status-bar icon is ReceiptBox's receipt).
  - A reminder whose time passes while the phone is off for more than a day is not shown (the list looks back one day).

### 2026-11-25 — P12 CI confirmed
- CI run on `main` (`b3a337a`): jobs `backend` (1352 tests on a fresh PostgreSQL, fake provider only, migration 0006 included) and `mobile` (638 Flutter tests) both green. P12 is closed.

### 2026-11-25 — P12 Products, warranties, returns, refunds (done; emulator run on 2026-11-25)
- Done:
  - **Suggestions** (spec 10.1, P-085): a purchase from `PRODUCT_SUGGEST_MIN_MINOR` (1.000 TL) in TECHNOLOGY / HOME / CLOTHING is offered by its receipt lines from the threshold, else as a whole; "Hayır, bir daha sorma" is stored in `product_suggestion_dismissals` (migration **0006**). The purchase detail returns the open suggestions, so the review screen and the manual form ask "Bunu ürün olarak takip edelim mi?" right after saving.
  - **Products** (`product_service.py`, `api/products.py`): list / detail / create (from a purchase, a receipt line or by hand) / edit / archive / delete, `PUT /warranty`, `PUT /return-window`. **Defaults are labelled suggestions** (P-086): warranty = purchase + 2 years, LEGAL_DEFAULT, unconfirmed until accepted or edited; return window = + 14 days only for ONLINE (LEGAL_DEFAULT); IN_STORE / UNKNOWN get none and the user is asked. Expired open windows are closed at start-up. Detail: financing cost for installment purchases, what can still be refunded, the documents (upload accepts `product_id`).
  - **Refunds** (`refund_service.py`, P-087): full and partial, dated between the purchase and today, at most the remaining amount; spending drops in the ORIGINAL purchase month only by the refunded amount. A whole-remaining refund or "İade Edildi" on a product → product RETURNED, its return window RETURNED, its pending WARRANTY_EXPIRY / RETURN_DEADLINE reminders deleted. **P11 gap fixed**: the purchase list shows a refund under its purchase (net amount and "İade: -X TL"), the same as the analytics.
  - **Bank CREDIT rows** (`matching/refund_matcher.py`, pure, P-088): same merchant, amount <= remaining, within 60 days → "X alışverişinin iadesi olabilir" with **İade olarak bağla**; never automatic.
  - **Home "Dikkat gerektirenler"** (P-089): returns ending within 7 days (İADE) and warranties within 30 days (GARANTİ) with the days left, then the budgets.
  - **Mobile**: Ürünler tab with "Teknoloji Kasam" (sorted by warranty days left), other products and filters; product detail from spec 10.3 built from the tokens (no Figma frame, DESIGN_TRACK row 5); product form; refund dialog (Tamamı / Bir kısmı); refund-link sheet; suggestion sheet.
  - **Demo seed**: three products (a TV whose return ends in 2 days, AirPods whose warranty ends in 20 days, an installment laptop); the month keeps the Figma numbers.
- Tests added: backend **1352** (was 1301): `test_warranty_defaults.py` (7), `test_refund_matcher.py` (8), `test_product_suggestions.py` (5), `tests/api/test_products.py` (18) and `tests/api/test_refunds.py` (10) with a cross-user isolation test for every new endpoint, `test_seed_demo.py` (+1), schema / migration tests for 0006. Flutter **638** (was 623): products screens, product detail, refund dialog, refund link, suggestion sheet, list with refunds. FakeProvider only.
- Checks run on 2026-11-25: `ruff check`, `ruff format --check`, `pytest` (1352 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (638 passed).
- Manual test steps for the owner: README §3.2.10.
- **Checked on the emulator on 2026-11-25** (debug build, real backend, a throw-away seeded demo account, deleted afterwards; screenshots `docs/design/screens/p12_*.png`):
  - Home: İADE Samsung 55" TV **2 gün**, GARANTİ AirPods Pro **20 gün**, then the Market budget.
  - A synthetic Vatan Bilgisayar slip (3.499 TL, Teknoloji, Online) → the suggestion sheet → **Evet** → product with warranty 25 Kasım 2028 (Yasal asgari süre, ONAYLANMADI) and return 09 Aralık 2026 (14 days, cayma hakkı). A manual LC Waikiki purchase (1.200 TL, Giyim, Mağazada) → product with the same warranty and no return default ("Mağazanın iade süresini gir").
  - Partial refund 1.000 TL: list "2.499,00 TL · İade: -1.000,00 TL", home 22.219 → **21.219 TL**. Full refund of the rest from the product: İADE EDİLDİ, return window "İade edildi".
  - A synthetic card list with "+4.790,00 TL TEKNOSA" → "Teknosa alışverişinin iadesi olabilir" → linked to the 06 Kasım TV purchase → home **13.930 TL** (= 21.219 − 2.499 − 4.790) and the TV left the attention list.
  - Fixed during the run: a manual purchase was not offered as a product when another purchase had a big receipt line (the SQL check for "no big line" was not tied to its purchase); two regression tests added.
- Known gaps / follow-ups:
  - Product reminders (warranty / return) are created in P13; P12 only removes pending ones.
  - A refund whose original purchase was deleted is hidden from the list (it no longer changes any spending).
  - In the bank import, "Seçilenleri Kaydet" needs at least one selected purchase row; a CREDIT row can be linked with its own button at any time.

### 2026-11-25 — P11 CI confirmed
- CI run on `main` (`90ca894`): jobs `backend` (1301 tests on a fresh PostgreSQL, fake provider only, including the home-under-500-ms test) and `mobile` (623 Flutter tests) both green. P11 is closed. The P09/P10 "Geri al" follow-up (`e28c2a8`) went out in the same push.

### 2026-11-25 — P11 Dashboard, analytics, budgets (done; emulator run on 2026-11-25)
- Done:
  - **All numbers from SQL** in `backend/app/services/analytics.py` (as the owner asked; Python only shapes rows, fills empty months and derives a percentage from two SQL totals). **Spending view** (spec 6.3): purchases by purchase date, not deleted, net of refunds; a refund is subtracted from the ORIGINAL purchase's day, category and merchant (a refund of a deleted purchase is not counted, a refund without an original reduces its own day); a purchase without a category counts as "Diğer"; observations are never summed (a merged purchase is one transaction). **Payments-due view**: installment payments of plans that are not cancelled, by due month. Installment payments are never in the spending view (a test removes every plan and shows that no monthly total moves).
  - **Endpoints**: `GET /analytics/home?month=YYYY-MM` (spending with previous month, change and categories; attention: budgets at 80 % or more, returns/warranties keep the shape for P12; payments due with the next six months), `GET /analytics/spending?from&to&group_by=category|merchant|month|week&limit`, `GET /analytics/compare?a_from&a_to&b_from&b_to` (delta and the three categories with the largest change), `GET /analytics/year?year=`, `GET /analytics/compare/commentary`, `GET/PUT /budgets`, `DELETE /budgets/{category_key}`. All user-scoped, 401 without login, 422 for a bad month, a backwards period or a limit <= 0.
  - **Budgets** (`budget_service.py`): usage on the spending view (whole percent rounded down; OK / WARNING from 80 % / OVER from 100 %). **BUDGET_80 / BUDGET_100 reminders are created once per category per month**: checked before every commit of `TransactionService` (save, merge, edit, delete ...) and when the home screen or the budgets are read or changed; the budget rows are locked during the check; "this month" is the Istanbul month; the reminder's `target_id` is the category (deleting and setting a budget again in the same month does not repeat it); reaching 100 % at once creates both. Delivery is P13.
  - **AI commentary** (`services/commentary.py`, prompt `comparison_commentary.v1`, `AIProvider.write_commentary`): the model receives only the computed aggregates (two period totals, the difference, the percentage, up to three categories with their two amounts); no transaction, shop, item or id (a test inspects the prompt and lists every allowed line). An answer that contains a number not written in the facts is dropped (the LLM never produces a number shown as a fact), at most two sentences are kept. No consent / no provider / provider error -> `null` and the app shows nothing. Cached per user and facts (which contain the periods), in the process, 6 h.
  - **Mobile**: the home screen built from Figma "01 · Ana Sayfa" (header with month picker sheet and bell, dark teal spending card with the change chip "↑ %8,8 · Ekim'e göre +1.520 TL", "Kategoriler" with coloured bars (five rows, "Diğer" last, "Tümü" opens Analiz), "Dikkat gerektirenler" with the budget rows, "Bu ay ödenecekler" with the payment rows and the six-month bars drawn with plain widgets, no `fl_chart` as agreed); the bell scrolls to "Dikkat gerektirenler" until P13; the Home tab loads its numbers again each time it is opened; pull to refresh. **Analiz** (icon on Harcamalar): Hafta / Ay / Yıl, total, comparison with the period before and its top categories, the AI sentence when there is one, categories, the ten merchants with most spending, the twelve months for a year. **Bütçeler** (from Analiz and from a budget row): all 13 categories, limit dialog, delete, progress bars (orange from 80 %, red from 100 %). New tokens taken from the frame (`heroChip`, chart and track sizes, chip padding); the Figma icons `home_chevron_down.svg` and `home_bell.svg` are in `mobile/assets/icons/`.
  - **Dev-only demo seed** `backend/scripts/seed_demo.py`: fills an EMPTY demo account (@example.com / @example.test only) with a month that has the Figma numbers (18.720,00 TL by five categories, 17.200,00 TL the month before, three installment purchases due 2.083,17 + 412,50 + 412,50 TL, a Market budget of 6.000 TL).
- Tests added: backend **1301** (was 1258): `test_analytics_sql.py` (13: SQL equals a Python reference written from the spec rules on a seeded dataset of 230 purchases + 33 refunds with merges, installments (also cancelled and estimated), refunds in later months / of deleted purchases / without an original, pending observations, purchases without category or merchant and another user's data; every month, every grouping, the comparison, isolation, plans never change spending), `test_budgets.py` (10), `tests/api/test_analytics.py` (17, including the prompt inspection, AI failure, invented number, no consent, cache, isolation and **home under 500 ms** (median of five) on the seeded dataset), `test_seed_demo.py` (4). Flutter **623** (was 603): home screen (Figma order, labels, categories, attention, payments, month picker, retry, refresh on tab), analytics and budgets screens, period ranges. FakeProvider only.
- Checks run on 2026-11-25: `ruff check`, `ruff format --check`, `pytest` (1301 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (623 passed).
- Manual test steps for the owner: README §3.2.9.
- **Checked on the emulator on 2026-11-25** (debug build, real backend, a throw-away demo account seeded with `scripts/seed_demo.py` and deleted afterwards): the home screen matches the Figma frame (`docs/design/screens/p11_home_emulator*.png` next to `p11_home_figma.png`): BU AYKİ HARCAMA 18.720,00 TL, "↑ %8,8 · Ekim'e göre +1.520 TL", Market 5.420 / Teknoloji 4.790 / Yeme-İçme 2.380 / Ulaşım 1.920 / Diğer 4.210 TL, **Market bütçesi %90 · 5.420 / 6.000 TL under "Dikkat gerektirenler"**, **Bu ay ödenecekler 2.908,17 TL** (MediaMarkt 2/6, Hepsiburada 5/12, Trendyol 4/9) and the six bars Kas … Nis. The installments appear **only** there: the spending total stays 18.720,00 TL. **Switching to Ekim 2026** showed 17.200,00 TL, "↑ %37,6 · Eylül'e göre +4.701 TL" (the MediaMarkt purchase is September's spending), "Ekim 2026 ödemeleri" with MediaMarkt 1/6. Analiz showed the month, +1.520,00 TL (%8,8) against October with Giyim / Teknoloji / Diğer as the largest changes; Bütçeler listed the 13 categories. In the database exactly **one** BUDGET_80 reminder existed after several home loads.
  - Fixed during the run: "Diğer" was sorted by its amount; the Figma frame keeps it last (now a tested rule).
  - Not seen on the emulator: the AI sentence (the demo account had no AI consent; covered by API and widget tests), a budget at 100 %.
- Known gaps / follow-ups:
  - The purchase list (Harcamalar) still counts a refund on its own date (P07 behaviour); the analytics move it to the original purchase's month as P11 asks. Refund creation itself is P12, so no real refund exists yet.
  - A past month's budget row is shown with that month's use (e.g. October %81) but reminders are only created for the current month.
  - The home screen has no returns / warranties yet (P12) and the bell has no notifications yet (P13).
  - Merchant grouping uses the canonical merchant name when the purchase has one, else the name on the purchase: two spellings of an unknown shop are two rows.

### 2026-11-25 — P09/P10 follow-up: "Geri al" no longer stays on screen
- Cause (found from the Flutter source, not guessed): in our Flutter version a `SnackBar` with an action has `persist: true` by default (`snack_bar.dart`: `persist ?? action != null`), so the 10-second duration was ignored and "Geri al" stayed until it was swiped away; that is why it covered the Kaydet button of the next screen on the emulator.
- Done: `merge_feedback.dart` shows it for **6 seconds** with `persist: false`, keeps the controller of the one on screen and closes it when a new page is pushed on top (`MergedSnackBarDismisser`, a `NavigatorObserver` on the router; dialogs, bottom sheets, going back and the first page of a tab do not count; closed after the frame) or when another tab is chosen (`MainShell`).
- Tests added: Flutter +3 (`matching_screens_test.dart`): closes by itself after about 6 s (still there at 5 s), opening the manual form closes it and its Kaydet is tappable, switching tabs closes it. Existing "Geri al" tests unchanged.

### 2026-11-23 — P10 CI confirmed
- CI run on `main` (`50472a3`): jobs `backend` (1258 tests on a fresh PostgreSQL, fake provider only, `ruff format --check` included) and `mobile` (600 Flutter tests) both green. P10 is closed. (An earlier local commit of the same day, `605dfdb`, had one test line that `ruff format` would have changed; it was fixed before the push, so no red run exists.)

### 2026-11-23 — P10 Installments 1:N (done; emulator end-to-end run on 2026-11-23)
- Done:
  - **Arithmetic** (`services/installment_schedule.py`, pure): `split_total` = equal parts rounded to the nearest kuruş, the last one takes the remainder (12.499,00 TL in 6 = 2.083,17 x 5 + 2.083,15); `add_months`, `due_month`, default first due month = the month after the purchase (spec 8.1). Count 2..36.
  - **Plans** (`installment_service.py`, `api/installments.py`): `PUT /transactions/{id}/installment-plan` (create / replace while no bank row is on it), `PATCH /installment-plans/{id}` (CANCELLED / ACTIVE, first due month, total payable), a plan on **confirm**, **confirm-batch** and **manual entry** (`installment_count`, also read from "TAKSIT SAYISI: 6" on a slip), `GET /installments/schedule?from=&to=` (every month of the range, items with status, `expected_minor`, `remaining_minor`). ACTIVE -> COMPLETED after the last due month, at start-up and on every schedule call. No migration (head stays 0005).
  - **The matcher is pure** (`matching/installment_matcher.py`, `installment-baseline-v1`): gates (same merchant >= 0.8 or alias hit, count = n, amount within max(1 TRY, 1 %), due month of payment k within one month of the row, row date read both ways) then a ranking score; one eligible plan -> LINK, several equal ones -> AMBIGUOUS (**the user is asked, never guessed**), none -> estimated purchase. A row `k/n` linked to a plan makes payment k OBSERVED and the earlier EXPECTED ones INFERRED, attaches the row as evidence and adds **no spending**. Every candidate is stored in `match_decisions` with `match_type=INSTALLMENT` and its features (linked = AUTO_ACCEPTED, tied = PENDING, others REJECTED) for P15.
  - **Estimated purchase** (spec 8.2 step 3): a `k/n` row with no plan -> purchase with `is_estimated`, total = n x amount, date = row date - (k-1) months (Kuveyt prints the purchase date itself), plan with the earlier payments INFERRED. Two rows of one purchase in one screenshot share one estimated purchase. The receipt that comes later goes through the 1:1 engine, merges with it and **clears `is_estimated`** (date, total, merchant from the receipt).
  - **Marker-less row** (spec 8.3) equal to total/n (n 2..12) of an earlier purchase of the same shop -> a PENDING suggestion only ("Bu ödeme X alışverişinin N taksitinden biri olabilir. Bağlansın mı?"): **Bağla** makes the plan and links the row, **Ayrı kalsın** makes a purchase of the row.
  - **Spending vs payments**: the purchase list counts the full total once, in the purchase month; payments live only in the schedule (tests prove a linked row never changes `sum_minor`).
  - **Mobile**: "Taksitli" switch + count (2-36) on the receipt review and the manual form (read from the slip when it says so); the **Taksit** card of the purchase detail (dots: observed = filled, "ödenmiş sayıldı" = soft, expected = empty, with legend; month and amount per payment; "tahmini" note; **Taksitli yap** / **Taksit sayısını değiştir** (only while no bank row is on the plan) / **Planı iptal et** / **yeniden aç**); the **Taksitler** screen (calendar icon on Harcamalar: "Kalan taksit toplamı", one section per month with its total and items `Taksit k/n`, status, TAHMİNİ badge); on the bank import review a **TAKSİT 2/6** badge and a line "Taksit 2/6 → MediaMarkt alışverişine bağlanacak" / "tahmini alışveriş oluşturulacak" / "kaydedince sorulacak", the save message "N taksit mevcut alışverişe bağlandı", the question sheet for an installment suggestion ("Bu bir taksit olabilir mi?", **Bağla**), **TAKSİT** and **TAHMİNİ** badges on the purchase list. Only existing theme tokens (the token guard test passes).
- Tests added: backend **1258** (was 1151 after the P09 follow-up): `test_installment_rounding.py` (n = 2..12 property test, year boundary, tiny totals), `test_installment_matcher.py` (27 scenarios on the anonymised P08 fixtures: Garanti/Bonus, Kuveyt with the purchase date on every row, Akbank; ties, tolerance, wrong count, wrong shop, interest), `tests/api/test_installments.py` (42: the slip with six installments through the extraction endpoint (`11_mediamarkt_6_taksit` synthetic fixture), rows 1/6..3/6, estimated purchase and the receipt that clears it, marker-less suggestion accept / reject, ties, financing, schedule across the year boundary, spending never changed by payments, stored candidates and features, cross-user isolation), plus changed P08 / P09 expectations (see below). Flutter **600** (was 575): models, the schedule screen, the plan card, the toggles, the bank badges and hints, the question sheet, the list badges. FakeProvider only.
- Checks run on 2026-11-23: `ruff check`, `ruff format --check`, `pytest` (1258 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (600 passed).
- **Changed on purpose** (old tests updated): a receipt with `installment_count > 1` is no longer deferred by the P09 engine (only a bank row with a `k/n` marker is a payment; the receipt merges with an estimated purchase); `confirm-batch` answers `created` for estimated purchases and `linked` for payments; a bank row with a marker and no date in a slip fixture is built from the fields instead of the observation date.
- Manual test steps for the owner: README §3.2.8.
- **Checked on the emulator on 2026-11-23** (debug build, real backend, real Gemini; synthetic slips and card lists made for the run, a throw-away test account that was deleted afterwards). (1) Slip "MEDIAMARKT 12.499,00 TL, TAKSIT SAYISI: 6" (10 Ekim): the review came **pre-filled with Taksitli = 6 taksit**, saved, Harcamalar showed ONE purchase (12.499,00 TL, TAKSİT badge). (2) Card list with rows `Taksit 2/6` (15 Kasım) and `Taksit 1/6` (15 Ekim): the review showed **TAKSİT 2/6 / 1/6** and "Taksit 2/6 → MediaMarkt alışverişine bağlanacak"; saved: still 1 purchase and the same total, **Taksitler** showed 2.083,17 x 5 and 2.083,15 for Nisan 2027, payments 1 and 2 "Bankada görüldü", the others "Bekleniyor", remaining 8.332,66 TL; the detail listed the plan with the dots and the legend. (3) A row `Taksit 2/6` of Teknosa 1.000,00 TL with no receipt: "→ tahmini alışveriş oluşturulacak", saved: a **6.000,00 TL purchase dated 18 Ekim** (row 18 Kasım minus one month); then the Teknosa slip (6.000,00 TL, 18 Ekim, 6 taksit): "Bu fiş mevcut bir harcamayla eşleşti ve birleştirildi." and the list showed Teknosa 6.000,00 TL with the TAKSİT badge and **no TAHMİNİ**, the total counted it once. (4) Manual Arçelik 3.600,00 TL with Taksitli = 6, then a card row `ARCELIK 600,00 TL` without a marker: the review said "Bir taksit olabilir (Arcelik · 6 taksit): kaydedince sorulacak", saving opened **"Bu bir taksit olabilir mi?"** with the two records, **Bağla**: no new purchase (the total unchanged) and the schedule showed the row as payment 1. (5) The two P09 flows that only had widget tests: a **manual entry matching a bank row** (Örnek Kırtasiye 120,00 TL, same day) -> "Bu harcama mevcut bir kayıtla eşleşti ve birleştirildi." with Geri al, still 7 purchases and the same total; and the **"Aynı harcama olabilir mi?" question on the receipt screen** (a receipt dated one day after the saved bank row) -> **Birleştir** -> one purchase, the total unchanged.
  - **Found on the emulator and fixed**: the purchase detail crashed ("Duplicate keys found: evidence_bank") when a purchase had two bank rows. Now one evidence chip per kind ("Banka (2)"), the detail's evidence carries `is_installment_payment` / `installment_seq` / `installment_count`, and installment payments are not listed under "Birleşmiş kayıtlar" (no **Ayır**, see P-077). Widget tests added for both.
  - Seen there, not caused by P10: the one-row card list gave OCR garbage again (the same list with three rows read perfectly); the Gemini connection of this PC dropped for minutes (the app said "okunamadı", **Tekrar dene** worked); on the emulator the "Geri al" snackbar stayed longer than its 10 seconds and covered the Kaydet button of the next screen until it was swiped away (the cause was not investigated; the real phone should be checked); the read-failure text of a bank screenshot says "Fiş şu an okunamadı" (P08 wording, not changed).
- Known gaps / follow-ups:
  - **Postponed by the owner on 2026-11-25** (no Android phone at the moment): the real-statement check below and the real-phone checks; tracked as DECISIONS O-005, the installment month logic is not changed until then.
  - **Which month is "payment 1"?** The first due month is the month after the purchase (spec 8.1) and is not moved by the bank rows. In the run above the rows dated Ekim / Kasım of a 10 Ekim purchase appeared as the payments of Kasım / Aralık. The matcher accepts both readings and the API takes `first_due_month`, but the app has no editor for it. **Please check with two real months of your Garanti / Akbank statements** whether the row date is the month charged or the purchase date (Kuveyt prints the purchase date on every row: confirmed from your data, handled). Options for a later phase are in DECISIONS P-074.
  - Interest: a purchase whose bank rows differ more than about 2 % from receipt total / n cannot merge with its estimated purchase on its own; set the plan's total payable first (P-075).
  - A bank row that is a payment cannot be separated again ("Ayır" is not offered; the API answers `NOT_MERGED`). Delete the purchase or cancel the plan instead.
  - Not built (out of scope in the phase file): automatic cancellation detection, interest beyond `total_payable - total`. Notifications for the last installment are P13.

### 2026-11-23 — P09 follow-up: the receipt picture follows the receipt
- P09 CI on `main` was green (`6719f92`, `733e7b5`, `b8f3f8f`); P09 stays ✅.
- Done: after **Geri al** or **Ayır** the receipt / invoice picture now moves to the purchase of the receipt (`DocumentRepository.move_record_pictures`, called from `MatchService.unmerge`; rule and limits in DECISIONS P-071). Removed from the known gaps of P09.
- Tests added: backend **+4** (`tests/api/test_matches.py`): picture goes with the receipt after Geri al; stays with the receipt when the bank row is separated; follows the receipt when the receipt was the first record; other documents (warranty) stay. `ruff` clean.

### 2026-11-22 — P09 CI confirmed
- CI run on `main` (`6719f92`): jobs `backend` (1147 tests on a fresh PostgreSQL, fake provider only) and `mobile` (575 Flutter tests) both green. The emulator end-to-end run was done on 2026-11-23 (see the entry below), so P09 is closed. CI on `main` (`733e7b5`, the commit that records the emulator run): `backend` and `mobile` green again.

### 2026-11-22 — P09 Matching engine 1:1 (done; emulator end-to-end run on 2026-11-23)
- Done:
  - **The scorer is pure** (`backend/app/matching/features.py`): amount (50, linear to 0 at a 2 % relative difference), date (20 / 12 / 5), merchant (20 x similarity, alias hit = 1.0, else `token_set_ratio`), time (10, 5 minutes full, 0 at 60), missing features renormalised (`score = earned / available_max x 100`). Symmetric, so the order of arrival never changes a score. `MatchFeatures.as_json()` is stored as `match_decisions.features_json`; its 17 keys are documented in the module docstring and versioned (`baseline-v1`) because P15 trains a logistic regression on exactly them (`merchant_token_sort_ratio` is stored but not scored, to measure the "KAHVE" / "KAHVE DUNYASI" subset problem).
  - **Candidates** (`candidates.py`): same user, not deleted, PURCHASE, at most 3 days and 2 % away, and **no confirmed observation of the same source** (this is why two identical coffees from the bank stay two purchases).
  - **Decision** (`engine.py`, pure): one candidate >= `MATCH_SUGGEST` that also reaches `MATCH_AUTO` -> merge with undo; otherwise (also with several strong candidates) -> a suggestion and **no purchase is created until the user answers**; else a new purchase. The thresholds are settings (`MATCH_AUTO=95`, `MATCH_SUGGEST=70`, `MATCH_RECORD_MIN=50`, validated to be ordered, in `.env.example`), a test proves the same pair is merged, asked or ignored depending only on them. Every candidate >= 50 is stored in `match_decisions` with its features (chosen one AUTO_ACCEPTED / PENDING, the others REJECTED = "not this one", a negative example for P15). **Installment rows** (`k/n` marker, or `installment_count > 1`) are deferred before any scoring: `engine.defers_to_installments` is the hook for P10 (tested).
  - **Merge and unmerge** (`match_service.py`, `merge.py`): QR > receipt > bank > manual wins the merchant, category, date, time and total (a lower source stays evidence; the bank amount is kept on the observation). `match_decisions.merge_snapshot` (migration 0005, kept apart from `features_json`) holds the purchase before, the incoming record and the result, so "Ayır" gives back exactly two purchases, field by field and without undoing what the user edited after the merge; the decision becomes `UNDONE`.
  - **Where it runs**: receipt / QR confirm, bank rows (`confirm-batch`: `created` / `merged` / `suggested`), manual entries, and a **read-only preview** on every bank row of the import review (`match`: AUTO or SUGGEST; nothing is stored for a preview).
  - **API**: `GET /matches?decision=PENDING`, `POST /matches/{id}/accept`, `POST /matches/{id}/reject` (creates the purchase from what the user reviewed), `POST /transactions/{id}/unmerge`. `confirm` and `POST /transactions` answer 201 with `outcome` CREATED / MERGED (+ `match`) or **202** `{outcome: SUGGESTED, matches}`. New error codes `MATCH_NOT_PENDING`, `MATCH_NOT_AVAILABLE`, `NOT_MERGED`. Every endpoint is user-scoped (404 for another user's decision, purchase or observation).
  - **Mobile**: the question sheet ("Bu işlem daha önce eklediğin Migros fişiyle aynı olabilir. Birleştirilsin mi?", the two records side by side; several candidates = one "Bununla birleştir" each), the **Geri al** snackbar after an automatic merge (receipt, bank import, manual entry; it outlives the screen), "Eşleşti" / "Olası eşleşme" badges and a hint line on the bank import rows, **Ayır** per record in the purchase detail ("Birleşmiş kayıtlar"), and a banner "N eşleşme önerisi bekliyor" on Harcamalar for questions that were closed unanswered. There is no Figma frame for these: they use the existing tokens (`MatchBadge` is built like `ReviewBadge`; the "EŞLEŞTİ" badge the brief mentioned did not exist in the code).
- Tests added: backend **1147** (was 1033): 51 feature tests, 21 decision tests, 21 engine scenarios (the anonymised P08 bank fixtures with synthetic receipts that correspond to some of their rows: ±1 day, missing time, different spellings; negatives: identical coffees, same amount at another merchant, 4 days apart, 3 % apart in amount, another user's purchase, same source twice, installment rows, order independence, precedence QR > receipt > bank > manual, unmerge, thresholds from the settings, the preview), 21 API tests (accept, reject, conflicts, deleted purchase, isolation); Flutter **575** (was 543). FakeProvider only.
- Checks run on 2026-11-22: `ruff check`, `ruff format --check`, `pytest` (1147 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (575 passed).
- **Finding for P15 (measured by the unit tests, not an estimate).** With the spec 7.3 weights, amount + date alone are 70 of the 90 available points when the bank row has no time, so a **same amount, same day, unrelated merchant** pair scores **85.19**: inside the suggestion band, never automatic. The user answers "Ayrı kalsın" and that answer is stored as a REJECTED decision, i.e. exactly the negative example the logistic regression needs. If the evaluation shows too many such questions, a merchant gate (for example no suggestion below a minimum merchant similarity) is the first thing to try; it is not in the spec and was not added.
- Manual test steps for the owner: README §3.2.7.
- **Checked on the emulator on 2026-11-23** (debug build with migration 0005, real backend, real Gemini; the emulator had hung, the owner asked me to restart it; synthetic card lists drawn for the run and the synthetic receipts `receipt_market.jpg` and `receipt_a101_indirim.jpg`, a throw-away test account that was deleted afterwards): (1) a card list with four rows saved: **two identical coffees stayed two purchases** (4 purchases, 545,30 TL); (2) the market receipt for the 270,30 TL row, bank row first: **"Bu fiş mevcut bir harcamayla eşleşti ve birleştirildi." with Geri al**, still 4 purchases and the same 545,30 TL, the merged purchase showed the receipt's merchant and category; (3) **Geri al** → "Birleştirme geri alındı.", 5 purchases, 815,60 TL (the two); (4) the A101 receipt first, then a bank row one day later: the review showed **"Olası eşleşme"** and "Kaydedince sorulacak …", saving opened **"Aynı harcama olabilir mi?"** with the two records side by side, **Birleştir** → one purchase (total unchanged by the bank row), the detail listed **Birleşmiş kayıtlar** (Fiş 344,35 and Banka 344,35, each with **Ayır**); (5) **Ayır** on the bank record → "Kayıtlar ayrıldı: iki ayrı harcama var.", the detail kept only Fiş, a separate bank purchase appeared (9 purchases, 1.696,30 TL); (6) a bank row two days after the receipt, sheet closed without answering → purchase list banner **"1 eşleşme önerisi bekliyor"** (the waiting row is not counted), tapped → same sheet → **Ayrı kalsın** → "Ayrı bir harcama olarak kaydedildi."; (7) a bank row on the receipt's own date arriving after it: the review showed the green **"Eşleşti"** badge ("Mevcut harcamayla birleşecek"), saving said "2 harcama kaydedildi, 1 satır mevcut harcamayla birleşti." with **Geri al**, the total counted the A101 purchase once (2.445,65 TL) and Geri al brought the separate purchase back (14 purchases, 2.790,00 TL). Not seen on the emulator: a manual entry matching a bank row (widget tests only), the question for a receipt (the receipt review), and **no real phone**.
  - Seen there: a one-row card list gave OCR garbage (the same list with three rows was read perfectly), unrelated to matching; the receipt picture stayed on the first purchase after "Geri al" (fixed afterwards, see the follow-up entry above); a bank row identical (merchant, amount, date) to an earlier one is a P08 duplicate and gets no match preview.
- Known gaps / follow-ups:
  - The receipt image is uploaded to the purchase the receipt was merged into; after "Geri al" / "Ayır" it now moves with the receipt (P09 follow-up, no longer a gap). A question left unanswered deletes the kept image (the receipt itself stays pending and can still be answered from Harcamalar).
  - Unmerge is for 1:1 merges (exactly two records). Installment purchases with several payments are P10.
  - Merging is by the single best candidate rule of spec 7.4; the user is asked for one waiting record at a time.
  - A merged purchase keeps its payment type and note; only merchant, category, date, time, total and (when known) channel come from the higher source.

### 2026-11-22 — P08 CI confirmed
- CI run on `main` (`68b71e9`): jobs `backend` (1033 tests on a fresh PostgreSQL, fake provider only) and `mobile` (543 Flutter tests) both green. P08 is closed.

### 2026-11-22 — P08 Bank screenshot import (done locally; CI confirmed in the entry above)
- Done:
  - **Decisions** (D-013, D-014; implementation choices P-061…P-064 in DECISIONS.md): supported banks **Garanti BBVA** (folders `garanti` + `bonus`, Bonus is Garanti's card brand), **Kuveyt Türk**, **Akbank**, each with its own prompt hints (`prompts/banks/*.md`); **QNB and Ziraat** have no hints and are the held-out "unseen bank" set (kept for P15 evaluation E1). POS slips are one row; current-account screens are refused; card-bill payments are "Kart ödemesi" and never saved; refunds stay observations "possible refund" (P12); loyalty-point and 0,00 TL rows are dropped.
  - **On-device privacy first**: a check of the real screenshots found 7 kinds of leaks in the masked text (balance and statement lines, account numbers, transfer parties, first card digits, slip name lines, an OCR spelling of "Bakiye"); `PiiMasker.mask(bank: true)` now covers all of them (only the kinds were reported, never the values). The bank screenshot image never leaves the phone and is never kept (a test checks the source for upload and retained-image code).
  - **Backend**: `POST /extract/bank-screenshot` {masked_text, bank_hint?, capture_date} → screen check (account screens: `BANK_SCREEN_NOT_SUPPORTED`) → `AIProvider.extract_bank_rows` (Gemini + Fake) with `bank_rows.v1.md` + the bank's hints → **deterministic validation** (`ai/bank_validation.py`: the amount must be printed in the text and in TL, the sign gives the direction, Akbank's inverted sign, payments set aside, refunds flagged, headers/totals/points/zero dropped, a date the model made up is dropped because it must appear in the text) → `date_resolver.py` (Bugün/Dün/weekday/`12 Kasım`/`12.11`/`12/11/2026`, never in the future, 2 Jan + "30 Aralık" = previous year) → `installment_marker.py` (8+ variants) → merchant and category suggestions (no AI per row) → fingerprint (spec 7.2; identical rows in one screenshot get an occurrence number) → `BANK_SCREENSHOT` observations `PENDING_REVIEW` or `DUPLICATE`. `POST /observations/confirm-batch` {ids, edits} creates purchases for the selected debit rows (credits stay observations). Masked text of the first stored row is nulled after 30 days at startup (`services/retention.py`). **The LLM computes nothing**: it copies text; amounts become kuruş in Python.
  - **Mobile**: keyword `BankDetector` (garanti / kuveyt / akbank; other banks mean no hint), **Banka ekran görüntüsü** screen: "Banka" chip to change the bank (re-reads the text), one card per row (merchant, date, amount, category, installment chip `1/3`, "KONTROL ET" on weak fields, "Tarih okunamadı" blocks saving until a date is typed), select / deselect all, edit sheet, sections "Olası iadeler", "Daha önce eklenmiş", "Atlanan satırlar", "Seçilenleri Kaydet". Bank screenshots no longer open the P04 debug panel (still reachable by the debug link).
  - **Manual real-model run** (`ai/experiments/run_bank_extract_manual.py`; masked text only; reads the git-ignored `ai/datasets/bank_masked` and `bank_expected`).
- Tests added: backend **1033** (was 764): date resolver, installment markers, validation, 19 sanitized fixture sets (only masked or synthetic text, same layouts), provider and retention, API (extract, duplicates, confirm-batch, cross-user 404); Flutter **543** (was 467): detector, models, import screen (rows, refunds, duplicates, skipped, bank change, edit, save, errors, no upload of the image), masker bank rules. FakeProvider only.
- Checks run on 2026-11-22: `ruff check`, `ruff format --check`, `pytest` (1033 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (543 passed).
- **Accuracy with the real model** (`gemini-3.5-flash-lite`, end to end: the owner's masked OCR text, OCR mistakes count as mistakes, 2026-11-22):

  | | screenshots exactly right | row recall | row precision | date ok | installment ok | payments/points imported |
  |---|---|---|---|---|---|---|
  | **Supported banks** (Garanti/Bonus, Kuveyt, Akbank; 16 screenshots) | 12/16 (75 %) | 52/55 (94.5 %) | 52/53 (98.1 %) | 50/52 | 50/52 | 0 |
  | **Unseen banks** (QNB, Ziraat; 2 screenshots, no hints) | 1/2 (one run: 0/2, the model is not deterministic) | 5/7 (71 %) | 5/5 (100 %) | 5/5 | 5/5 | 0 |

  Both account screens were refused. Misses: Akbank POS slips (date and installment garbled by OCR), one Akbank row cut off at the bottom, Kuveyt `1.605,o0` (letter o in the amount, dropped, shown under "Atlanan satırlar") and one amount OCR-read as `3.014,39` instead of `3.014,89`, QNB: one or two rows missing and merchant names garbled by OCR (`Asil Kart`, `Ek Kart- ka`). The small sample (18 screenshots from one person) means these percentages are only indicative; the real evaluation is P15.
- **Checked on the emulator** (debug build, real backend and real Gemini, all 19 of the owner's screenshots pushed to the emulator gallery and shared to the app; nothing uploaded except masked text): the bank was detected for Garanti/Bonus, Kuveyt and Akbank (QNB and Ziraat: "Diğer banka"); row counts, amounts, dates and installment chips were compared with each screenshot: Garanti/Bonus 04–11 all as expected (04 and 05 are account screens: "Bu ekran kart hareketi değil"; 09 has one possible refund), Kuveyt 12, 13, 14, 16, 17 as expected (refunds under "Olası iadeler"), Kuveyt 15 and Akbank 01, 02, 03 as in the list above, Ziraat 2/2, QNB 4/5. **Save**: screenshot 06 → "5 harcama kaydedildi." and the five purchases (2.878,57 TL together) are in Harcamalar. **Duplicate**: screenshot 07 (identical to 06) → all rows under "Daha önce eklenmiş (5)", none selectable. Found there and fixed: the text "Harcama satırı bulunamadı" was shown for a screenshot of only known rows (now "Yeni harcama yok"), the İptal button was full width (now a text button). The two fixes were covered by widget tests; **the final debug build with those two fixes was not reinstalled on the emulator**.
- Manual test steps for the owner: README §3.2.6.
- Known gaps / follow-ups:
  - **Real phone not tried** (emulator only). Owner check: import 3 real screenshots from each bank and compare with the bank app.
  - OCR mistakes reach the user as wrong digits or dropped rows (the amount must be printed in the text, so a letter in an amount drops the row instead of guessing): the user sees them in "Atlanan satırlar" or fixes them in the edit sheet. Akbank POS slips usually come without date and installment ("Tarih okunamadı" until the user types one).
  - Model choice: tests ran on `gemini-3.5-flash-lite` (the default of `AI_MODEL_EXTRACT`). A larger model reads the Garanti lists more reliably (list misalignment seen with flash-lite); the owner can switch with the environment variable and rerun the manual script, quota allowing.
  - Every bank row gets the category "Diğer" for now (no AI per row; merchants not in the seed list have no default); the user can set it in the edit sheet. Matching with receipts is P09, installments P10, refunds P12.
  - The 19 fixture sets are built from masked texts (names, amounts and dates changed by a sanitizer) and synthetic text in the same layouts. `qnb_1` and `ziraat_1` are such sanitized copies, used only to check that these banks are read **without** a hint; the unchanged masked texts stay git-ignored (`ai/datasets/`) and are reserved for the P15 evaluation.

### 2026-11-19 — P07 CI confirmed
- CI run on `main` (`67bf62c`): jobs `backend` (764 tests on a fresh PostgreSQL, fake provider only) and `mobile` (467 Flutter tests) both green. P07 and Milestone M1 are closed.

### 2026-11-19 — P07 Receipt review flow, manual entry, documents (Milestone M1; done locally, CI confirmed in the entry above)
- Done:
  - **Backend**
    - `POST /observations/{id}/confirm` (edited merchant, date, time, total, category, channel, note, items, `remember_category_for_merchant`): creates a NEW `PURCHASE` transaction, links the observation as `CONFIRMED`, saves a user category rule when asked. `installment_count > 1` only sets `payment_type = INSTALLMENT` (P10 does the rest). **No matching** (P09). `POST /observations/{id}/reject`, `GET /observations?status=PENDING_REVIEW`.
    - Transactions: `GET /transactions` (date range, category, merchant, text search, limit/offset; answers also `count` and the net `sum_minor` of everything that matches), `GET /transactions/{id}` (evidence + items in receipt order + documents), `PATCH`, soft `DELETE` (also deletes its documents), `POST /transactions` (manual: a `MANUAL` observation + the transaction). Money is `*_minor` integers in these APIs.
    - Documents: `StorageBackend` + `LocalStorage` (`STORAGE_ROOT/users/<user_id>/<uuid>`), `POST /documents` (multipart; type found from the file's first bytes, jpeg/png/pdf only, 10 MB, sha256), `POST /documents/{id}/access-token` (5 minutes, bound to document and user, a different token type from the login token), `GET /documents/{id}/content?token=`, `DELETE`. Deleting the account also deletes the files.
    - Migration `0004`: `receipt_items.position` (items were returned in random order).
  - **Mobile**
    - **Review screen** (Figma "02 · Fiş Kontrol"): custom app bar, receipt card, banner ("N alan kontrol bekliyor" / all verified), the fields card (merchant, date + time, total, category sheet with 13 options, "Nereden alındı?" segmented control), green check on verified fields, "KONTROL ET" badge and warm background on MEDIUM/LOW ones (editing a field clears its flag), collapsible items card with editing and the "do the items add up to the total" line (same tolerance as the server), "Vazgeç" / "Kaydet".
    - Reading state (up to a minute, can be cancelled). If the receipt cannot be read (`EXTRACTION_FAILED`, `EXTRACTION_REJECTED`, `QR_INVALID`, no network, AI reading switched off) the same form opens empty with a notice and is saved as a manual purchase (the picture is still kept).
    - "Bu mağaza için hep böyle olsun mu?" is asked **before** the confirm request when the category was changed; the answer travels with it.
    - "Fiş görsellerini sakla" now works: the capture pipeline keeps a privacy-cleaned JPEG (upright, at most 2000 px, no EXIF/GPS) or the original PDF in the temporary folder; after the purchase is saved it is uploaded (one retry) and deleted. A failed upload keeps the purchase and says so. **A bank screenshot is never kept** (a pipeline rule, tested).
    - **Vazgeç / back** asks, rejects the observation on the server and deletes the kept picture.
    - **Harcamalar**: list grouped by day, category filter, date-range filter, search, count and total of the filtered result, pull to refresh, "Daha fazla göster". **Detail**: amount, category, evidence chips (Fiş / e-Fatura / Banka / Manuel), items, stored picture or PDF first page loaded with an access token, full-screen viewer with zoom, edit (same form as manual entry), delete with confirmation. **Manuel Harcama** form (merchant, amount, date, time, category, channel, note); also opened by the "+" in the list header.
    - Bank screenshots still open the P04 "Okunan bilgiler" screen (P08); a debug link on the review screen opens it for receipts too.
- Tests added: backend **764** (was 636): documents (upload types and size, hash, token expiry, token for another document or user, deleting), observations (confirm / reject / list, rule, installment flag, double confirm, validation), transactions (filters, search, pagination, soft delete, manual, patch), cross-user isolation (404) for **every** new endpoint, migration, account deletion; Flutter **467** (was 382): review form and flags, money parsing, review screen (badges, banner count, editing clears flags, sum check, "hep böyle" dialog, save, errors, Vazgeç, manual fallback for each error), review controller with real files (upload, retry, deletion), pipeline keeping rules, list / detail / manual screens. FakeProvider only, no real AI call in any test.
- Checks run on 2026-11-19: `ruff check`, `ruff format --check`, `pytest` (764 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (467 passed).
- **Checked on the emulator** (debug build, real backend with migration 0004, real Gemini, synthetic receipts): gallery market receipt → review (one field flagged, items add up) → category changed → "hep böyle" yes → saved → appears in Harcamalar with the paperclip → detail shows the picture; the **same receipt again** came back auto-categorised, all fields verified, green banner; shared `einvoice_qr.pdf` → "e-Fatura PDF" card, channel Online, saved with the e-Fatura chip, the PDF's first page shown and opened full screen; a failed reading (the machine briefly lost DNS) opened the manual form and saved with the picture; manual entry; Vazgeç rejected the observation on the server and left no file in the app's temporary folder. Found there and fixed: the text fields showed an inner border (the global input theme), the viewer's back arrow was invisible on black. **Not checked on the emulator**: editing and deleting a purchase (widget tests only), a PDF **with** several pages.
- Manual test steps for the owner: README §3.2.5.
- Known gaps / follow-ups:
  - **Real phone / camera not tried** (no phone was connected; the emulator camera is not a real receipt). Owner check: photograph 5 real receipts with "Fiş Tara", fix one wrong field each time and add up the list by hand.
  - No matching yet (P09): the same receipt added twice makes two purchases. The Home tab is still the P03 placeholder (P11).
  - `merchants` has no owner column, so a merchant created at confirm is global; its name is only reachable through the creating user's private alias, and the name shown on a purchase is the text the user confirmed (P-056). The seller tax number of a QR invoice is not saved as an alias (the number is not stored, P-047).
  - A receipt closed with the app killed mid-review stays `PENDING_REVIEW` on the server (listable with `GET /observations`); the temporary picture is cleared at the next start. Cancelling while the server is still reading leaves the same pending observation. A failed picture upload cannot be repeated later (no "add picture" screen yet).
  - Category colours are provisional (6 from the Figma palette plus 7 derived, P-059); the list, detail and manual screens have no Figma frames and were built from the same tokens and components (DESIGN_TRACK rows 2 and 9).
  - Sharing a file with a `file://` address from `/sdcard` (the adb way) is refused by Android; real shares use `content://` and work (P04). For the emulator check the PDF was shared from the app's own folder.

### 2026-11-19 — P06 CI confirmed
- CI run on `main` (`961b3f5`): jobs `backend` (636 tests, fake provider only) and `mobile` (382 Flutter tests) both green. P06 is closed.

### 2026-11-19 — P06 e-Invoice QR, merchant normalisation, categorisation (done locally; CI confirmed later the same day)
- Done:
  - **GİB QR (`backend/app/qr/gib_qr.py`)**: tolerant parser (case-insensitive keys, JSON object or text, amounts as numbers or text with dot or comma, several date formats, unknown keys ignored). `odenecek` is the total, `vergidahil` the fallback, `tarih` the date, `ettn` the `external_id`; the buyer's `avkntckn` is dropped again on the server; only whitelisted fields are saved, the seller's tax number is only used for a lookup. The phone keeps recognising the QR and removing the buyer's number (P04): nothing is duplicated (P-047).
  - **`POST /extract/einvoice-qr`** `{qr_payload, masked_text?, capture_date}`: observation `source=EINVOICE_QR`, QR fields HIGH, fingerprint from the ETTN. A QR-only invoice makes **no AI call** and needs no consent; with the invoice text and the consent the AI adds merchant name and items (the QR keeps total and date). Errors `QR_INVALID`, `EXTRACTION_REJECTED`, `TEXT_TOO_LARGE`; shares the 20/min limit (P-048).
  - **Merchant normaliser (`app/matching/merchant_normalizer.py`)**: spec 5.6 steps 1-5 as pure functions plus repository calls: cleaning (legal words, store numbers, trailing city, `.COM`), alias lookup (user before global, Turkish and ASCII spelling), rapidfuzz with a guard against subset matches, otherwise a NEW proposed name. No merchant row is created while reading a receipt (P-049, P-050).
  - **Categorisation**: user rule > merchant default > `classify_category` (Gemini enum answer / Fake) > OTHER (P-051). Marketplaces (default OTHER) ask the AI when there are items. A failure never fails an extraction.
  - **Both endpoints** store `extraction_json.suggestions` and return `suggestions {merchant, category}`.
  - **Mobile**: `ExtractionApi` picks `/extract/einvoice-qr` when the capture has a GİB QR, else `/extract/receipt` (only with the local AI consent); a debug-only "Sunucuya gönder (debug)" panel on the result screen shows the server's answer (P-052).
  - `ai/experiments/make_synthetic_samples.py` also makes `einvoice_qr.pdf`, a synthetic e-Archive invoice with a QR code (made-up buyer TCKN inside the QR and printed on the page).
- Tests added: backend **636** (was 438): `test_gib_qr.py` (58 cases: amounts, dates, malformed JSON, privacy), `test_merchant_normalizer.py` (85 cases, 40 real-looking names incl. all the phase's examples, user aliases, cross-user isolation), `test_categorization.py` (19: precedence, consent, failures), `tests/api/test_extract_einvoice.py` (QR-only = zero AI calls, consent, privacy of the buyer number, errors, limits, suggestions), Gemini classification tests; Flutter **382** (was 355): endpoint choice, consent, error messages, the debug panel; the privacy guard now allows one explicit network file. FakeProvider only, no real AI call in any test.
- Checks run on 2026-11-19: `ruff check`, `ruff format --check`, `pytest` (636 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (382 passed).
- **Checked on the emulator** (debug build, real backend, real Gemini, synthetic invoice): sharing `einvoice_qr.pdf` found the QR on the phone ("e-Fatura QR kodu bulundu"), hid the name and the T.C. kimlik no, and "Sunucuya gönder" returned total 2499.00, date 2026-11-14, a TECHNOLOGY category chosen by the AI and the confidence per field. Two bugs found there and fixed: ML Kit read "İ" as "Ỉ" (the merchant name was not cleaned), and invoice lines add up to the amount before tax, so the items were rated LOW against the amount to pay.
- Manual test steps for the owner: README §3.2.4 (Swagger and emulator).
- **Seed review for the owner (O-004 in DECISIONS)**: nothing in `merchants_seed.csv` was changed. Risky categories: Decathlon (CLOTHING), books (EDUCATION vs D&R ENTERTAINMENT), pay-TV (BILLS vs streaming SUBSCRIPTION), Arçelik HOME vs other electronics TECHNOLOGY, Tchibo, App Store / Google Play. Risky aliases: `PARIBU` (a crypto exchange too), generic words `TOTAL`, `NERO`, `DAMAT`, `VATAN`, `MARTI`, `GAIN`, `FLO`, `MAVI`, `PEGEM`, `VALVE`, very short ones (`BP`, `LG`, `HM`, `HGS`...). Missing: Beko, pharmacies, cargo companies, classified sites, most utilities.
- Known gaps / follow-ups:
  - **No real e-Archive QR was tried**; only synthetic payloads. The real GİB QR layouts (field names, number and date formats) may differ per software vendor: bring a real one (owner check below) and add it to the tests.
  - The QR holds no merchant name: a QR-only invoice has merchant `LOW` and no category (OTHER, FALLBACK) until the text is read by the AI (consent) or the user names the shop in P07. Seller tax number -> merchant aliases (`VKN ...`) are looked up but nothing creates them yet (P07).
  - A NEW merchant is only a proposed name; P07 must create it when the user confirms (`MerchantRepository.create`) and show the "Bu mağaza için hep böyle olsun mu?" question that stores a user rule (`set_user_rule` exists, no UI).
  - Fuzzy matching and the generic-word risk: names that are a common word can match by exact alias (seed review). OCR spelling variants other than "Ỉ" may exist.
  - The category AI call adds a second AI call (about 2-10 s) for unknown merchants; the review screen must tolerate about 30-40 s in total.
  - The debug panel's AI-consent check uses the local switch only.
  - ~~CI for this phase has not run yet~~ → green on 2026-11-19, see the entry above.
- Manual check for the owner: scan the QR of a real e-Archive invoice from an online order (share the PDF to the app, press "Sunucuya gönder (debug)") and confirm date and total are exact.

### 2026-11-19 — P05 CI confirmed
- CI run on `main` (`d5d00a6`): jobs `backend` (438 tests on a fresh PostgreSQL, no API key, fake provider only) and `mobile` (355 Flutter tests) both green. P05 is closed.

### 2026-11-19 — P05 AI provider layer & receipt extraction (done locally; CI confirmed later the same day)
- Done:
  - **Provider layer (`backend/app/ai/`)**: `AIProvider` protocol and `get_provider()`; `GeminiProvider` (`google-genai`, constrained JSON output, 1 retry on invalid schema, back-off 1/2/4 s on 429 and 5xx inside one 30 s budget, model and key from settings, one log line per call with provider, model, prompt version, latency and token counts and never the content); `FakeProvider` (answers from fixtures by a hash of the text, used by all tests and `AI_PROVIDER=fake`); prompt `prompts/receipt_extract.v1.md` (copy exactly, null when absent, no arithmetic, Turkish receipt conventions); the other three provider methods raise `NotImplementedError`.
  - **Validation (`app/ai/validation.py`)**: every rule of spec 5.3 and the HIGH/MEDIUM/LOW levels of 5.4. The model returns strings; amounts, dates and times are parsed in code and must be found in the text. A missing date stays `null` (LOW), never guessed. An absurd total rejects the extraction. See DECISIONS P-040, P-044.
  - **`POST /api/v1/extract/receipt`** `{masked_text, capture_date, source}` → `{observation_id, extraction, confidence}`; saves a `PENDING_REVIEW` observation with items in kuruş, `extraction_json`, `field_confidence_json`, `masked_text`, the spec 7.2 fingerprint and the prompt version. 20 requests/min/user, 20 KB limit; errors `AI_CONSENT_REQUIRED` (403), `TEXT_TOO_LARGE` (413), `EXTRACTION_REJECTED` (422), `EXTRACTION_FAILED` (502); nothing is saved on those.
  - **AI consent enforced (the P04 known gap)**: `users.ai_consent` (migration 0003), `PUT /me/ai-consent`, 403 without it; the app sends the device's choice to the server at sign-in/start and has a new Settings switch "Yapay zekâ ile fiş okuma"; manual entry is not gated (P-041).
  - **13 synthetic masked receipts** with fake-model answers and hand-written expected results in `backend/tests/fixtures/receipts/` (Migros, BİM, A101 with a discount, restaurant with service charge, pharmacy, electronics with `TAKSİT SAYISI`, no date, items that do not add up, fuel, a future date, an invented total, an absurd total that is rejected, a merchant name below the header). Real receipt texts go to `ai/datasets/` later (git-ignored).
  - `ai/experiments/run_extract_manual.py` runs the real model on made-up receipts and prints results and latency.
- Tests added: backend **438 tests** (was 285): `test_validation.py` (67: every rule passing and failing + all fixtures), `test_gemini_provider.py` (22, with a stand-in SDK client: retry, back-off, time budget, logging without content, settings), `test_extraction_service.py` (15), `tests/api/test_extract_receipt.py` (every fixture end to end, 401/403/413/422/429/502, per-user quota, logs contain no receipt text), `tests/api/test_ai_consent.py`, `test_no_provider_leak.py` (ast import check). Flutter **355 tests** (was 345): consent sync and the Settings switch. All tests use `FakeProvider`; `conftest.py` forces `AI_PROVIDER=fake`.
- Checks run on 2026-11-19: `ruff check`, `ruff format --check`, `pytest` (438 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (355 passed).
- **Real Gemini (manual run, synthetic receipts, `gemini-3.5-flash-lite`)**: 5 receipts (Migros, BİM, restaurant, electronics with 6 installments, no date). Every answer that came back matched the hand-written expectation, all fields HIGH except the missing date/time (LOW, `null`). One run of the no-date receipt split "DOMATES 2 KG" into name "DOMATES" + quantity 2 (a sensible difference, not an error). Latency 2.2-12.8 s per receipt (average about 7-11 s; tokens about 1200 in / 200-320 out). Not every call succeeded: in the first run two receipts failed with a provider error (503 "overloaded") that was fine on the next try, and in the last run one hit the 30 s limit; the API answers `EXTRACTION_FAILED` then and the user enters the receipt by hand. Also tried end to end through the running Docker backend (register → 403 → consent → 200 in 7.5 s → delete account).
- Manual test steps for the owner: README §3.2.3 (Swagger), plus the manual run command there.
- Known gaps / follow-ups:
  - Only synthetic fixtures; **real receipt texts are not tried yet**. Extraction quality on real, messy OCR text is unknown until the owner's real masked texts are added under `ai/datasets/` (P15 measures it).
  - Gemini free tier: variable latency (2-13 s), occasional 503, a 30 s budget that is sometimes used up; the free tier may use submitted text for Google's product improvement (spec 14), so only synthetic text was sent. The free-tier daily limits are unverified (third-party pages only). `AI_THINKING_LEVEL=MINIMAL` looked faster once (3.7 s against 9.4 s) but was not measurable through the noise, so it is off.
  - The mobile app does not call the endpoint yet (the review flow is P07); it only syncs and enforces the consent. P07 must show a progress state of up to about 30 s and the manual-entry fallback on `EXTRACTION_FAILED` / `AI_CONSENT_REQUIRED`.
  - A device that declined on the consent screen switches the server's copy off at sign-in, even if another device had accepted: the latest choice on the signing-in device wins.
  - The fingerprint uses only the first step of merchant normalisation; P06/P09 may recompute it. Duplicate detection (P09) does not exist yet: the same receipt twice makes two observations with the same fingerprint.
  - Discount lines are not stored as items (the database has no negative amounts); they only count in the sum check.
  - `AI_PROVIDER=fake` works from the source tree only (the Docker image does not contain the test fixtures).
  - ~~CI for this phase has not run yet~~ → green on 2026-11-19, see the entry above.

### 2026-11-19 — P04 CI confirmed
- CI run on `main` (`8f35836`): jobs `backend` and `mobile` both green (the mobile job runs `build_runner`, `flutter analyze` and the 345 Flutter tests on GitHub's runner; the emulator test is not part of CI). P04 is closed; the real-phone camera check stays open under known gaps.

### 2026-11-19 — P04 On-device capture: OCR, QR, PII masking, share (done locally; CI confirmed later the same day; verified on the emulator, no real phone)
- Done:
  - **Pipeline (`features/capture/data/capture_pipeline.dart`)**, entirely on the phone and offline: image or PDF (first 2 pages via `pdfx`) → resize to a 2000 px long edge + EXIF rotation into a new metadata-free JPEG → GİB QR (ML Kit barcode, only a GİB invoice QR is kept, buyer `avkntckn` removed) → ML Kit text recognition (Latin, text lines joined in reading order: a name and its price on the same band become one row) → PII masking → `CapturePayload {kind, masked_text, qr_payload?, capture_date, source}`. Nothing is uploaded and no image is stored (P07); every temporary image is deleted when processing ends and the temp folder is cleared at the next start.
  - **PII masker (`core/privacy/pii_masker.dart`)** with all spec 15.1 rules: IBAN, Luhn card numbers (also partly hidden), TCKN with checksum, phones, e-mails, balance/limit/account lines (whole line), names after Sayın / Ad Soyad / Kart Sahibi / Müşteri (+ Hesap Sahibi, see P-035). Turkish-aware (İ/ı/ş folding, length-preserving), biased toward masking, returns counts only.
  - **Screens:** Fiş Tara (live preview, guide frame, shutter; permission denied / no camera / error states with a way to the gallery), Galeriden Ekle and Banka Ekran Görüntüsü (system photo picker, no permission), a "Bu bir ne?" sheet (receipt or bank screenshot) for gallery and shared files, and **Okunan bilgiler** (masked text, how many items of each kind were hidden, QR found, and in debug builds the original text under it with a warning). Share sheet: images and PDFs (`SEND`/`SEND_MULTIPLE` intent filters); shared files wait in an app-wide inbox if you are still signed out.
  - Android: camera permission (camera not a required feature), `launchMode=singleTask`, `compileSdk 37` (needed by `receive_sharing_intent`), Flutter deep linking switched off (P-036).
  - `ai/experiments/make_synthetic_samples.py` makes six SYNTHETIC samples (receipt, rotated receipt, receipt with GİB QR, bank screenshot, 2-page PDF, an image without text) into the git-ignored `ai/datasets/synthetic/`. No real receipt or bank screenshot was used or committed.
- Tests added (**345 Flutter tests**, was 192): `pii_masker_test` (84 cases incl. false positives: totals, dates, times, seller tax numbers, 11-digit numbers failing the TCKN checksum, "MÜŞTERİ NÜSHASI"), `gib_qr_parser_test` (23), `reading_order_test`, `image_preprocessor_test` (scaling, EXIF, no metadata), `capture_pipeline_test` (fakes: masking, QR, PDF, errors, files deleted also on failure, original text only when debug asks), `capture_screens_test` (gallery, bank, kind sheet, picker cancel/error, result states, share at start / while running / while signed out, camera states), `privacy_guard_test` (no logging and no network code in `core/ocr`, `core/privacy`, `features/capture`; the original text is kept only for debug), and the theme-token guard still passes. Widget tests use a fake pipeline; no real LLM anywhere.
- Checks run on 2026-11-19: `ruff check`, `ruff format --check`, `pytest` (285 passed, Docker database running), `flutter analyze` (no issues), `flutter test` (345 passed).
- **Verified on the Android emulator** (Medium Phone API 37, synthetic samples only):
  - `integration_test/capture_e2e_test.dart` with the REAL ML Kit, PDF and image code: 6/6 pass (receipt text read and masked; EXIF-rotated photo read upright; GİB QR found with the buyer TCKN absent; bank screenshot IBAN/balance/card/holder masked; 2-page PDF read; picture without text gives "no text"). It also passes **in airplane mode** (the test waits until the network is really gone before it reads anything): the phase works offline.
  - By hand in the real app: gallery → kind sheet → masked result; bank screenshot; **share** a picture and a PDF with `adb` share intents and from the emulator's **Files app → Share → ReceiptBox AI** (while running, from a cold start, and while signed out: offered after login); camera permission denied screen, live preview (emulator virtual scene), shutter, "no text" result and retry.
  - The throw-away test accounts were deleted again; the dev database only holds `ebru@test.com`.
- Manual test steps for the owner: README §3.3 "Capture on the emulator (P04)".
- **Code-review note (acceptance: original text never persisted or sent):** the unmasked OCR text is created in `OcrService.readText` and consumed in `CapturePipeline.process`, which masks it immediately. It is not written to disk, SharedPreferences or logs (no `print`/`debugPrint`/`log` in the guarded folders, enforced by a test), not sent anywhere (no network package in those folders, enforced by a test, and no upload exists in P04), and `CaptureResult.debugOriginalText` is only filled when `kDebugMode` is true (a release build drops it after masking; the result screen shows it only in debug builds). In debug builds it stays in memory until the result screen is left (the flow state is reset then). Error messages shown to the user never contain image text. `allowBackup` stays off.
- Known gaps / follow-ups:
  - **Camera on a real phone is NOT checked (owner has no phone connected). Manual test for later:** on the phone run the app, (+) → Fiş Tara, allow the camera, photograph a real receipt held inside the guide frame (also a long, curved thermal receipt and a poorly lit one), and compare the masked text with the original in the debug view. The code path (preview, capture, pipeline) is the same one the emulator camera and the gallery use, but autofocus, low light and the phone's native resolution are untested.
  - **OCR quality on real receipts is not measured.** Only synthetic images were used, so the masker's real-world recall (names especially: it is a heuristic) and OCR mistakes (for example ML Kit read "ŞTİ" as "ŞTỈ" with a combining dot, "SÜT" as "sÜT") are unknown until the owner's manual check with real receipts (phase file, "Manual check for the owner": 10 receipts and 2 bank screenshots).
  - `pdfx` applies the old Kotlin Gradle plugin; Flutter warns that future versions will refuse it (the build works today). Revisit when a newer `pdfx` exists.
  - `receive_sharing_intent` crashes the app if another app shares a `content://` file without granting read access (it throws inside the plugin); normal share sheets always grant it. Only the first of several shared files is read; PDFs: first 2 pages only.
  - `capture_date` for a shared file is the copy's modified time (see P-038). The gallery picker's file time is used when Android provides it.
  - On this emulator the photo picker needed a "Done" tap after choosing a picture; real phones may select straight away.
  - Images are not kept after reading (storing receipt images is P07); the "Fiş görsellerini sakla" setting has no effect yet. The AI consent value is now enforced (P05).
  - The first Gradle build after adding the plugins took about 14 minutes on this PC; later builds take 1–2 minutes.
  - ~~CI for this phase has not run yet~~ → green on 2026-11-19, see the entry above.

### 2026-11-16 — P03 CI confirmed
- CI run on `main` (`96553ae`): jobs `backend` and `mobile` both green (the mobile job runs `build_runner`, `flutter analyze` and the 192 Flutter tests on GitHub's runner). P03 is closed.

### 2026-11-16 — P03 Mobile app shell & auth (done locally; CI confirmed later the same day)
- Done:
  - **Theme (`mobile/lib/core/theme/`)** from the Figma "Direction v1" tokens read with the Figma connector: colors, type scale (Plus Jakarta Sans, bundled with its OFL licence), spacing, radii 8/12/16/24, component sizes, shadows, one `ThemeData`. Nothing else in `lib/` may contain a color or size: `test/theme_tokens_guard_test.dart` fails if it does.
  - **Bottom navigation** built from the Figma component `BottomNav` (node 2:22): Ana Sayfa · Harcamalar · (+) · Ürünler · Asistan, 76 high, the (+) a raised 56×56 rounded square (radius 18, teal shadow); icons are the Figma SVGs. The (+) opens a sheet with Fiş Tara, Galeriden Ekle, Banka Ekran Görüntüsü, Manuel Harcama, Ürün Ekle (placeholder pages).
  - **Auth in the app:** Splash (token check + `/me`) → Consent (spec 15.3 text; two buttons) → Register (18+ checkbox required) / Login → main shell. Tokens in `flutter_secure_storage`, settings in `shared_preferences`.
  - **Dio auth interceptor:** adds the access token; on 401 refreshes once and retries; concurrent 401s share ONE refresh (refresh tokens are single-use, see P02); a late 401 from an old token just retries; refresh rejected → tokens deleted, back to Login with an explanation; refresh failing for network reasons keeps the session.
  - **Settings** (gear on Home): e-mail, "Fiş görsellerini sakla" (default ON, local), server status row (P00's "Sunucu: bağlı"), Çıkış yap, Hesabı sil (confirmation, then Register).
  - **Shared widgets:** `MoneyText` (`1.349,90 TL`), `DateText` (`09 Kasım 2026`), `EmptyState`, `ErrorView`, `LoadingView`, `MessageBanner`, `AppTextField`. Backend error codes → Turkish messages in one file (`core/networking/api_error.dart`).
  - Android: `allowBackup="false"`, app label "ReceiptBox AI".
- Tests added: **192 Flutter tests** (was 3): money/date formatting, error mapping, interceptor (12 cases with a scripted fake network), router redirect rules, form validators, login / register (18+) / consent screens, full app flows (fresh install, restart, revoked session, offline start, logout, delete account), main shell and the 5 (+) actions, bottom-nav measurements against Figma (76, 56×56, radius 18, shadow, label style, tap targets, no overflow on narrow screens / large fonts), settings, server status tile, theme tokens against the Figma values, and the guard test. Plus `integration_test/app_e2e_test.dart`.
- Verified on the **Android emulator against the real backend** (`flutter test integration_test/app_e2e_test.dart -d emulator-5554 ...`, passes): consent → register (18+ error first) → Home; 4 tabs and all 5 (+) actions; restart keeps the session; a garbage access token is renewed silently (refresh token rotated); a revoked refresh token → Login with the "Oturum süren doldu" message; wrong password message; login; settings; logout → Login; delete account → Register, and the account is really gone on the server. Screenshots of the consent, register, Home/Harcamalar screens match the Figma look.
- Checks run on 2026-11-16: `ruff check`, `ruff format --check`, `pytest` (285 passed), `flutter analyze` (no issues), `flutter test` (192 passed), the emulator test.
- Manual test steps for the owner: README §3.3 ("What you should see").
- Problems found by the tests and fixed in this phase: the bottom bar overflowed on narrow screens / large system fonts; the (+) sheet overflowed on short screens; the bar tabs gave screen readers no tap action; Dart's `toUpperCase()` turned "Gizlilik" into "GIZLILIK" (Turkish needs "GİZLİLİK"); a network failure during refresh would have signed the user out; the keyboard stayed open after submitting a form.
- Known gaps / follow-ups:
  - ~~CI for this phase has not run yet~~ → green on 2026-11-16, see the entry above.
  - Login / Register / Consent have no Figma frames; they were built from the tokens and components. Please design or review them (DESIGN_TRACK row 8).
  - Only 7 of 13 category colors exist in Figma so far.
  - The emulator test is not in CI (no emulator on GitHub's runners). Do not run an `adb` screenshot loop while it runs: that disturbed an earlier run.
  - On this PC Docker Desktop sometimes stops by itself; `docker desktop start` brings it back (backend tests need it).
  - The AI consent value is stored but nothing uses it yet (P05), and Settings has no toggle for it.
  - Tested on the emulator only, not on a real phone.

### 2026-11-16 — P02 CI confirmed
- CI run on `main` (`471dc5f`): jobs `backend` and `mobile` both green, including the 285 backend tests on a fresh PostgreSQL service with the longer test `JWT_SECRET`. P02 is closed.

### 2026-11-16 — P02 Backend authentication (done locally; CI confirmed later the same day)
- Done:
  - Endpoints under `/api/v1`: `POST /auth/register` (201), `/auth/login`, `/auth/refresh`, `/auth/logout` (204), `GET /me`, `DELETE /me` (204). Layers: `api/auth.py`, `api/deps.py` (`get_current_user`), `services/auth.py`, `repositories/users.py` + `refresh_tokens.py`, `schemas/auth.py`, `security/{passwords,tokens,rate_limit}.py`, `storage/files.py`.
  - Argon2id passwords (argon2-cffi defaults = RFC 9106 low-memory profile, hash upgraded on login if parameters change); access JWT (HS256, 15 min, `sub` = user id, `typ` = access, algorithm pinned); refresh token = 256 random bits, only its SHA-256 is stored, 30 days, **rotated on every use**; reuse of a revoked token revokes the whole family (found by walking the `replaced_by` chain, no schema change) and returns 401.
  - Error codes: `AUTH_INVALID_TOKEN`, `AUTH_EXPIRED`, `AUTH_INVALID_CREDENTIALS` (same answer for wrong password and unknown e-mail, with a dummy hash check so timing does not leak), `EMAIL_ALREADY_REGISTERED` (409), `INVALID_EMAIL` / `WEAK_PASSWORD` / `ADULT_CONFIRMATION_REQUIRED` (422), `RATE_LIMITED` (429 + `Retry-After`). 401s carry `WWW-Authenticate: Bearer`.
  - Argon2 hashing/verification runs in a worker thread (`asyncio.to_thread`), so a login does not freeze the single-process server for the ~50 ms it takes.
  - Login rate limit: 5 attempts per minute per e-mail + IP (in-process sliding window, injectable clock; e-mail is hashed in memory).
  - `DELETE /me`: user row (FK cascades remove every row they own) then `STORAGE_ROOT/users/<id>/`.
  - `JWT_SECRET` must be at least 32 characters (checked at start-up, the rejected value is never echoed); test and CI secrets were lengthened.
  - New dependencies: `argon2-cffi`, `PyJWT` (both in spec §18).
- Tests added (285 backend tests in total, 90 new): `tests/api/test_auth.py` (60: happy paths, wrong password, duplicate e-mail, weak password / bad e-mail / 18+, rotation, reuse and family revocation, expired refresh and access tokens, forged tokens incl. `alg: none`, parallel refresh, logout, rate limit per e-mail / per IP / sliding window, passwords and tokens never in logs or responses, OpenAPI), `tests/test_security.py` (passwords, tokens, settings check, limiter, storage cleanup), `tests/test_delete_account.py` (data in 16 tables for two users, only the deleted user's rows and files disappear, old credentials stop working, storage failure does not undo the deletion).
- Checks run on 2026-11-16: `ruff check`, `ruff format --check`, `pytest` (285 passed, also on a brand-new empty database), live smoke test of the whole Swagger flow against the rebuilt Docker backend (register → me → refresh x2 → reuse 401 → family dead → logout → delete → 401 → rate limit 429).
- Manual test steps for the owner: README §3.2.2 (Swagger UI at `http://localhost:8000/docs`).
- Known gaps / follow-ups:
  - ~~CI for this phase has not run yet~~ → green on 2026-11-16, see the entry above.
  - Two refreshes with the same token at the same moment cannot both succeed: the second is treated as reuse and the family is revoked. The mobile app (P03) must serialise refreshes.
  - Logout revokes the refresh token only; an already issued access token stays valid until it expires (max 15 minutes).
  - The rate limiter keys on the client IP the app sees (behind a reverse proxy that would be the proxy's IP) and resets when the server restarts.
  - If deleting the user's files fails after the database delete, only the error type is logged and the request still succeeds; orphaned files are possible (revisit in P16).
  - Not implemented, by design (see DECISIONS P-023): OAuth, e-mail verification, password reset e-mails.
  - `pytest`'s `tmp_path` does not work on this PC (the Windows user name has non-ASCII letters), so tests use their own `storage_root` fixture built on `tempfile`.

### 2026-11-16 — P01 CI confirmed
- CI run on `main` (`90c185b`): jobs `backend` and `mobile` both green, including the migration tests on a fresh PostgreSQL service. P01 is closed.

### 2026-11-16 — P01 Backend data model & migrations (done locally; CI confirmed later the same day)
- Done:
  - ORM models for all 19 tables of spec §6.1 (`backend/app/models/`), enums as `VARCHAR + CHECK`, UUID pk with `gen_random_uuid()`, `created_at`/`updated_at`, money as `BIGINT >= 0`, no float columns.
  - Alembic (async) + `0001_initial` (autogenerated, then reviewed by hand: column-level money CHECKs were missing from the autogenerated output and were added) + `0002_seed` (13 categories, 223 merchants, 691 global aliases from `backend/data/merchants_seed.csv`). Upgrade and downgrade both work.
  - DB rules: partial unique index for "one CONFIRMED observation per source" (spec §6.3), `UNIQUE NULLS NOT DISTINCT` on global aliases, first-of-month CHECKs for installments, lowercase e-mail CHECK, cascades for account deletion.
  - `UserScopedRepository[T]` (`app/repositories/base.py`): `user_id` is a required `uuid.UUID` on every method.
  - `app/core/money.py` (Turkish text ↔ kuruş) and `app/core/text.py` (Turkish uppercase + punctuation step of spec §5.6).
  - Dockerfile now ships `alembic.ini`, `migrations/` and `data/`; README explains migrations and DBeaver.
- Tests added (195 backend tests in total, 188 new): `test_money.py`, `test_models_schema.py` (also compares the migrated DB with the models and checks CHECK constraints in the catalog), `test_migrations.py` (down to base, back to head, seed on its own), `test_seed.py`, `test_constraints.py` (21 database-rule tests), `test_user_scoped_repository.py` (two users, cross-user access).
- Checks run on 2026-11-16: `ruff check`, `ruff format --check`, `pytest` (195 passed in ~12 s), `flutter analyze` (no issues), `flutter test` (3 passed), `alembic upgrade head` inside the Docker backend container on the dev database.
- Manual test steps for the owner: README §3.2.1. Open the dev database in DBeaver (`127.0.0.1:5433`, db `receiptbox`, user/password `receiptbox`), look at the 19 tables next to spec §6, run the three sample queries.
- Known gaps / follow-ups:
  - ~~CI for this phase has not run yet~~ → green on 2026-11-16, see the entry above.
  - `merchants_seed.csv` was written by Claude from general knowledge of Turkish brands; **please review** names, categories and aliases (e.g. Trendyol/Hepsiburada are `OTHER`, Decathlon is `CLOTHING`).
  - Only `observations.amount_minor`, `receipt_items.unit_price_minor` / `total_price_minor` and `products.purchase_price_minor` may be NULL (unknown amount); see D-012.
  - Merchant normalisation beyond uppercase/punctuation (legal suffixes, fuzzy match) is P06.
  - On this PC `localhost` made every database connection wait ~2 s (IPv6 first), so all database URLs use `127.0.0.1`.

### 2026-11-16 — P00 CI confirmed
- First CI run on `main` (`3ccbdb3`): jobs `backend` and `mobile` both green. This closes the last P00 acceptance criterion. The action versions noted below as unverified worked as written.

### 2026-11-15 — P00 Repository bootstrap & tooling (done locally; CI confirmed on 2026-11-16)
- Done:
  - Monorepo layout from spec §21, `.gitignore` (secrets, `ai/datasets/*`, `backend/storage/`, generated Dart), `.gitattributes`, `.editorconfig`, `.env.example`, Windows README.
  - `infra/docker-compose.yml`: `db` (postgres:16, volume, healthcheck, separate `receiptbox_test` database) and `backend` (Dockerfile, non-root, depends on healthy db).
  - Backend: uv project (Python 3.12), app factory, pydantic-settings config, async SQLAlchemy session dependency, `GET /api/v1/health`, single error handler (`{"error": {"code","message"}}`, never echoes input), JSON logging with a field whitelist (no bodies, headers or query strings).
  - Mobile: Flutter Android project (`com.receiptbox`, minSdk 24), Riverpod (codegen), go_router, Dio, `API_BASE_URL` via `--dart-define`, `tr_TR` locale, health placeholder screen ("Sunucu: bağlı").
  - `.github/workflows/ci.yml` with `backend` and `mobile` jobs.
- Tests added: `backend/tests/test_health.py` (7 tests: health ok, DB down → 503, unknown route shape, domain error shape, 500 does not leak details, validation error does not echo input, logs contain no body/query/header); `mobile/test/health_screen_test.dart` (3 widget tests: connected, database error, unreachable).
- Checks run on 2026-11-15: `ruff check`, `ruff format --check`, `pytest` (7 passed), `flutter analyze` (no issues), `flutter test` (3 passed), `docker compose up -d` + `curl /api/v1/health` → `{"status":"ok","db":"ok"}`, app on the Android emulator (Medium Phone API 37) showed "Sunucu: bağlı", and "Sunucu: bağlantı yok" after stopping the backend.
- Manual test steps for the owner: see README §3 (start Docker → `docker compose -f infra/docker-compose.yml up -d` → `curl http://localhost:8000/api/v1/health` → start the emulator → `flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000`).
- Known gaps / follow-ups:
  - ~~CI has not run yet~~ → resolved on 2026-11-16, see the entry above.
  - Host port of the Docker database is **5433** (a Windows PostgreSQL 17 service already uses 5432 on the owner's PC).
  - `*.g.dart` files are git-ignored; run `dart run build_runner build` after cloning (CI does this).
  - `AI_MODEL_EXTRACT` / `AI_MODEL_ASSISTANT` / `GEMINI_API_KEY` are empty in `.env.example` until P05.
  - Flutter 3.50 deprecates `package:flutter/material.dart`; the app uses `package:material_ui/material_ui.dart` (as generated by `flutter create`).
  - Tested only on the emulator, not on a real phone (USB steps are in README §3.4).
