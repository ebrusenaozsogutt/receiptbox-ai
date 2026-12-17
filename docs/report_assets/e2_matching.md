**Tablo E2-1. Fiş–banka eşleştirme başarısı.** Veri: SENTETİK (uydurma) fiş–banka çiftleri. 1:1: 600 çift, 255 eşleşme; 1:N: 300 çift, 122 eşleşme. Lojistik regresyon aynı özelliklerle, 5 katlı çapraz doğrulama ile. F1, en iyi eşikte; köşeli parantez: %95 bootstrap güven aralığı.

| Tür | Sistem | Ortalama kesinlik (AP) | En iyi eşik | Kesinlik | Duyarlılık | F1 [%95 GA] |
|---|---|---:|---:|---:|---:|---|
| Aynı alışveriş (1:1) | Uygulamanın puanlaması | %97,8 | 82,0 | %94,4 | %92,5 | %93,5 [%91,1 – %95,4] |
| Aynı alışveriş (1:1) | Lojistik regresyon | %98,7 | 27,3 | %91,9 | %98,0 | %94,9 [%92,9 – %96,6] |
| Taksit satırı (1:N) | Uygulamanın puanlaması | %93,2 | 100,0 | %100,0 | %88,5 | %93,9 [%90,0 – %96,7] |
| Taksit satırı (1:N) | Lojistik regresyon | %100,0 | 30,0 | %98,4 | %100,0 | %99,2 [%97,8 – %100,0] |

**Tablo E2-2. Uygulamadaki eşiklerin davranışı (1:1).** Veri: SENTETİK (uydurma) fiş–banka çiftleri.

| Eşik | Uygulama ne yapar | Kesinlik | Duyarlılık | F1 |
|---|---|---:|---:|---:|
| ≥ 95 | Kendisi birleştirir (geri alınabilir) | %99,3 | %53,7 | %69,7 |
| ≥ 70 | Birleştirir ya da kullanıcıya sorar | %78,1 | %99,2 | %87,4 |

Not: Çiftler sentetiktir: 8 mağaza, bankaların yazdığı ad biçimleri, 0-3 gün geç işlenen satırlar, eksik saatler ve zor olumsuz örnekler (aynı mağaza farklı tutar, aynı tutar farklı mağaza, yakın tutar) elle yazılmış kurallarla üretilmiştir. Kuralları yazan, puanlamayı da bildiği için sonuçlar gerçek hayattaki başarıyı göstermez; sistemlerin karşılaştırmasını ve eşiklerin davranışını gösterir. Lojistik regresyon bu üretim kurallarını öğrenebildiği için avantajlıdır. Gerçek veriyle ölçüm yapılamadı: eldeki fişler, hareketlerine erişilebilen kartlarla ödenmemişti.
