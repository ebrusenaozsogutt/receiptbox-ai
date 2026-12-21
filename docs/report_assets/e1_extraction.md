**Tablo E1-1. Fiş okuma: alan doğruluğu.** 105 gerçek fiş (test bölümü; toplam 144 etiketli fişin mağazaya göre ayrılmış kısmı, geliştirme bölümündeki mağazalar burada yok). Model gemini-3.5-flash-lite (ücretsiz plan). Yalnızca sahibinin doğruladığı alanlar sayıldı; n her alan için ayrıdır. Köşeli parantez: %95 bootstrap güven aralığı.

| Sistem | Mağaza | Tarih | Toplam | Kategori | Ürün kalemleri F1 |
|---|---|---|---|---|---|
| S1: kurallar (regex) | %16,7 [%3,3 – %30,0] (n=30) | %61,0 [%51,4 – %70,5] (n=105) | %32,4 [%23,8 – %41,9] (n=105) | %0,0 [%0,0 – %0,0] (n=105) | %27,8 [%13,1 – %40,0] (n=30 fiş) |
| S2: dil modeli | %46,7 [%30,0 – %63,3] (n=30) | %79,0 [%70,5 – %86,7] (n=105) | %95,2 [%90,5 – %99,0] (n=105) | %93,3 [%88,6 – %98,1] (n=105) | %86,3 [%76,6 – %95,7] (n=30 fiş) |
| S3: model + doğrulama | %46,7 [%30,0 – %63,3] (n=30) | %80,0 [%72,4 – %87,6] (n=105) | %95,2 [%90,5 – %99,0] (n=105) | %92,4 [%86,7 – %97,1] (n=105) | %86,8 [%77,8 – %95,7] (n=30 fiş) |
| S4: QR önce + S3 (uygulama) | %46,7 [%30,0 – %63,3] (n=30) | %80,0 [%72,4 – %87,6] (n=105) | %95,2 [%90,5 – %99,0] (n=105) | %92,4 [%86,7 – %97,1] (n=105) | %86,8 [%77,8 – %95,7] (n=30 fiş) |

**Tablo E1-2. Ürün kalemleri: kesinlik ve duyarlılık** (ad benzerliği ≥ 85 ve fiyat aynı).

| Sistem | Kesinlik | Duyarlılık | F1 |
|---|---:|---:|---:|
| S1: kurallar (regex) | %40,0 | %21,3 | %27,8 |
| S2: dil modeli | %84,6 | %88,0 | %86,3 |
| S3: model + doğrulama | %85,7 | %88,0 | %86,8 |
| S4: QR önce + S3 (uygulama) | %85,7 | %88,0 | %86,8 |

Notlar:
- S2, S3 ve S4 aynı model cevabını kullanır (fiş başına bir istek); farkları doğrulama ve QR'dır. S1 kategori üretmez, bu yüzden kategoride %0'dır.
- S3'ün doğrulaması 1 fişin cevabını tutarsız bulup reddetti (uygulamada bu fişler boş form ve uyarıyla açılır).
- Süre: önbellekten gelmeyen 98 istekte (tüm çalışmalar) medyan 5,7 sn (ölçüm birkaç güne yayıldığı için çoğu cevap önbellekten okundu). Token sayısı kaydedilmedi.
- S5 (fotoğrafı doğrudan modele gönderme) çalıştırılmadı: uygulama fotoğrafı sunucuya göndermez, S5 yalnızca karşılaştırma içindir.
