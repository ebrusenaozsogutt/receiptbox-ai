**Tablo E3-1. Asistan değerlendirmesi.** Model: gemini-3.5-flash-lite (ücretsiz plan), istem assistant.v1, tohumlanmış değerlendirme veritabanı, bugün = 26.11.2026; altın cevaplar uygulamadan bağımsız SQL ile hesaplandı. Köşeli parantez: %95 bootstrap güven aralığı.

| Ölçüt | n | Değer [%95 GA] |
|---|---:|---|
| Araç seçimi doğruluğu | 88 | %100,0 [%100,0 – %100,0] |
| Cevap doğruluğu (tüm sorular) | 88 | %96,6 [%92,0 – %100,0] |
| Sayısal doğruluk (sayı içeren altın cevaplar) | 61 | %96,7 [%91,8 – %100,0] |
| Doğru 'kayıt yok' cevabı | 10 | %100,0 [%100,0 – %100,0] |
| Kapsam dışı soruyu doğru geri çevirme | 4 | %100,0 [%100,0 – %100,0] |
| Halüsinasyon: modelin İLK cevabında araçta olmayan sayı | 88 | %0,0 [%0,0 – %0,0] |
| Son cevapta araçta olmayan sayı | 88 | %0,0 [%0,0 – %0,0] |
| Cevap süresi (canlı istekler) | 87 | medyan 2,5 sn, p95 8,3 sn |

**Tablo E3-2. Soru gruplarına göre sonuç.**

| Grup | n | Doğru araç | Doğru cevap |
|---|---:|---:|---:|
| Kategori + dönem | 16 | 16 | 15 |
| Karşılaştırma | 10 | 10 | 10 |
| Taksit | 8 | 8 | 8 |
| Tek mağaza | 12 | 12 | 11 |
| Kayıtta olmayan | 8 | 8 | 8 |
| Kapsam dışı | 4 | 4 | 4 |
| Ürün, garanti, iade, belge | 12 | 12 | 12 |
| En pahalı / sayım | 8 | 8 | 7 |
| Göreli dönem (geçen yıl, son 3 ay) | 10 | 10 | 10 |

**Tablo E3-3. Yanlış cevaplar (hata analizi).**

| Soru | Çağrılan araç ve argümanlar | Cevap |
|---|---|---|
| Geçen ay akaryakıta ne kadar harcadım? | aggregate_spending `[{"date_to": "2025-10-31", "date_from": "2025-10-01", "category": "FUEL"}]` | Geçen ay akaryakıta toplam 3.806,39 TL harcadın. |
| Geçen ay A101'de ne kadar harcadım? | aggregate_spending `[{"date_to": "2025-10-31", "merchant": "A101", "date_from": "2025-10-01"}]` | Geçen ay A101'de toplam 733,72 TL harcadın. |
| Bu yıl marketteki en büyük alışverişim ne kadardı? | query_transactions `[{"limit": 1, "category": "GROCERY", "sort": "amount_desc", "date_to": "2026-12-31", "date_from": "2026-01-01"}]` | Bu yıl marketteki en büyük alışverişim 2.496,61 TL tutarındaydı. |
