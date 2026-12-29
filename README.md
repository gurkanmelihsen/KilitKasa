[English](README.en.md)

# KilitKasa

Windows'ta dosya ve klasörleri sağ tıkla şifreleyen, çevrimdışı çalışan küçük bir araç.

![Ana pencere](varlik/ekran-ana.png)

- **Klasör yerinde kalır.** İçindekiler, dosya adları dahil, tek bir şifreli kasaya girer.
- **Tek ana şifre.** Değiştirdiğinde kasalar baştan şifrelenmeden yeni şifreye geçer.
- **Unutursan kurtarma anahtarı.** İstersen yalnızca bu bilgisayarda çalışan güvenlik soruları da kurarsın.
- **Açık unutulmaz.** Açtığın dosyayı kapatınca ya da en geç seçtiğin süre sonunda kendiliğinden kilitlenir.
- **Orijinal en son silinir.** Şifreli kopya diskten okunup doğrulanmadan ve dosyaların bu sırada değişmediği görülmeden hiçbir şey silinmez.
- **Yönetici izni ve internet istemez.** İnternete yalnızca, istersen, yeni sürüm var mı diye bakmak için çıkar. Tarihler ve gizli/salt okunur özellikleri açınca geri gelir.
- **Türkçe ve İngilizce.** Windows'un diliyle açılır; Ayarlar → **Dil (Language)** ile değişir, sağ tık menüsü de uyar.

## Kurulum

### Hazır program

1. Sürümler (Releases) sayfasından `KilitKasa-Kur.exe` dosyasını indir ve çift tıkla. Başka bir şey indirmen gerekmez.
2. **Kur**'a bas. Program Başlat menüsüne, sağ tık menüsüne ve istersen masaüstüne eklenir. Yalnızca senin hesabına kurulur, yönetici izni istemez.
3. **KilitKasa'yı aç**'a bas. Önce kullanım koşullarını ve gizlilik metnini onaylarsın, ardından kullanım kılavuzu gelir; güvenli kullanımı, yanlış kullanımı ve riskleri de anlatır. Sonra ana şifreni ve kurtarma anahtarını kurarsın. Kurulum dosyası olduğu yerde kalır; istersen son ekrandaki anahtarla Geri Dönüşüm Kutusu'na taşıtırsın. Kılavuzu sonra pencerenin üstündeki **Kılavuz** düğmesinden yeniden açabilirsin.

Program dijital olarak imzalı değildir, bu yüzden Windows SmartScreen "Windows kişisel bilgisayarınızı korudu" uyarısı gösterebilir. Dosyayı bu deponun Sürümler sayfasından indirdiysen **Ek bilgi** → **Yine de çalıştır** ile devam edersin.

**Ayarlar → Güncelleme** altında iki seçenek var: **Sayfayı aç** indirme sayfasını tarayıcıda açar, **Yeni sürümleri otomatik denetle** ise günde en çok bir kez GitHub'a son sürümün numarasını sorar ve yenisi varsa ana pencerede haber verir. Şifren, dosyaların ve kasa adların gönderilmez; GitHub yalnızca IP adresini görür. Bu seçim kurulum penceresinde de sorulur. Anahtar kapalıyken program internete hiç bağlanmaz.

Güncellemek için yeni `KilitKasa-Kur.exe` dosyasını çalıştırman yeter; şifren, ayarların ve kasaların kalır. Kaldırmak için programda **Ayarlar → Programı kaldır**'ı, Başlat menüsündeki **KilitKasa'yı kaldır**'ı ya da Windows'un uygulamalar listesini kullan; program silmeden önce diskleri tarar, kilitli dosyalarını listeler ve onayını ister. Kasalar şifreli kalır, bu yüzden önce kilitlerini kaldır. Program klasörünü elle silersen bu uyarı çıkmaz.

Kurmadan kullanmak istersen `KilitKasa.zip` paketini kalıcı bir klasöre çıkarıp `KilitKasa.exe` dosyasını çalıştır. Klasörü taşırsan sağ tık menüsünü yeniden aç.

**İndirdiğin dosyayı denetlemek istersen** aşağıdaki komutun verdiği özeti, Sürümler sayfasındaki SHA-256 değeriyle karşılaştır. Aynıysa dosya eksiksiz inmiş ve yolda değişmemiştir.

```powershell
Get-FileHash .\KilitKasa-Kur.exe
```

### Kaynaktan

Windows 10/11 ve Python 3.12 ya da üstü gerekir.

```powershell
pip install -r requirements.txt
python kilit.pyw
```

## Kullanım

| İşlem | Nasıl |
|---|---|
| Klasör ya da dosya kilitle | Ana pencereye sürükleyip bırak |
| Klasör kilitle | Klasöre sağ tık → **Kilitle / Kilidi aç** |
| Dosya kilitle | Dosyaya sağ tık → **Şifrele** (birden fazla seçilebilir) |
| Geçici aç | Klasördeki `KİLİTLİ.kilit` ya da `.kilit` dosyasına çift tık |
| Yeniden kilitle | Dosyayı ya da klasör penceresini kapat; birkaç saniye sonra kendiliğinden kilitlenir |
| Kilidi kalıcı kaldır | Ana pencerede öğenin yanındaki **Kilidi kaldır** ya da `.kilit` dosyasına sağ tık → **Kilidi kaldır**; içerik yerine döner, kendiliğinden açılmaz |
| Şifremi unuttum | Şifre penceresinde **Şifremi unuttum** |

Windows 11'de menü **Diğer seçenekleri göster** altındadır (Shift+F10). Öğe açıkken saat yanında bir simge durur; ekranı kilitlediğinde (Win+L) ya da bilgisayarı kapattığında açık öğeler de kilitlenir. Ayarlar'da ayrıca yedek klasörü, dosya adını gizleme ve şifreyi kısa süre hatırlama vardır; üçü de kapalı gelir.

![Şifre belirleme penceresi](varlik/ekran-sifre.png)

## Bilmen gereken sınırlar

- **Şifreyi unutursan** yalnızca kurtarma anahtarın ya da bu bilgisayarda kurduğun güvenlik soruları işe yarar. İkisi de yoksa içerik geri gelmez; arka kapı yoktur.
- Güvenlik sorularının cevaplarını bilen ve Windows oturumuna giren biri kasalarını açabilir.
- Kapanış her programda anlaşılamaz. Tarayıcıda açılan PDF gibi sekmeli programlarda kilitleme süreye kalır.
- Kasa dosyasını silersen içerik de gider. Önemli dosyaların ayrı bir yedeğini tut.
- Kilit açıkken dosyalar diskte şifresizdir.
- SSD'de silinen orijinallerin izinin tamamen yok edildiği garanti edilemez. Tüm diski korumak için BitLocker kullan.
- OneDrive gibi eşitleme araçları orijinalin eski sürümünü çevrimiçi çöp kutusunda ya da sürüm geçmişinde tutabilir.
- Windows resimlerin küçük önizlemelerini, Word gibi programlar da otomatik kurtarma kopyalarını kendi klasörlerinde tutabilir. KilitKasa bunları silmez.
- Aynı dosyanın başka klasörde sabit bağı varsa içerik orada şifresiz kalır; kilitleyince uyarı görürsün.
- Kilitleme ve açma sırasında içeriğin boyutu kadar boş disk alanı gerekir. Öğe açıkken şifreli kopyası da gizli olarak yanında durur.
- Bilgisayar kapanırken açık öğeler kilitlenir, ama büyük öğelerde bu sürebilir. Windows'un bekleme ekranında beklemeden kapatırsan, elektrik kesilirse ya da bir program dosyayı hâlâ açık tutuyorsa öğe şifresiz kalır. Windows programları beklemeden sonlandırmaya ayarlıysa (`AutoEndTasks`) yalnızca birkaç saniye vardır; küçük öğeler önce kilitlenir, Ayarlar bu sınırı gösterir. Yarım kalan iş programın sonraki açılışında geri alınır, içerik kaybolmaz. **Açık kalanları hatırlat** ayarı şifresiz kalanı oturum açılışında gösterir.
- Kod bağımsız bir güvenlik denetiminden geçmemiştir.

## Nasıl çalışıyor?

İçerik, rastgele bir **ana anahtardan** türetilen kasaya özel anahtarla, 1 MiB'lık parçalar hâlinde **AES-256-GCM** ile şifrelenir. Ana anahtar her kasanın başında iki ayrı yuvada sarılı durur: biri şifreyle (**scrypt**, N=2¹⁷, r=8, p=1), biri kurtarma anahtarıyla. Şifre değişince yalnızca yuvalar yenilenir. Sabit başlık ve "son parça" işareti her parçayla birlikte doğrulandığından bozulma, değiştirme ve kesilme fark edilir. Şifrelemenin kendisi [`cryptography`](https://cryptography.io) kütüphanesinden gelir.

```
sabit başlık (45 bayt)  imza 8 | tür 1 | ana anahtar kimliği 8 | tuz 16 | nonce öneki 8 | parça boyu 4
yuvalar (2 x 256 bayt)  sıra 4 | şifre yuvası 79 | kurtarma yuvası 60 | özet 16 | boşluk
parça                   uzunluk 4 | AES-GCM(tar akışı) | ek veri = sabit başlık + son parça işareti
```

Sürüm 1 ve 2.0.0 kasaları açılır ve yeniden kilitlenince bu biçime geçer. Eski sürümler bu biçimi açamaz.

Ana şifrenin, kurtarma anahtarının ve cevapların kendisi kaydedilmez. `%APPDATA%\KilitKasa` altında sarılı ana anahtar, ayarlar ve kasaların yolları durur. Güvenlik sorularının yuvası kasalara yazılmaz; yalnızca burada, Windows hesabına bağlı (DPAPI) saklanır.

Kilitleme adımları: geçici kasaya yaz → diskten okuyup doğrula → orijinalleri kenara al → değişmediklerini denetle → kasayı yerine koy → orijinalleri sil. Geçici açılan içerik hiç değişmediyse yeniden şifrelemek yerine kenarda duran şifreli kopya doğrulanıp geri konur. Bunun için diskin her değişikliği kesin damgalaması gerekir; FAT, exFAT ve ağ disklerinde içerik her seferinde baştan şifrelenir. İşlem herhangi bir adımda kesilirse sonraki açılışta tamamlanır ya da geri alınır; testler her taşıma ve silme adımında kesintiyi dener.

Başkasından gelen kasalara karşı:

- İndirilen kasanın internet işareti içinden çıkan dosyalara geçer, Windows'un uyarıları atlanmaz.
- Program ve betik türündeki dosyalar açılınca kendiliğinden çalıştırılmaz, yalnızca klasöründe gösterilir.
- Senin anahtar kimliğini taklit eden, aşırı bellek isteyen ya da klasörün dışına yazmaya çalışan kasa açılmaz.

## Geliştirme

```powershell
python -X utf8 -m unittest discover -s testler -t . -v
```

```powershell
.\derle.ps1
```

Testler yalnızca geçici klasörlerde çalışır; arayüz testleri ekranda kısa süreli pencereler açar. `derle.ps1` için ayrıca `pip install pyinstaller` gerekir. Programın sürümüyle aynı bir etiket (örneğin `v2.13.0`) gönderildiğinde GitHub Actions paketi derleyip yayımlar.

| Dosya | Görev |
|---|---|
| `kilitkasa/sifreleme.py` | Ana anahtar, yuvalar, kasa başlığı, şifreli akış |
| `kilitkasa/hesap.py` | Ana şifre, kurtarma anahtarı, güvenlik soruları |
| `kilitkasa/kasa.py` | Kilitleme, açma, denetleme, yarım kalan işi kurtarma |
| `kilitkasa/kullanim.py` | Dosyanın kapandığını anlama |
| `kilitkasa/kilitleme.py` | Kilitlemenin bütün adımları: kasa, ad gizleme, kayıt, yedek |
| `kilitkasa/nobetci.py` | Açık öğeleri izleyip kilitleme |
| `kilitkasa/yedek.py` | Kasanın şifreli ikinci kopyası |
| `kilitkasa/tek_kopya.py` | Programın tek süreçte çalışması |
| `kilitkasa/depo.py` | Ayarlar ve kasa listesi |
| `kilitkasa/kabuk.py` | Explorer menüsü |
| `kilitkasa/surum_denetimi.py` | Yeni sürüm denetimi; internete çıkan tek yer |
| `kilitkasa/kurulum.py`, `arayuz/kurucu.py` | Kurma, güncelleme ve kaldırma |
| `kilitkasa/dil.py`, `ingilizce.py` | Dil seçimi ve İngilizce metinler |
| `kilitkasa/arayuz/merkez.py` | İstekleri pencerelere dağıtan merkez |
| `kilitkasa/arayuz/kilavuz.py` | İlk açılışta gelen kullanım kılavuzu |
| `kilitkasa/arayuz/kosullar.py`, `varlik/*.md` | Kullanım koşulları ve gizlilik metni |
| `kilitkasa/arayuz/tepsi.py` | Saat yanındaki simge, ekran kilidi ve kapanış bildirimleri |
| `kilitkasa/arayuz/` | Pencereler, ayarlar, sürükle bırak |
| `testler/test_guvenlik.py` | Bulunup kapatılan açıklar ve veri kaybı yolları |

## Öneri ve sorun bildirme

Programda **Ayarlar → Hakkında → Öneri ya da sorun bildir**, GitHub'daki [formu](https://github.com/gurkanmelihsen/KilitKasa/issues/new/choose) tarayıcıda açar. GitHub hesabı gerekir ve yazdıkların herkese açıktır.

## Güvenlik açığı bildirme

Bulduğun açığı herkese açık yazma; [SECURITY.md](SECURITY.md) nasıl gizlice bildireceğini anlatır.

## Lisans ve koşullar

Kaynak kod [MIT](LICENSE) lisanslıdır. Program ilk açılışta [kullanım koşullarını](varlik/kosullar.tr.md) ve [gizlilik ve aydınlatma metnini](varlik/gizlilik.tr.md) onaylatır, her metnin onay kutusu kendi sonundadır; sonra Ayarlar → **Hakkında** altından okunur. Hazır pakette üçüncü taraf bileşenlerin lisansları da oradadır.
