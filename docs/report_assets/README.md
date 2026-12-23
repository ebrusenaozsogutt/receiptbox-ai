# Rapor tabloları ve şekilleri (P15)

`ai/experiments/make_report_assets.py` ile her deneyin son gerçek çalışmasından üretilir. Elle yazılmış sayı yoktur. E1 gerçek fişlerle, E2 (eşleştirme) sentetik çiftlerle ölçüldü. E3 için son TAMAMLANMIŞ çalışma kullanılır.

- `e1_extraction.md`: E1 fiş okuma, gerçek fişler: alan doğruluğu, ürün kalemleri (Tablo E1-1, E1-2)
- `e1_fields.png`: E1 fiş okuma: sistemlere göre alan doğruluğu
- `e2_matching.md`: E2 eşleştirme, sentetik çiftler: sistemler ve eşikler (Tablo E2-1, E2-2)
- `e2_pr_curves.png`: E2 eşleştirme, sentetik çiftler: kesinlik-duyarlılık eğrileri
- `e3_assistant.md`: E3 asistan: ölçütler, gruplar, hata analizi (Tablo E3-1 – E3-4)
- `e3_correct_by_group.png`: E3 asistan: gruplara göre doğru cevap oranı
- `e4_privacy.md`: E4 gizlilik: türe göre recall, yanlış pozitif, OCR hatası (Tablo E4-1 – E4-3)
- `e4_recall_by_type.png`: E4 gizlilik: türe göre maskeleme başarısı ve %95 GA
