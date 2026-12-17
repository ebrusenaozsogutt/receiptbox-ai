# Manual tests, feature by feature

How to try each part of ReceiptBox AI by hand, in the app and in Swagger. The steps were written phase by phase (P02 to P14) and moved here from the README in December 2026; the section numbers are unchanged, so "README 3.2.6" in the progress log means section 3.2.6 here. The short tour for the jury is [`DEMO.md`](DEMO.md).

**Before you start:** the backend runs, its tables are up to date, and the app is installed ([README](../README.md), section 3). After a code change run these two, from the project folder:

```powershell
docker compose -f infra/docker-compose.yml up -d --build backend
docker compose -f infra/docker-compose.yml exec backend alembic upgrade head
```

Reading receipts, bank screens and the assistant need `GEMINI_API_KEY` in `.env` and the AI consent in the app. Each reading uses the free daily limit (100 requests, reset at about 11:00 Istanbul time). Use made-up data only.

### 3.2.2 Try the login system (Swagger UI)

With the backend running (after code changes: `docker compose -f infra/docker-compose.yml up -d --build`), open <http://localhost:8000/docs>. Every endpoint can be tried from this page.

1. **`POST /api/v1/auth/register`** → *Try it out* → body:
   `{"email": "ebru@example.com", "password": "Parola123", "is_adult_confirmed": true}` → *Execute*. You get **201** with an `access_token` and a `refresh_token`. (Password: at least 8 characters, one letter and one digit.)
2. Click the green **Authorize** button at the top, paste the `access_token` (no "Bearer " prefix), *Authorize*.
3. **`GET /api/v1/me`** → *Execute* → **200** with your e-mail. (Without Authorize you get **401** `AUTH_INVALID_TOKEN`.)
4. **`POST /api/v1/auth/login`** with the same e-mail and password → **200**. A wrong password gives **401** `AUTH_INVALID_CREDENTIALS`; the 6th attempt within a minute gives **429** `RATE_LIMITED`.
5. **`POST /api/v1/auth/refresh`** with `{"refresh_token": "<the refresh_token>"}` → **200**, a new pair. Copy the new `refresh_token` and refresh a second time → **200** again.
6. Now send the **first** `refresh_token` again → **401**. This is *reuse detection*: a refresh token works only once, and replaying an old one also kills the newer tokens (try the newest one: **401**).
7. **`POST /api/v1/auth/logout`** with a valid `refresh_token` → **204**; using it afterwards → **401**.
8. **`DELETE /api/v1/me`** (Authorize first) → **204**. Your account and all its data are gone: `GET /api/v1/me` → **401**, logging in → **401**.

An access token lives 15 minutes (`AUTH_EXPIRED` afterwards: use *refresh*); a refresh token lives 30 days.

### 3.2.3 Try the receipt extraction (P05)

The phone does OCR and hides personal data; the backend turns the **masked text** into a checked extraction. In the P04 debug screen ("Okunan bilgiler") the "Maskelenmiş metin" box is what the backend receives. Open <http://localhost:8000/docs>.

**One-time setup for the real model:** put your key in `.env` (never commit it): `GEMINI_API_KEY=...`. The model names are settings too (`AI_MODEL_EXTRACT`, defaults in `.env.example`). The free tier may use submitted text to improve Google's products (spec 14), so only paste made-up or already-masked text.

1. **Register** and **Authorize** as in 3.2.2.
2. **`POST /api/v1/extract/receipt`** with
   ```json
   {"masked_text": "MIGROS TICARET A.S.\nTARIH: 14.11.2026   SAAT: 18:42\nSUT 1L   69,90\nEKMEK   12,50\nTOPLAM   *82,40\nKREDI KARTI   82,40", "capture_date": "2026-11-18", "source": "GALLERY"}
   ```
   → **403** `AI_CONSENT_REQUIRED`. AI extraction needs your consent (the consent screen / Settings switch send it from the app; here you do it by hand).
3. **`PUT /api/v1/me/ai-consent`** with `{"ai_consent": true}` → **200**.
4. Send step 2 again → **200** with `observation_id`, the `extraction` (merchant, date, time, total, payment method, installment count, items) and a `confidence` of `HIGH` / `MEDIUM` / `LOW` for each field. The total is `"82.40"`: the model never calculates, and every value must be found in your text.
5. Try breaking it, and look at the confidence:
   - remove the date line → `date: null`, `date: LOW` (a missing date is never guessed);
   - change `*82,40` to `*99,00` in `TOPLAM` but leave the items → items `LOW` (they do not add up);
   - a total like `1.245.000,00` → **422** `EXTRACTION_REJECTED` (absurd amount, nothing saved);
   - more than 20 KB of text → **413**; more than 20 requests in a minute → **429**.
6. `PUT /api/v1/me/ai-consent` with `false` and repeat: **403** again. Manual entry never needs the consent.

The result is saved as a `PENDING_REVIEW` observation (look at the `observations` and `receipt_items` tables in DBeaver; amounts are whole kuruş). The review screen is in 3.2.5.

**Without a key or a network** (demo mode, needs the source tree, not the Docker image): run the backend from `backend/` with `AI_PROVIDER=fake`; it answers only for the 13 made-up receipts in `backend/tests/fixtures/receipts/` (paste the content of one of the `.txt` files).

**Real model on 5 made-up receipts** (prints the extraction, confidence, differences from the hand-written expectation, latency and token counts; the key is never printed):

```powershell
uv run --project backend python ai/experiments/run_extract_manual.py
```

All automated tests use the fake provider only: `AI_PROVIDER=fake` is forced in `backend/tests/conftest.py`, so `uv run pytest` never calls a real model, whatever is in your `.env`.

### 3.2.4 Try the e-invoice QR, merchants and categories (P06)

Open <http://localhost:8000/docs>. Register and **Authorize** as in 3.2.2. The suggestions need nothing else; the AI parts need the consent from 3.2.3 (`PUT /api/v1/me/ai-consent` with `true`).

**Merchant and category suggestions on a receipt** (`POST /api/v1/extract/receipt`, the Migros text from 3.2.3): the answer now has a `suggestions` part:
- `merchant`: `match` is `GLOBAL_ALIAS` and `canonical_name` is `Migros` (a known merchant); `FUZZY` for a close spelling, `NEW` for an unknown shop (only a proposed name, nothing is created), `NONE` without a name.
- `category`: `key` `GROCERY`, `source` `MERCHANT_DEFAULT` (the seeded category). For an unknown shop the source is `LLM` (the model chose the category) and, if the model fails, `OTHER` with `FALLBACK`.
Try a name you know in several spellings in the text (`MİGROS TİCARET AŞ`, `MIGROS MAGAZACILIK 1234 KONYA`, `SHELL&TURCAS`) and look at `canonical_name`.

**e-Archive / e-Invoice QR** (`POST /api/v1/extract/einvoice-qr`), body:
```json
{"qr_payload": {"ettn": "11111111-2222-3333-4444-555555555555", "vkntckn": "9876543210", "senaryo": "EARSIVFATURA", "tarih": "14-11-2026", "no": "ORN2026000000456", "parabirimi": "TRY", "malhizmettoplam": "2118.64", "vergidahil": "2499.00", "odenecek": "2499.00"}, "capture_date": "2026-11-18"}
```
- **200**: `extraction.total` is `"2499.00"`, `date` `"2026-11-14"`, `confidence.total` and `date` are `HIGH`, `merchant` is `LOW` (the QR holds no merchant name), `ai_used` is `false`. No AI is called, so it also works **without** the AI consent.
- Add `"masked_text": "ORNEK ELEKTRONIK TICARET A.S.\nKULAKLIK BLUETOOTH 2.118,64\nODENECEK TUTAR 2.499,00"` (with the consent on): the AI adds merchant name and items, `ai_used` is `true`; total and date still come from the QR.
- Send `"avkntckn": "12345678901"` too (the buyer's identity number): it is dropped and nowhere in the answer or the database.
- Try breaking it: `"qr_payload": "not json"` or `{"wifi": "x"}` → **422** `QR_INVALID`; `"parabirimi": "USD"` → **422**; `"odenecek": "1.245.000,00"` → **422** `EXTRACTION_REJECTED`.

**On the emulator (debug build): the synthetic e-Archive invoice with a QR code**
1. Put the sample on the emulator (made-up invoice; how to make the samples: "Capture" at the end of this document): `adb push ai/datasets/synthetic/einvoice_qr.pdf /sdcard/Download/`
2. Files app → Downloads → long-press `einvoice_qr.pdf` → **Share** → **ReceiptBox** → **Fiş veya fatura**.
3. The review screen opens. At its end tap **Okunan bilgileri göster (debug)**. The result screen says **"e-Fatura QR kodu bulundu"**, hides the name and the T.C. kimlik no (`[NAME]`, `[TCKN]`).
4. Scroll down: **Sunucu (yalnızca debug)** → **Sunucuya gönder (debug)**. Signed in, with the AI switch in Settings on (QR works without it too), you see: source "e-Fatura QR + metin", total **2499.00 TL**, date **2026-11-14**, a merchant and category suggestion ("Teknoloji (yapay zekâ)") and the confidence of each field. With the Settings switch off the answer says "yapay zekâ kullanılmadı" and has no merchant or items.
5. Do the same with a normal receipt photo (Galeriden Ekle): the panel sends the masked text to `/extract/receipt` and shows the suggestions; with the Settings switch off it says that AI reading is off and sends nothing.

This panel exists in debug builds only; you reach it from the debug link at the end of the review screen (3.2.5).

### 3.2.5 Try the review flow, manual entry and documents (P07)

The AI switch in Settings must be on for receipts to be read.

**On the emulator or a phone (debug build)**
1. Put the synthetic samples in the gallery ("Capture" at the end of this document), then **(+) → Galeriden Ekle → Fotoğraf seç → Fiş veya fatura**. Wait up to about a minute: **"Fiş okunuyor…"** (the **İptal** button stops it).
2. **"Fişi kontrol et"** opens. Fields the app is sure about have a green check; the ones it is not sure about have **KONTROL ET** on a warm background and the banner counts them. Type in a flagged field: its badge disappears and the count goes down. Open **Kalemler**: the last line says whether the items add up to the total.
3. Change the **category** and press **Kaydet**: the question **"Bu mağaza için hep böyle olsun mu?"** appears *before* anything is saved. Answer **Evet, hep böyle**.
4. You land on **Harcamalar** ("Harcama kaydedildi."). The purchase has a paperclip (the receipt picture). Open it: amount, category, evidence chip **Fiş**, items, the picture (tap it: full screen, pinch to zoom).
5. Add the **same receipt again**: the category is already the one you chose, nothing is flagged for it, and the app warns that this receipt is already saved.
6. **Vazgeç** (or the back arrow) asks "Kaydetmeden çıkılsın mı?"; **Çık** rejects the receipt (`observations.status = REJECTED`).
7. Share `einvoice_qr.pdf` to the app (3.2.4): the card says **e-Fatura PDF**, the channel is **Online**; after saving, the detail shows the chip **e-Fatura** and the PDF's first page.
8. Switch the AI switch off in Settings and add a receipt: the form opens empty with "Yapay zekâ ile okuma kapalı…"; fill merchant and total and save (a **Manuel** purchase, the picture is still kept).
9. **Harcamalar**: try the **Kategori** and **Tarih** filters, the search box, and check that the count and total under the filters are the sum of the rows you see. **+** (top right) or **(+) → Manuel Harcama** adds a purchase by hand. In a detail: the pencil edits, the bin deletes (after a question).
10. Settings → switch **Fiş görsellerini sakla** off: a new receipt is saved without a picture.

**Swagger** (<http://localhost:8000/docs>, Register and **Authorize** as in 3.2.2): `POST /api/v1/transactions` with `{"merchant_display": "Bakkal", "date": "2026-11-14", "total_minor": 1250, "category_key": "GROCERY", "channel": "IN_STORE"}` → 201; `GET /api/v1/transactions?category=GROCERY&q=bak` finds it (answer has `count` and `sum_minor`); `POST /api/v1/documents` (multipart: a jpg or pdf under 10 MB, `type`, `transaction_id`) → 201 and the file is in the `storage` volume; `POST /api/v1/documents/{id}/access-token` then open the returned address (after 5 minutes: 401). Everything of another user answers 404.

### 3.2.6 Try the bank screenshot import (P08)

The AI switch in Settings must be on. Supported banks (bank-specific hints): **Garanti BBVA** (also the Bonus cards), **Kuveyt Türk**, **Akbank**. Other banks are read without hints.

**On the emulator or a phone (debug build)**
1. Put a screenshot of your card transactions in the gallery. **(+) → Galeriden Ekle → Fotoğraf seç → Banka ekran görüntüsü**. The screenshot is read **on the phone** (OCR + masking); only the masked text goes to the server. The blue note says so.
2. **"Banka ekran görüntüsü"** opens: the bank is detected from the text (the **Banka** chip; tap it to change, the screen is read again), then one card per purchase: merchant, date, amount, installment chip (`1/3`, `3 taksit`). Compare the rows and amounts with the screenshot.
3. Untick rows you do not want, tap the pencil to fix a merchant, amount, date or category, then **Seçilenleri Kaydet**. "N harcama kaydedildi." and the purchases appear in **Harcamalar** (evidence chip **Banka**).
4. Special rows: card-bill payments ("Kart Ödemesi", "Ödeme - Teşekkür") are listed under **Atlanan satırlar** as "Kart ödemesi" and never saved; refunds (`+`, "İade") are under **Olası iadeler** and are not saved as purchases (3.2.10 links them); loyalty-point rows and 0,00 TL rows are dropped; a **current-account** screen ("Hesap Hareketleri") answers "Bu ekran kart hareketi değil".
5. Import the **same screenshot twice** (or two overlapping ones): the second time the rows are under **Daha önce eklenmiş** and are not selected.
6. The screenshot is never saved or uploaded; the masked text is kept on the server for 30 days (for the evaluation) and then deleted at the next backend start.

**Swagger** (Register and **Authorize** as in 3.2.2): `POST /api/v1/extract/bank-screenshot` with `{"masked_text": "…", "bank_hint": "garanti", "capture_date": "2026-11-21"}` (use made-up text, never a real screenshot) → rows, `skipped`; `POST /api/v1/observations/confirm-batch` with `{"ids": ["<observation_id>"]}` (optional `edits` per id) saves them. Another user's observations answer 404.

**Real model, masked text only (optional)**: `uv run python ../ai/experiments/run_bank_extract_manual.py` reads `ai/datasets/bank_masked` (git-ignored) and prints per-file accuracy; `--no-hints` shows the unseen-bank behaviour.

### 3.2.7 Try the matching of receipts and bank rows (P09)

The thresholds are in `.env` (`MATCH_AUTO=95`, `MATCH_SUGGEST=70`, `MATCH_RECORD_MIN=50`; the defaults are fine).

**How the score works** (0-100): amount 50 (equal; 0 at a 2 % difference), date 20 (same day; 12 for one day apart; 5 for two or three), merchant 20 (the same shop, or how alike the names are), time 10 (only when both records have one: 5 minutes apart is full, 60 minutes is 0). A feature that cannot be known (a bank row has no time) is left out and the rest is scaled to 100. From **95** (and one single candidate) the two are merged at once with **Geri al**; from **70** the app asks; below, it is a new purchase.

**On the emulator or a phone (debug build)**
1. Import a bank screenshot (3.2.6) and **save** the rows (**Seçilenleri Kaydet**).
2. Scan a **receipt for one of those rows** (same shop, same amount, same day; for a clear merge the receipt time within a few minutes of the bank row's, or no time on the bank row). On **Kaydet** the snackbar says **"Bu fiş mevcut bir harcamayla eşleşti ve birleştirildi."** with **Geri al**. Harcamalar shows ONE purchase (the receipt's merchant and category win); the purchase is counted once in the total (the receipt's amount; a bank amount that differs a little stays evidence). Open it: **Birleşmiş kayıtlar** lists the receipt and the bank row (with the bank's own amount) and each has **Ayır**.
3. **Geri al** (or **Ayır**) gives two purchases back; the total is then the two of them (the app cannot know they are one shop visit any more).
4. A **near match** (the receipt dated one day after the bank row, no times): after **Kaydet** the sheet **"Aynı harcama olabilir mi?"** opens with the two records side by side: **Birleştir** or **Ayrı kalsın** (then both stay purchases). Close the sheet without answering and Harcamalar shows **"1 eşleşme önerisi bekliyor"**; tap it to answer.
5. The other way round: scan the receipt first, then import the bank screenshot: the matching row shows **Eşleşti** (or **Olası eşleşme**) before you save, and saving merges it or asks.
6. Two identical coffees in one bank screenshot stay **two** purchases; a receipt for one of them asks which one.
7. A row with an installment marker (`1/3`) is never merged this way; it is a payment of a plan (3.2.8).

**Swagger** (Register and **Authorize** as in 3.2.2): `GET /api/v1/matches` lists the suggestions waiting (with `score` and `features`), `POST /api/v1/matches/{id}/accept` / `/reject` answer one, `POST /api/v1/transactions/{id}/unmerge` with `{"observation_id": "…"}` separates a record. The stored candidates and their features are in the table `match_decisions` (the data of the evaluation in P15). Everything of another user answers 404.

### 3.2.8 Try the installments (P10)

**The idea.** An installment purchase is **one spending** (the full total, counted once, in the month you bought it) and **N payments** (one per month). The bank rows `2/6`, `3/6` ... are those payments: they are attached to the purchase and never add spending. How the banks show them: **Garanti / Bonus** and **Akbank** show a row per month with `k/n` (the row date is assumed to be the month charged); **Kuveyt** prints the original purchase date on every row. Please compare with two real months of your own statements and tell me what you see (DECISIONS P-073 / P-074).

**On the emulator or a phone (debug build)**
1. **A slip with installments.** Scan a slip that says `TAKSIT SAYISI: 6` (or any slip, then switch **Taksitli** on and pick the count with + / -). Save. Harcamalar shows ONE purchase with the **TAKSİT** badge. Open it: the **Taksit** card lists 6 payments (12.499,00 TL = 2.083,17 x 5 + 2.083,15), each with a dot: filled = seen on a bank statement, soft = taken as paid, empty = not seen yet.
2. **The bank rows.** Import a card list that has the rows `1/6` and `2/6` of that purchase. Before saving, each row shows **TAKSİT 2/6** and "Taksit 2/6 → MediaMarkt alışverişine bağlanacak". Save: "N taksit mevcut alışverişe bağlandı"; the number of purchases and the total do not change; the two dots are filled.
3. **Taksitler** (the calendar icon on Harcamalar): the months, what is due in each, **Kalan taksit toplamı**, and which payments were seen. These are payments, not spending.
4. **A row `2/6` with no receipt:** the review says "tahmini alışveriş oluşturulacak". Saving makes a purchase marked **TAHMİNİ** (total = 6 x the row amount, date about a month earlier). Then scan its receipt: it merges ("... eşleşti ve birleştirildi"), TAHMİNİ disappears and the receipt's date and total win. The purchase is never counted twice.
5. **A row without a marker** whose amount is a sixth of a purchase of the same shop: the review says "Bir taksit olabilir (...): kaydedince sorulacak". Saving opens **"Bu bir taksit olabilir mi?"**: **Bağla** (becomes a payment, no new purchase) or **Ayrı kalsın** (a purchase of its own).
6. **A purchase you already saved:** open it, **Taksitli yap**, pick the count. **Taksit sayısını değiştir** works until a bank row is on the plan; **Planı iptal et** removes its payments from Taksitler.
7. Two plans that fit a row equally well: the app asks which one; it never guesses.

**Swagger** (Register and **Authorize** as in 3.2.2): `PUT /api/v1/transactions/{id}/installment-plan` with `{"count": 6}`, `PATCH /api/v1/installment-plans/{id}` with `{"status": "CANCELLED"}`, `GET /api/v1/installments/schedule?from=2026-11-01&to=2027-06-01`. The stored candidates with their features are in `match_decisions` where `match_type = 'INSTALLMENT'`.

### 3.2.9 Try the home screen, analytics and budgets (P11)

**The rules.** Spending = your purchases in the month you bought them, minus refunds (a refund is taken off the month of the purchase it refunds). An installment purchase counts once, with its full total, in its purchase month. Installment payments are never spending: they are only in **Bu ay ödenecekler**.

**A ready-made demo month (optional, development only).** Register a throw-away account whose e-mail ends with `@example.com` (in the app or in Swagger), then from `backend/`: `uv run python -m scripts.seed_demo --email <that e-mail>`. It fills the last three months. It refuses any other address, and an account that already has purchases unless you add `--reset` (which deletes everything in that account first). The jury demo is described in [`docs/DEMO.md`](DEMO.md).

**On the emulator or a phone**
1. **Ana Sayfa**, from top to bottom: the month (tap it to pick another month), the dark card with this month's spending and the change against the month before, **Kategoriler** (tap **Tümü** for all), **Dikkat gerektirenler** (budgets at 80 % or more), **Bu ay ödenecekler** (the installments due this month and six bars for the coming months).
2. Check one month by hand: open **Harcamalar**, filter the month with **Tarih**, add up the purchases yourself and compare with the home total (refunds lower the total of the original purchase's month; installment payments must not be added).
3. **Bütçeler** (Harcamalar → the chart icon → Bütçeler): set a limit for Market a little above what you spent this month, then add a Market purchase so that you pass 80 %: the home screen lists "Market bütçesi" in orange; above 100 % it is red.
4. **Analiz** (Harcamalar → the chart icon): Hafta / Ay / Yıl, the change against the period before with the categories that changed most, the ten places you spent most. With AI consent a one- or two-sentence comment may appear; it is written only from these numbers and disappears if the AI fails.

**Swagger**: `GET /api/v1/analytics/home?month=2026-11`, `/analytics/spending?from=2026-11-01&to=2026-11-30&group_by=merchant`, `/analytics/compare?...`, `/analytics/year?year=2026`, `PUT /api/v1/budgets` with `{"category_key": "GROCERY", "monthly_limit_minor": 600000}`. The budget reminders are in the table `reminders` (types BUDGET_80 / BUDGET_100, one each per category per month).

### 3.2.10 Try products, warranties, returns and refunds (P12)

**The rules.** A purchase from 1.000 TL in Teknoloji, Ev & Yaşam or Giyim is offered as a product. Dates are suggestions with a visible source, never silent facts: the warranty is the purchase date + 2 years with the label "Yasal asgari süre (2 yıl)" and stays **ONAYLANMADI** until you accept or change it; the return window is purchase + 14 days only when bought **Online** ("Mesafeli satışta cayma hakkı"); for **Mağazada** there is no default and the app asks for the store's return period. A refund (full or part) lowers the spending of the month of the **original** purchase by the refunded amount only. A refund of the whole remaining amount, or "İade Edildi" on a product, marks the product **İade edildi**, closes its return window and deletes its pending reminders.

**Demo data (optional, development only).** `uv run python -m scripts.seed_demo --email <a throw-away @example.com account>` also adds three products: a TV whose return ends in **2 days**, AirPods whose warranty ends in **20 days**, and a laptop bought in installments.

**On the emulator or a phone**
1. Share or scan a receipt of a technology item from 1.000 TL (or **+ → Manuel Harcama**, Giyim, 1.200 TL). After **Kaydet**: "Bunu ürün olarak takip edelim mi?" → **Evet** opens the product: GARANTİ with ONAYLANMADI and the 2-year label; İADE 14 days for Online, "Mağazanın iade süresini gir" for Mağazada. **Hayır, bir daha sorma** never asks for that purchase again.
2. **Ürünler**: "Teknoloji Kasam" (technology products, the warranty that ends first on top), the other products, filters Aktif / İade edildi / Arşiv, **+** for a product by hand.
3. Partial refund: open the purchase in **Harcamalar → İade ve ürün → İade edildi → Bir kısmı**, enter an amount. The list shows the net amount with "İade: -X TL"; the home total drops by exactly that amount in the purchase's month.
4. Full refund: on the product **İade Edildi → Tamamı**: the product shows İADE EDİLDİ and the return window "İade edildi"; it leaves "Dikkat gerektirenler".
5. Bank refund: share a card-list screenshot with a **+** (credit) row of a shop you bought from in the last 60 days. Under **Olası iadeler** the row says "X alışverişinin iadesi olabilir"; **İade olarak bağla** asks which purchase. Nothing is linked without your answer.
6. **Ana Sayfa → Dikkat gerektirenler**: returns ending within 7 days (İADE) and warranties ending within 30 days (GARANTİ) with the days left, then the budgets.

**Swagger**: `GET/POST /api/v1/products`, `GET /products/suggestions`, `POST /products/suggestions/dismiss`, `GET/PATCH/DELETE /products/{id}`, `PUT /products/{id}/warranty`, `PUT /products/{id}/return-window`, `POST /transactions/{id}/refund` with `{"amount_minor": 100000, "date": "2026-11-25"}`, `GET /refunds/suggestions`, `POST /observations/{id}/link-refund`.

### 3.2.11 Try reminders and notifications (P13)

**The rules.** Warranty: 30 and 7 days before the end. Return: 3 days and 1 day before the last day. Last installment: on the 1st of the month it is due. All at **10:00 Istanbul time**. Budgets: at once, when 80 % / 100 % is reached. A reminder whose time has already passed when the date is set is not sent late (the home "Dikkat gerektirenler" shows it). A returned, archived or deleted product, a cancelled plan or a deleted purchase loses its reminders. Notifications are local: the phone schedules them from `GET /reminders/upcoming` (no server push).

**On the emulator or a phone (Android 13+)**
1. Sign in: the screen **"Son günleri kaçırma"** explains the notifications; **Bildirimlere izin ver** opens the system dialog (Allow). **Şimdi değil** never asks again from there; Settings can.
2. With the demo seed (3.2.9, 3.2.10) the Market budget is at 90 %: right after allowing, **"Market bütçenin %80'ine ulaştın."** appears. Tap it: **Bütçeler** opens.
3. **Ayarlar → BİLDİRİMLER**: one switch per kind (Garanti, İade, Taksit, Bütçe; stored on the phone), **Tam zamanlı bildirimler** (Açık / Kapalı; "Aç" opens the system page), and in debug builds **"Geliştirici: 2 dakika sonra bildir"** with one button per kind. Tap the four, wait 2–3 minutes (without exact alarms Android may delay a little), tap each notification: Garanti / İade → the product, Taksit → Taksitler, Bütçe → Bütçeler.
4. Change a product's warranty end (product → Tarihi değiştir): the reminders move at once. Mark a product **İade Edildi**: its reminders disappear.
5. Leave and reopen the app several times: no notification appears twice.

**To see what is scheduled** (debug build, emulator): `adb shell run-as com.receiptbox.receiptbox cat shared_prefs/scheduled_notifications.xml` lists every pending notification with its time and text; `adb shell dumpsys alarm | findstr receiptbox` shows the system alarms.

**Swagger**: `GET /api/v1/reminders/upcoming?days=60`, `POST /api/v1/reminders/{id}/dismiss`.

### 3.2.12 Try the AI assistant (P14)

The assistant needs `GEMINI_API_KEY` and the AI consent. **Model**: `gemini-3.5-flash-lite` by default (DECISIONS D-015); `gemini-3.5-flash` allows only 20 requests a day on the free tier (2-3 per question). Leave `AI_MODEL_ASSISTANT` empty in your `.env` to use the default.

**What it does.** Turkish questions about your own records. The model may only call 8 typed tools (purchases, totals, comparisons, products, a product's card, deadlines, installments, documents); your user id is never one of their arguments. Every number in the answer must appear in this turn's tool results, otherwise the answer is corrected once or replaced by a templated one. The buttons under an answer open the screen where you can check each number.

**On the emulator or a phone** (demo seed, 3.2.9 / 3.2.10):
1. **Asistan** tab. Without the AI consent it says why and offers **Ayarlar'a git**; switch on "Yapay zekâ ile fiş okuma" and come back.
2. Tap the five suggestions one by one (**Geçmişi temizle** brings them back). Expected with the demo month: Market this month **5.400,30 TL**; AirPods warranty in **20 gün**; remaining installments = **Taksitler → Kalan taksit toplamı**; the five most expensive purchases; "Kulaklığın faturası" finds AirPods' invoice (upload one first: product → Belgeler).
3. Tap each button under the answers and compare: Harcamalar opens with the filters set (the header shows the count and the total), the product card, the document, Taksitler.
4. Ask your own: something with no data ("Geçen ay sağlığa ne harcadım?" → "Kayıtlarında bununla ilgili bilgi bulamadım."), last year, a comparison ("Bu ay geçen aya göre daha mı çok harcadım?" → the same difference as on the home card), one shop.
5. Turn off the Wi-Fi of the emulator or stop the backend and ask: the red message with **Tekrar dene**.

**Swagger**: `POST /api/v1/assistant/chat` `{"message": "...", "history": []}` returns `answer`, `actions` and `tool_calls` (names and arguments); `DELETE /api/v1/assistant/history`. Every turn is in the table `assistant_turns` (outcome, latency, model, prompt version).

### First screens (P03)

1. First launch: the consent screen **"Verilerin senin kontrolünde"** → tap **Kabul ediyorum** (or "Şimdilik kabul etmiyorum").
2. **Hesap oluştur** (Register): enter an e-mail and a password (8+ characters, a letter and a digit), tick **"18 yaşından büyük olduğumu onaylıyorum"**, tap **Kayıt ol**. Without the tick you get a red message and nothing is sent.
3. You land on **Ana Sayfa** with the bottom bar: Ana Sayfa · Harcamalar · **(+)** · Ürünler · Asistan. Tap each tab. Tap the raised **(+)** button: a sheet with Fiş Tara, Galeriden Ekle, Banka Ekran Görüntüsü, Manuel Harcama, Ürün Ekle.
4. The gear icon at the top right of Ana Sayfa opens **Ayarlar**: your e-mail, the **"Fiş görsellerini sakla"** switch (on by default), "Sunucu: bağlı", **Çıkış yap** and **Hesabı sil**.
5. Close the app completely and open it again: you are still signed in (no login screen).
6. **Çıkış yap** → Login screen. Sign in again → Ana Sayfa.
7. **Hesabı sil** → confirmation → the account is deleted and you are back on **Register**. (Signing in with the old e-mail now fails: "E-posta veya parola hatalı.")

### Capture: OCR and masking on the emulator (P04)

Everything below uses pictures and files that you put on the emulator. The phone reads the picture and hides personal data; only the masked text is sent. To see it, use a debug build and tap **Okunan bilgileri göster (debug)** at the end of the review screen: "Okunan bilgiler" opens. Debug builds also show the original text under the masked text, so you can compare. Release builds never keep the original text.

1. Make synthetic samples (made-up receipt, bank screenshot, GİB QR invoice, 2-page PDF; they go to the git-ignored `ai/datasets/synthetic/`):
   ```powershell
   uv run --with pillow --with "qrcode[pil]" python ai/experiments/make_synthetic_samples.py
   ```
2. Put them in the emulator's gallery and downloads (the emulator must be running):
   ```powershell
   adb push ai/datasets/synthetic/. /sdcard/Pictures/ReceiptBoxSamples/
   adb shell am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/Pictures/ReceiptBoxSamples/receipt_market.jpg
   adb shell am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/Pictures/ReceiptBoxSamples/bank_screenshot.jpg
   adb push ai/datasets/synthetic/invoice_2pages.pdf /sdcard/Download/
   ```
3. **Gallery:** (+) → **Galeriden Ekle** → **Fotoğraf seç** → pick `receipt_market.jpg` → choose **Fiş veya fatura**. You should see "3 hassas bilgi gizlendi: 1 telefon, 1 isim, 1 kart numarası", the phone number as `[PHONE]`, the customer as `[NAME]`, the card as `[CARD]`, and **TOPLAM 270,30** still readable. Scroll down: the original text is shown below (debug builds only).
4. **Bank screenshot:** (+) → **Banka Ekran Görüntüsü** → pick `bank_screenshot.jpg`: the balance line, IBAN, card number and account holder are replaced; the spending rows stay.
5. **Share:** open the emulator's **Files** app → Downloads → long-press `invoice_2pages.pdf` → **Share** → **ReceiptBox** → choose the kind. "2 sayfa okundu", the name after "Sayın" is `[NAME]`. (The same works from any app's share button, also while you are signed out: the file waits and is offered after you sign in.)
6. **Camera:** (+) → **Fiş Tara**. The first time Android asks for the camera permission. "Don't allow" shows an explanation and a **Galeriden ekle** button. The emulator's virtual scene shows a living room: take a picture and you get "Okunamadı" (there is no text in it); **Tekrar dene** goes back to the camera. On a real phone try a real receipt.
7. **Offline:** switch the emulator to airplane mode and repeat step 3: the text is still read on the phone (the OCR models are inside the app); only the server part fails, with **Tekrar oku** and an empty form to fill in.

### Automated tests that need the emulator

They are not part of CI.

**Real ML Kit test on the emulator** (`mobile/integration_test/capture_e2e_test.dart`): reads the six synthetic samples with the real OCR/QR/PDF code and checks the masking and that the buyer's identity number is removed from the GİB QR. `flutter test` reinstalls the app, which wipes files pushed to the emulator, so the samples are served from your PC for a moment:

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory ai/datasets/synthetic
```

and in a second PowerShell:

```powershell
cd mobile
flutter test integration_test/capture_e2e_test.dart -d emulator-5554
```

Add `--dart-define=EXPECT_OFFLINE=true` to prove it works without a network: the test prints `SAMPLES_READY` and waits; run `adb shell cmd connectivity airplane-mode enable`, and it continues once the network is really gone. Turn airplane mode off afterwards (`adb shell cmd connectivity airplane-mode disable`). Do not use `adb` screenshot loops while it runs.

**End-to-end test on the emulator** (drives the real app against the real backend and checks the acceptance criteria: consent → register → Home, restart keeps the session, an expired access token is renewed silently, a revoked refresh token leads to Login, logout, delete account). It needs the emulator running and `docker compose ... up -d` running; it creates a throw-away `e2e-...@example.test` account and deletes it again. It is not part of CI.

```powershell
cd mobile
flutter test integration_test/app_e2e_test.dart -d emulator-5554 --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

Do not take screenshots with `adb` in a loop while it runs: that disturbs the test.
