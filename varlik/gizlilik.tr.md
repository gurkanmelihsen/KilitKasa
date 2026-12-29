# Gizlilik ve aydınlatma metni

Sürüm 2, 29 Aralık 2026

## Kısaca
KilitKasa şifreni, dosyalarını ya da kullanım bilgini geliştiriciye göndermez. Hesap, reklam ve kullanım takibi yoktur. İnternete yalnızca, sen açık bırakırsan, yeni sürüm var mı diye bakmak için çıkar.

## 1. Kim hazırladı?
Programı GitHub'daki gurkanmelihsen hesabının sahibi geliştirir. Bu metin, 6698 sayılı Kişisel Verilerin Korunması Kanunu (KVKK) göz önünde tutularak, hangi bilginin nerede durduğunu anlatmak için yazıldı.

## 2. Bu bilgisayarda ne saklanır?
Windows hesabındaki %APPDATA%\KilitKasa klasöründe şifreyle sarılmış ana anahtarın, ayarların, kilitli ve açık öğelerin yolları, kilitlenme zamanları, adını gizlediğin dosyaların gerçek adları ve kurduysan güvenlik sorularının metni durur. Hata olursa hatanın türü ve koddaki yeri yazılır, dosya adı yazılmaz. Şifrenin, kurtarma anahtarının ve cevaplarının kendisi bu klasöre kaydedilmez. Kurtarma anahtarını dosyaya kaydetmeyi seçersen dosya senin seçtiğin yere yazılır.

## 3. Neden saklanır?
Yalnızca programın çalışması için: Kasalarını açmak, listelemek, açık kalanları kilitlemek ve ayarlarını hatırlamak. Bu bilgiler geliştiriciye ulaşmaz.

## 4. İnternete ne gider?
Otomatik sürüm denetimi açıksa program günde en çok bir kez GitHub'dan son sürümün numarasını ister. GitHub bu sırada IP adresini, istek zamanını ve isteğin KilitKasa'dan geldiğini görür. Şifren, dosyaların ve kasa adların gönderilmez. Bu denetim isteğe bağlıdır; Ayarlar'dan kapatırsan program internete hiç bağlanmaz.

## 5. GitHub
GitHub, Inc. ABD merkezlidir; bağlantı bilgilerin yurt dışında işlenebilir. Sürüm denetiminde, programı indirirken ve sayfasını açarken GitHub'ın kendi gizlilik bildirimi geçerlidir. Ayarlar'daki öneri düğmesi yalnızca GitHub'ın formunu açar; orada gönderdiklerin ve GitHub kullanıcı adın herkese açık olur. Geliştirici IP adresini görmez; GitHub yalnızca indirme sayısı gibi toplu sayılar gösterir.

## 6. Ne kadar kalır, nasıl silinir?
Bilgiler sen silene kadar bu bilgisayarda kalır. Programı kaldırmak onları silmez; yeniden kurarsan kasalarına ulaşman içindir. Tamamen silmek için önce kasalarının kilidini kaldır, sonra %APPDATA%\KilitKasa klasörünü sil.

## 7. Hakların
KVKK'nın 11. maddesi, verini işleyen kişiden bilgi alma, düzeltme ve silme isteme gibi haklar tanır. Program geliştiriciye veri göndermediği için bu bilgilere doğrudan sen erişir ve silersin. GitHub'ın tuttuğu bilgiler için GitHub'a başvurabilirsin.

## 8. Değişiklikler ve iletişim
Program ileride başka bir bilgi işlerse bu metin değişir ve sana yeniden gösterilir. Soruların için: github.com/gurkanmelihsen/KilitKasa/issues. Orası herkese açıktır; kişisel bilgini yazma.
