# Demo senaryosu (yaklaşık 7 dakika)

Bütün veriler uydurmadır: gerçek fiş, gerçek banka ekranı ya da gerçek kişi yoktur. Tutarlar
`backend/scripts/demo_data.py` dosyasından gelir ve her hazırlıkta aynıdır.

## 1. Hazırlık

### Bir kez yapılacaklar

1. Uygulamada yeni bir hesap aç. E-posta `@example.com` ile bitmeli, örneğin `demo@example.com`. Şifreyi sen belirle.
2. Yapay zekâ iznini **aç** (izin kapalıysa fiş ve banka ekranı okunmaz).
3. Telefona imzalı sürümü kur: [README](../README.md), bölüm 3.5.

### Her demodan önce (aynı gün)

Docker açık, telefon USB ile bağlı olsun. Komutları proje klasöründe PowerShell ile sırayla çalıştır.

Sunucuyu aç:

```powershell
docker compose -f infra/docker-compose.yml up -d
```

Hesabı demo başlangıcına döndür (hesaptaki **her şeyi siler** ve yeniden doldurur; şifren ve telefondaki oturumun kalır):

```powershell
uv run --directory backend python -m scripts.seed_demo --email demo@example.com --reset
```

Üç demo görselini bugünün tarihine göre çiz:

```powershell
uv run --directory backend --with pillow python -m scripts.demo_images
```

Görselleri telefona gönder:

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" push ai/datasets/demo /sdcard/Pictures/
```

Galeride görünmelerini sağla:

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" shell content call --method scan_volume --uri content://media --arg external_primary
```

Telefonu kablo üzerinden sunucuya bağla (kablo çıkarsa yeniden çalıştır):

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" reverse tcp:8000 tcp:8000
```

Sonra uygulamayı kapatıp aç. **Kontrol:** Ana Sayfa'da bu ayın harcaması **26.001,80 TL** olmalı.

İstersen `ai/datasets/demo/2_migros_fisi.png` dosyasını kâğıda bas: demoda kamerayla çekmek daha etkileyici olur.

**Yapay zekâ sınırı:** Bir demo yaklaşık 10 çağrı kullanır, günlük sınır 100'dür ve saat 11.00'de sıfırlanır. Demo günü deney çalıştırma ve başka fiş yükleme.

## 2. Anlatım

| Süre | Ne yap | Ne görünür | Ne söyle |
|---|---|---|---|
| 0.00 | **Ana Sayfa**'yı göster | Bu ay **26.001,80 TL**, geçen ay 39.960,15 TL; iadesi 2 gün sonra biten TV, garantisi 20 gün sonra biten AirPods, %90 dolan Market bütçesi; bu ay ödenecek **3.999,80 TL** | "ReceiptBox ne aldığımı, ne ödeyeceğimi ve garantilerimi hatırlıyor. Harcama ile taksit ödemesi ayrı: taksitli alışveriş harcamaya bir kez, alındığı ayda girer." |
| 0.45 | **Ekle → Banka Ekran Görüntüsü**, `1_banka_ekrani` görselini seç | 4 satır okunur. Hepsiburada satırında "Taksit 3/6 → Hepsiburada alışverişine bağlanacak" yazar | "Görüntü telefondan çıkmıyor. Yazı telefonda okunuyor, kart ve IBAN gibi bilgiler gizleniyor, sunucuya yalnızca bu metin gidiyor." |
| 1.45 | **Seçilenleri Kaydet** | 3 yeni harcama, 1 taksit mevcut alışverişe bağlandı | "Taksit satırı yeni harcama sayılmadı, iki ay önceki alışverişin planına eklendi." |
| 2.15 | **Ekle → Fiş Tara** (ya da **Galeriden Ekle**), Migros fişi | Kontrol ekranı: tarih, 4 ürün, **417,35 TL** | "Yapay zekâ yalnızca metni alanlara ayırıyor. Tutarları program, fişteki yazıyla karşılaştırıyor. Son söz kullanıcıda." |
| 3.00 | **Kaydet** | "Bu fiş mevcut bir harcamayla eşleşti ve birleştirildi." | "Az önceki banka satırı ile bu fiş aynı alışveriş. İki kez sayılmadı. Yanlışsa 'Ayır' ile geri alınır." |
| 3.30 | **Ekle → Galeriden Ekle**, `3_mediamarkt_fisi`, **Kaydet** | 4.299,00 TL; "Bunu ürün olarak takip edelim mi?" | "1.000 TL üstü teknoloji, ev ve giyim alışverişlerinde soruyor." |
| 4.15 | **Evet** | Ürün sayfası: garanti bitişi alıştan 2 yıl sonra, ONAYLANMADI | "Garanti, yasal asgari süreye göre bir öneri. Kaynağı yazıyor, ben onaylayana kadar kesin bilgi gibi gösterilmiyor." |
| 4.45 | **Ana Sayfa** | Bu ay **31.081,55 TL**; Teknoloji bütçesi de %93 ile uyarıda | "Sadece yeni harcamalar eklendi: Migros bir kez, taksit hiç." |
| 5.15 | **Asistan**: "Bu ay teknolojiye ne kadar harcadım?" | **23.298,00 TL** | "Rakamı yapay zekâ hesaplamıyor. Hangi sorguya bakacağını seçiyor, toplamı veritabanı veriyor." |
| 5.45 | "Garantisi yakında bitecek ne var?" | AirPods Pro, 20 gün | "Cevaptaki düğme doğrudan ürüne götürüyor." |
| 6.15 | "Kalan taksitlerim?" | Kalan **33.998,60 TL** | "Hepsiburada'nın bu ayki taksiti az önce banka ekranında görüldü, bu yüzden kalan tutarda yok." (Asistan ayları da listelerse cevabın sonunda "Ödenen taksitler kalan toplama dahil değil" notu çıkmalı.) |
| 6.45 | Kapanış | | "Fiş, banka satırı, taksit ve garanti tek bir alışveriş kaydında birleşiyor." |

Cevapların cümleleri her seferinde biraz değişebilir, rakamlar değişmez.

Taksit cevabında aylar tek tek sayılırsa bu ayın 3.999,80 TL'si Hepsiburada'nın ödenen 1.249,90 TL'sini de içerir. Ayların toplamı bu yüzden kalan tutardan o kadar fazladır.

## 3. Bir şey ters giderse

| Sorun | Yap |
|---|---|
| Fiş okunamadı | Bir kez **Tekrar oku**. Yine olmazsa alanları elle doldurup kaydet: eşleşme yine çalışır. İşyeri `Migros`, tarih dün, tutar `417,35` |
| Banka ekranı okunamadı | **Elle ekle** ya da bu adımı atla, aşağıdaki hazır kayıtları göster |
| Kamera odaklanmıyor | Aynı görseli **Galeriden Ekle** ile seç |
| "Sunucu: bağlantı yok" | Kabloyu kontrol et, `reverse` komutunu yeniden çalıştır |
| Yapay zekâ hiç cevap vermiyor | Canlı bölümü bırak, hazır kayıtlarla devam et |

**Hazır kayıtlarla aynı hikâye** (yapay zekâ gerekmez):

1. **Harcamalar → Köfteci Yusuf** (760,00 TL): "Birleşmiş kayıtlar" altında fiş ve banka satırı birlikte durur.
2. **Harcamalar → Hepsiburada** (7.499,40 TL): 6 taksitlik plan, ilk iki taksit banka satırıyla bağlı.
3. **Ürünler → Samsung 55" TV**: iade süresi 2 gün, garanti ONAYLANMADI.
4. **Ana Sayfa**: asistana sorulacak bilgilerin aynısı.

## 4. Demodan sonra

Yeniden prova için yukarıdaki `--reset` komutu yeterli. Taranan fişlerin artık kullanılmayan dosyalarını silmek için (bir saatten eski olanlar silinir):

```powershell
docker compose -f infra/docker-compose.yml exec backend python -m app.maintenance.orphan_files --apply
```

## 5. Kablosuz demo (isteğe bağlı, henüz telefonda denenmedi)

Varsayılan yol USB kablosudur ve en güvenilir olanıdır. Kablo istemiyorsan telefon, bilgisayarın kendi Wi-Fi ağına bağlanır. Okulun ortak ağı kullanılmaz: bağlantı şifresiz (http) olduğu için parola o ağda okunabilir.

1. Windows'ta **Ayarlar → Ağ ve İnternet → Mobil etkin nokta**'yı aç, telefonu bu ağa bağla.
2. Sunucuyu bu ağa aç (bu PowerShell penceresinde):

```powershell
$env:BACKEND_BIND = "192.168.137.1"
```

```powershell
docker compose -f infra/docker-compose.yml up -d
```

3. Uygulamayı bu adresle derle ve kur:

```powershell
powershell -ExecutionPolicy Bypass -File infra/build_release.ps1 -Server http://192.168.137.1:8000
```

Windows Güvenlik Duvarı sorarsa Docker'a izin ver. Kabloya dönmek için yeni bir PowerShell penceresinde `docker compose ... up -d` komutunu ve derlemeyi (`-Server` olmadan) yeniden çalıştır.
