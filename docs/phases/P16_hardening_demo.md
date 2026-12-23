# P16 — Hardening, Security Tests, Demo

**Goal:** A stable, secure, demo-ready release APK and a scripted jury demo. **Milestone M4.**
**Depends on:** P15 · **Week:** 14
**Read first:** spec §15, §20, `docs/PROGRESS.md` (known gaps)

## Scope

1. **Security pass:** automated isolation suite across *all* endpoints (generated from the OpenAPI spec: every `{id}` route called as another user → 404); auth edge cases; upload MIME/size limits; rate limits; log audit (grep logs from a full test run for OCR text, e-mails, tokens → must be none).
2. **Robustness:** LLM timeout/429/invalid-output paths show manual-entry fallbacks in the app; backend returns stable error codes; app handles no-network gracefully (clear message, retry).
3. **Demo data:** `scripts/seed_demo.py` creates a demo user with 3 months of realistic data (receipts, bank rows, merges, an installment plan, products with near deadlines, budgets). Reset command.
4. **Demo script** `docs/DEMO.md` (Turkish, step by step, ~7 minutes): bank screenshot → auto rows → scan the same receipt → "Mevcut banka işlemiyle eşleşti" → installment row attaches → MediaMarkt receipt → product + warranty → Home (spending + due this month) → assistant questions ("Bu ay teknolojiye ne kadar harcadım?", "Garantisi yakında bitecek ne var?", "Kalan taksitlerim?"). Include a fallback path using seeded data if live OCR fails. (Written 2026-12-17, P-136; the two rehearsals on a phone are open.)
5. **Release build:** signed release APK (keystore kept out of git; instructions in README), app icon/name "ReceiptBox", version 1.0.0; backend run instructions for the demo laptop (Docker Compose) and phone on the same Wi-Fi. (Build script and instructions written 2026-12-17, P-137: USB cable by default, the PC's own hotspot instead of a shared Wi-Fi; open: the owner's key and the phone.)
6. **Docs:** README final; `docs/ARCHITECTURE.md` (diagram + module overview, generated from code reality); update spec only via DECISIONS if reality differs. (Done 2026-12-17; the feature walkthroughs of the README are in `docs/MANUAL_TESTS.md`.)
7. Fix all "known gaps" in PROGRESS that are in scope.
8. **Approved findings of the P15 evaluation** (DECISIONS D-022 – D-024); measure each again with the same P15 experiment afterwards:
   - **D-022 (R-001) Masker and OCR noise:** in digit runs treat a letter O as 0 and ignore one stray space inside a digit group before the TCKN / card / IBAN / phone checks (`mobile/lib/core/privacy/pii_masker.dart` + its tests). Re-run E4 (`e4_privacy.py`): the OCR-noise recall must rise without new false positives.
   - **D-023 (R-002) Barcodes:** do not mask a 13-digit number that is a valid EAN-13 barcode (prefix 869 = Turkey) as a card. Re-run E4: the EAN-13 false-positive rate (13 % in P15) must drop, card recall must stay 100 %.
   - **D-024 (R-003) "geçen ay" year:** make the assistant resolve relative periods to the right year (repeat the resolved year in the tool descriptions, or a backend check that a period the user called "geçen ay" is not a year earlier). Re-run E3 with a new prompt version (`assistant.v2`, new cache): the two wrong "geçen ay" answers of P15 must be right. (Coded 2026-12-17 together with D-025, the paid-installment note; E3 rerun after E1.)

## Out of scope

Play Store publishing, cloud deployment (documented as future work), any new feature.

## Acceptance criteria

- [x] Isolation suite covers 100% of user-data routes and passes.
- [x] Log audit finds no sensitive content.
- [ ] Demo script runs end-to-end twice in a row on a real phone with fresh seed.
- [ ] Release APK installs and runs against the demo backend.
- [x] D-022 – D-024 implemented and re-measured with E4 / E3 (numbers in PROGRESS). *(D-024: "geçen ay" 10/14 → 14/14; all questions 85/88 → 84/88, see R-005.)*
- [ ] CI green; PROGRESS shows all phases ✅.

## Tests

`tests/security/test_isolation_all_routes.py`, `tests/security/test_log_audit.py`, smoke test for `seed_demo.py`.

## Manual check for the owner

Rehearse the demo with a timer; ask a friend to try the app for 10 minutes and note confusing points.
