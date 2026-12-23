**Tablo E3-1. Asistan değerlendirmesi.** Model: gemini-3.5-flash-lite (ücretsiz plan), istem assistant.v2, tohumlanmış değerlendirme veritabanı, bugün = 26.11.2026; altın cevaplar uygulamadan bağımsız SQL ile hesaplandı. Köşeli parantez: %95 bootstrap güven aralığı.

| Ölçüt | n | Değer [%95 GA] |
|---|---:|---|
| Araç seçimi doğruluğu | 88 | %98,9 [%96,6 – %100,0] |
| 'Geçen ay' için doğru yıl ve ay | 14 | %100,0 [%100,0 – %100,0] |
| Cevap doğruluğu (tüm sorular) | 88 | %95,5 [%90,9 – %98,9] |
| Sayısal doğruluk (sayı içeren altın cevaplar) | 61 | %100,0 [%100,0 – %100,0] |
| Doğru 'kayıt yok' cevabı | 10 | %100,0 [%100,0 – %100,0] |
| Kapsam dışı soruyu doğru geri çevirme | 4 | %100,0 [%100,0 – %100,0] |
| Halüsinasyon: modelin İLK cevabında araçta olmayan sayı | 88 | %1,1 [%0,0 – %3,4] |
| Son cevapta araçta olmayan sayı | 88 | %0,0 [%0,0 – %0,0] |
| Cevap süresi (canlı istekler) | 88 | medyan 6,0 sn, p95 12,0 sn |

**Tablo E3-2. Soru gruplarına göre sonuç.**

| Grup | n | Doğru araç | Doğru cevap |
|---|---:|---:|---:|
| Kategori + dönem | 16 | 16 | 16 |
| Karşılaştırma | 10 | 10 | 10 |
| Taksit | 8 | 7 | 6 |
| Tek mağaza | 12 | 12 | 12 |
| Kayıtta olmayan | 8 | 8 | 8 |
| Kapsam dışı | 4 | 4 | 4 |
| Ürün, garanti, iade, belge | 12 | 12 | 11 |
| En pahalı / sayım | 8 | 8 | 7 |
| Göreli dönem (geçen yıl, son 3 ay) | 10 | 10 | 10 |

**Tablo E3-3. Yanlış cevaplar (hata analizi).**

| No | Soru | Çağrılan araç ve argümanlar | Cevap |
|---|---|---|---|
| E04 | Bu yıl marketteki en büyük alışverişim ne kadardı? | query_transactions `[{"limit": 1, "sort": "amount_desc", "date_from": "2026-01-01", "date_to": "2026-12-31", "category": "GROCERY"}]` | Bu yıl marketteki en büyük alışverişin 2.496,61 TL tutarındaydı. |
| F04 | Televizyonun iade süresi ne zaman bitiyor? | get_upcoming_deadlines `[{"types": ["RETURN"]}]` | Televizyonunun iade süresi 28 Kasım 2026 tarihinde bitiyor. |
| G06 | Koçtaş taksitleri ne zaman bitiyor? | search_products search_products query_transactions `[{"query": "Koçtaş"}, {}, {"merchant": "Koçtaş"}]` | Bulduğum 1 alışveriş: - 10 Haziran 2026, Koçtaş: 13.500,00 TL |
| G07 | Zara taksitlerim ne zaman bitecek? | search_products search_products query_transactions get_upcoming_deadlines get_installment_schedule `[{"query": "Zara"}, {}, {"merchant": "Zara"}, {"types": ["INSTALLMENT_END"]}, {"start_month": "2026-11"}]` | Kayıtlarında bununla ilgili bilgi bulamadım. |

**Tablo E3-4. İstem sürümlerinin karşılaştırması** (assistant.v1 → assistant.v2, aynı sorular, her sürüm bir kez çalıştırıldı).

| Ölçüt | assistant.v1 | assistant.v2 |
|---|---:|---:|
| Doğru cevap | 85/88 | 84/88 |
| 'Geçen ay' için doğru yıl ve ay | 10/14 | 14/14 |

Düzelen sorular: A02, B02. Bozulan: F04, G06, G07.
Modelin cevabı tamamlayamadığı (süre sınırı ya da servis hatası) sorular: G06; cevap son araç sonucundan şablonla verildi.
Ölçüm birkaç güne yayıldı; önceki günlerde tamamlanamayan bir soru, kalan sorularla birlikte yeniden sorulur (gelen cevaplar önbellektedir).
