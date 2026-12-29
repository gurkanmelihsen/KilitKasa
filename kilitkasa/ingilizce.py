"""Türkçe metinlerin İngilizce karşılıkları. İkililer (tekil, çoğul) sırasındadır ve `adet` değerine göre seçilir."""

_ANA_PENCERE = {
    "bugün": "today",
    "dün": "yesterday",
    "%H.%M": "%H:%M",
    "Kilitlendi: {zaman}": "Locked: {zaman}",
    "%d.%m.%Y": "%d %b %Y",
    "Ayarlar": "Settings",
    "Geri": "Back",
    "Kilitlemeye üç adım": "Three steps to start locking",
    "Dosyaların bu bilgisayardan çıkmaz. Şifreni kimse senin yerine sıfırlayamaz.":
        "Your files never leave this computer. Nobody can reset your password for you.",
    "Ana şifreni belirle": "Set your master password",
    "Bir de kurtarma anahtarı alacaksın; onu kâğıda ya da USB'ye kaydet.":
        "You will also get a recovery key; keep it on paper or a USB drive.",
    "Başla": "Start",
    "Güvenlik soruları": "Security questions",
    "İsteğe bağlı. Şifreni unutursan bu bilgisayarda işe yarar.":
        "Optional. Helps on this computer if you forget your password.",
    "Sağ tık menüsü": "Right-click menu",
    "Dosya ve klasörleri doğrudan Explorer'dan kilitle.": "Lock files and folders straight from File Explorer.",
    "Kullanmaya başla": "Start using it",
    "Şimdilik geç": "Skip for now",
    "Kurtarma anahtarın yok. Şifreni unutursan hiçbir kasan açılmaz.":
        "You have no recovery key. If you forget your password, none of your vaults can be opened.",
    "Oluştur…": "Create…",
    "{ad} açık": "{ad} is open",
    "Açık kalmış ve izlenmiyor; kendiliğinden kilitlenmez.":
        "Left open and not being watched; it will not lock itself.",
    " En geç {sure} sonra.": " In {sure} at the latest.",
    "Şimdi kilitle": "Lock now",
    "Kilitle": "Lock",
    "%{oran}": "{oran}%",
    "Göster": "Show",
    "30 dakika daha ver": "Give 30 more minutes",
    "Kilidi kaldır": "Remove lock",
    "Kilitlemek için dosya ya da klasörü buraya bırak": "Drop a file or folder here to lock it",
    "Klasör seç…": "Choose folder…",
    "Dosya seç…": "Choose files…",
    "Kilitlenecek klasörü seç": "Choose the folder to lock",
    "Kilitlenecek dosyaları seç": "Choose the files to lock",
    "Kilitli ({sayi})": "Locked ({sayi})",
    "Kasa bul…": "Find vaults…",
    "Kasalarda ara": "Search vaults",
    "Kasaların aranacağı klasörü seç": "Choose the folder to search for vaults",
    "Aranıyor…": "Searching…",
    "{sayi} bulundu": "{sayi} found",
    "Okunamadı": "Could not read",
    "Eşleşen kasa yok.": "No matching vaults.",
    "Henüz kilitli bir şey yok.": "Nothing is locked yet.",
    "{adet} kasa daha var; aramayla daralt.": ("{adet} more vault; search to narrow down.",
                                               "{adet} more vaults; search to narrow down."),
    "Aç": "Open",
    "{disk} diski takılı değil": "Drive {disk} is not connected",
    "Klasörünü göster": "Show its folder",
    "Sağlam mı denetle": "Check for damage",
    "Listeden çıkar (kasa silinmez)": "Remove from list (keeps the vault)",
}

_KILAVUZ = {
    "Önce kısa bir tur": "A short tour first",
    "Bitirince program açılır. İleri düğmesiyle ya da sağ ok tuşuyla gez, istediğin bölüme yukarıdan atla.":
        "The app opens when you finish. Move with Next or the right arrow key, or jump to a section above.",
    "Son üç bölümü atlama": "Do not skip the last three sections",
    "Dosyalarını kaybetmene yol açabilecek durumlar orada. Kılavuzu sonra ana penceredeki Kılavuz düğmesinden açabilirsin.":
        "They cover what could make you lose files. You can open the guide later with the Guide button in the main window.",
    "Güvenli kullanım": "Safe use",
    "Önce önemsiz bir dosyayla dene": "Try it on an unimportant file first",
    "Kilitle, aç, içeriğine bak. Alışmadan önemli dosyalara geçme.":
        "Lock it, open it, check its contents. Move on to important files once you are used to it.",
    "Ayrı bir yedek tut": "Keep a separate backup",
    "Önemli dosyalarının bir kopyası başka bir diskte dursun. Ayarlar'daki yedek klasörü kasaların şifreli kopyasını saklar.":
        "Keep a copy of important files on another drive. The backup folder in Settings stores encrypted copies of your vaults.",
    "Kurtarma anahtarını bilgisayardan ayır": "Keep the recovery key off this computer",
    "Kâğıda yaz ya da USB'ye kaydet. Masaüstünde duran anahtarı bulan herkes kasalarını açabilir.":
        "Write it on paper or save it to a USB drive. Anyone who finds a key on your desktop can open your vaults.",
    "Özel dosyaların için bir klasör aç": "Make one folder for private files",
    "Hepsini onun içine koyup tek klasörü kilitle. Masaüstünün ve Belgeler'in tamamı kilitlenemez.":
        "Put them all inside and lock that folder. The whole Desktop or Documents folder cannot be locked.",
    "Kalkmadan önce listeye bak": "Check the list before you leave",
    "Turuncu satır, o öğenin açık ve şifresiz olduğunu söyler. “Şimdi kilitle”ye bas.":
        "An orange row means the item is open and not encrypted. Press “Lock now”.",
    "Ara sıra denetle": "Check now and then",
    "Kasanın yanındaki üç noktadan “Sağlam mı denetle”yi seç. Bozulmayı erken görürsün.":
        "Choose “Check for damage” from the three dots next to a vault. You will notice damage early.",
    "Yanlış kullanım": "Common mistakes",
    ".kilit dosyasını silme": "Do not delete the .kilit file",
    "O dosya kısayol değil, içeriğin kendisidir. Silersen içindekiler de gider.":
        "It is not a shortcut, it is the content itself. If you delete it, everything inside is gone.",
    "Kurtarma anahtarını kilitleme": "Do not lock the recovery key",
    "Anahtarın tek kopyası kasanın içindeyse, şifreni unuttuğunda ona da ulaşamazsın.":
        "If the only copy is inside a vault, you cannot reach it when you forget your password.",
    "Tek kopyayı kasaya emanet etme": "Do not trust a vault with your only copy",
    "Kilitlemek yedeklemek değildir. Disk bozulursa kasa da bozulur.":
        "Locking is not a backup. If the drive fails, the vault fails with it.",
    "Program ve oyun klasörlerini kilitleme": "Do not lock program or game folders",
    "Dosyalarını bulamayan program çalışmaz. Belge, resim ve arşiv kilitle.":
        "A program that cannot find its files will not run. Lock documents, pictures and archives.",
    "Kilitlenirken bilgisayarı zorla kapatma": "Do not force the computer off while locking",
    "Yarım kalan iş sonraki açılışta toparlanır, ama o ana kadar dosya şifresiz kalır.":
        "Unfinished work is recovered at the next start, but the file stays unencrypted until then.",
    "Şifreni başkasıyla paylaşma": "Do not share your password",
    "Tek şifre bütün kasalarını açar. Paylaştıysan Ayarlar'dan değiştir.":
        "One password opens all your vaults. If you shared it, change it in Settings.",
    "Riskler": "Risks",
    "Unutulan şifrenin arka kapısı yok": "There is no back door",
    "Şifren, kurtarma anahtarın ve güvenlik soruların yoksa içerik geri gelmez. Geliştirici de açamaz.":
        "Without your password, recovery key or security questions, the content is gone. The developer cannot open it either.",
    "Açıkken koruma yok": "No protection while open",
    "Açtığın dosya, yeniden kilitlenene kadar diskte şifresiz durur.":
        "An opened file stays unencrypted on the drive until it is locked again.",
    "Büyük dosya kapanışa yetişmeyebilir": "A large file may miss the shutdown",
    "Bilgisayar kapanırken Windows süre tanımazsa öğe açık kalır. Büyük dosyaları kapatmadan önce kendin kilitle.":
        "If Windows does not allow enough time at shutdown, the item stays open. Lock large files yourself first.",
    "Eski izler kalabilir": "Old traces may remain",
    "SSD'de silinen orijinalin izi, OneDrive'da eski sürümü, Windows'ta resmin küçük önizlemesi kalabilir.":
        "Traces of the deleted original on an SSD, an old version in OneDrive or a picture thumbnail in Windows may remain.",
    "Kayıp olmayacağına söz verilemez": "Nobody can promise zero loss",
    "Program orijinali şifreli kopyayı doğrulamadan silmez, ama bağımsız bir denetimden geçmedi. Yedeğin olsun.":
        "The app never deletes the original before verifying the encrypted copy, but it has had no independent audit. Keep a backup.",
    "Kılavuz": "Guide",
    "Kılavuzu geç": "Skip the guide",
    "İleri": "Next",
    "Programa geç": "Go to the app",
    "Kullanım kılavuzu": "User guide",
    "Hoş geldin, burası kullanım kılavuzu": "Welcome, this is the user guide",
    "Kurulum": "Setup",
    "Kuruluma geç": "Go to setup",
    "Kilitleyince ne olur?": "What does locking do?",
    "Dosya kasaya girer": "A file goes into a vault",
    "Yerine adı .kilit ile biten şifreli bir kasa gelir. Şifren olmadan içi okunamaz.":
        "An encrypted vault ending in .kilit takes its place. Nobody can read it without your password.",
    "Klasör yerinde kalır": "A folder stays where it is",
    "İçindekiler, dosya adları dahil, klasördeki tek bir kasada toplanır.":
        "Its contents, file names included, go into a single vault inside the folder.",
    "Renk durumu söyler": "Colour shows the state",
    "Yeşil kilitli, turuncu açık demektir.": "Green means locked, orange means open.",
    "foto.png": "photo.png",
    "herkes açabilir": "anyone can open it",
    "Tatil": "Holiday",
    "klasör, 12 dosya": "folder, 12 files",
    "şifresiz açılmaz": "needs your password",
    "Nasıl kilitlerim?": "How do I lock something?",
    "Sürükle bırak": "Drag and drop",
    "Dosyayı ya da klasörü ana pencereye bırak ve ana şifreni gir.":
        "Drop the file or folder on the main window and enter your master password.",
    "Sağ tıkla": "Right-click",
    "Explorer'da dosyaya sağ tıklayıp “Şifrele”yi, klasöre sağ tıklayıp “Kilitle / Kilidi aç”ı seç.":
        "In File Explorer, right-click a file and choose “Encrypt”, or a folder and choose “Lock / Unlock”.",
    "Menüde göremiyorsan": "If it is not in the menu",
    "Windows 11'de “Diğer seçenekleri göster”e bas (Shift+F10). Yine yoksa sağ tık menüsünü Ayarlar'dan aç.":
        "On Windows 11, choose “Show more options” (Shift+F10). If it is still missing, turn the menu on in Settings.",
    "Buraya bırak": "Drop it here",
    "ya da": "or",
    "Kopyala": "Copy",
    "Özellikler": "Properties",
    "Nasıl açarım?": "How do I open it?",
    "Çift tıkla": "Double-click",
    "Kilitli dosyaya ya da klasörün içindeki KİLİTLİ.kilit dosyasına çift tıkla, şifreni gir.":
        "Double-click the locked file, or the .kilit file inside the folder, and enter your password.",
    "İşin bitince kapat": "Close it when you are done",
    "Birkaç saniye sonra kendiliğinden kilitlenir. Kapandığı anlaşılamazsa Ayarlar'daki süreyi bekler.":
        "It locks itself after a few seconds. If closing cannot be detected, it waits for the time set in Settings.",
    "Şifreyi tamamen kaldır": "Remove the password for good",
    "Listede “Kilidi kaldır”a bas. Dosya eski haline döner, kendiliğinden açılmaz ve bir daha şifre sormaz.":
        "Press “Remove lock” in the list. The file goes back to normal, does not open by itself and never asks for a password again.",
    "rapor.docx": "report.docx",
    "kilitli": "locked",
    "açık": "open",
    "çift tıkla": "double-click",
    "kapat": "close",
    "Neyi kaybetmemelisin?": "What must you not lose?",
    "Ana şifren": "Your master password",
    "İstediğin zaman değiştirebilirsin. Unutursan kimse senin yerine sıfırlayamaz; kurtarma anahtarın ya da güvenlik soruların gerekir.":
        "You can change it at any time. If you forget it, nobody can reset it for you; you need your recovery key or your security questions.",
    "Bir kez gösterilir. Kâğıda yaz ya da USB'ye kaydet, kasalarla aynı yerde tutma. Doğru yazdığını Ayarlar'daki “Sına” ile denetle.":
        "It is shown once. Keep it on paper or a USB drive, away from your vaults. Check that you wrote it correctly with “Test” in Settings.",
    "Kasa dosyaları": "Your vault files",
    "Bir .kilit dosyasını silersen içindekiler de gider. Önemli dosyalarının yedeğini tut.":
        "Deleting a .kilit file deletes what is inside. Keep a backup of important files.",
}

_KOSULLAR = {
    "Kullanım koşulları": "Terms of use",
    "Gizlilik": "Privacy",
    "Koşullar ve gizlilik": "Terms and privacy",
    "KilitKasa'yı kullanmadan önce iki kısa metni sonuna kadar oku.": "Read two short texts to the end before using KilitKasa.",
    "Kullanım koşullarını okudum, anladım; kabul ve taahhüt ediyorum.":
        "I have read, understood and accept the terms and undertake to follow them.",
    "Metnin sonuna in ve oradaki kutuyu işaretle.": "Go to the end of the text and tick the box there.",
    "Sıradaki metne geç": "Go to the next text",
    "Devam ederek kullanım koşullarına uymayı kabul ve taahhüt edersin.":
        "By continuing you accept the terms of use and undertake to follow them.",
    "Gizlilik ve aydınlatma metnini okudum.": "I have read the privacy notice.",
    "Kabul et ve devam et": "Accept and continue",
    "Kabul etmiyorum, çık": "I do not accept, exit",
    "Hakkında": "About",
    "Öneri ya da sorun bildir": "Send a suggestion or report a problem",
    "GitHub'daki formu tarayıcında açar. GitHub hesabı gerekir ve yazdıkların herkese açık olur; şifreni ya da özel bilgini yazma.":
        "Opens the form on GitHub in your browser. It needs a GitHub account and what you write is public; do not include your password or private information.",
    "Yaz…": "Write…",
    "Kullanım koşulları, sorumluluk sınırı ve hangi bilginin nerede durduğu.":
        "Terms of use, limit of liability and which information is kept where.",
    "Oku": "Read",
    "Üçüncü taraf lisansları": "Third-party licenses",
    "Programın içindeki açık kaynak bileşenlerin lisans metinleri.": "License texts of the open source components in the app.",
    "Lisanslar": "Licenses",
}

_AYARLAR = {
    "Sistem": "System",
    "Açık": "Light",
    "Koyu": "Dark",
    "Kapalı": "Off",
    "5 dk": "5 min",
    "15 dk": "15 min",
    "30 dk": "30 min",
    "1 saat": "1 hour",
    "Kilitleme": "Locking",
    "Explorer'da “Şifrele” ve “Kilitle / Kilidi aç”. Windows 11'de “Diğer seçenekleri göster” altında.":
        "“Encrypt” and “Lock / Unlock” in File Explorer. On Windows 11 they are under “Show more options”.",
    "Kapatınca kilitle": "Lock when closed",
    "Açtığın dosyayı ya da klasör penceresini kapatınca birkaç saniye içinde kilitlenir.":
        "Locks a few seconds after you close the file or the folder window.",
    "En geç kilitlenme": "Lock at the latest after",
    "Açık unutulan öğeler bu süre sonunda kilitlenir.": "Items you forget to close are locked after this time.",
    "Ekran kilitlenince kilitle": "Lock with the screen",
    "Win+L ile ekranı kilitlediğinde açık öğeler de kilitlenir.":
        "Open items are locked too when you lock the screen with Win+L.",
    "Bilgisayar kapanırken kilitle": "Lock at shutdown",
    "Kapatınca, yeniden başlatınca ya da oturumu kapatınca açık öğeler de kilitlenir.":
        "Open items are locked when you shut down, restart or sign out.",
    "Bu bilgisayarda Windows programlara yalnızca {saniye} sn tanıyor; büyük öğeler açık kalabilir.":
        "Windows on this computer gives programs only {saniye} s, so large items may stay open.",
    "Açık kalanları hatırlat": "Remind me of open items",
    "Oturum açtığında kilitlenmemiş öğe varsa bu pencere gelir.":
        "Shows this window when you sign in and something was left unlocked.",
    "Şifre": "Password",
    "Ana şifre": "Master password",
    "Kasaların hepsi yeni şifreye geçirilir.": "All your vaults move to the new password.",
    "Değiştir…": "Change…",
    "Kurtarma anahtarı": "Recovery key",
    "Var. Doğru sakladığını sına; kaybettiysen yenisini üret.":
        "You have one. Test that you saved it correctly; if you lost it, create a new one.",
    "Yok. Şifreni unutursan hiçbir kasan açılmaz.": "None. If you forget your password, no vault can be opened.",
    "Yenisini üret…": "Create new…",
    "Sına…": "Test…",
    "Kâğıda ya da dosyaya kaydettiğin anahtarı yaz; doğru olup olmadığına bakılır. Hiçbir şey değişmez.":
        "Type the key you saved on paper or in a file to check that it is correct. Nothing is changed.",
    "Kurtarma anahtarın doğru": "Your recovery key is correct",
    "Şifreni unutursan bununla yeni şifre belirleyebilirsin. Güvenli yerinde sakla.":
        "If you forget your password, you can set a new one with it. Keep it in its safe place.",
    "Kurulu. Yalnızca bu bilgisayarda çalışır.": "Set up. They only work on this computer.",
    "Kur…": "Set up…",
    "Kaldır": "Remove",
    "Şifreyi hatırla": "Remember password",
    "Doğru girdikten sonra bu süre boyunca yeniden sorulmaz. Ekran kilitlenince unutulur.":
        "You are not asked again for this long. Forgotten when the screen is locked.",
    "Diğer": "Other",
    "Yedek klasörü": "Backup folder",
    "Kapalı. Seçersen her kilitlemede kasanın şifreli bir kopyası oraya da konur.":
        "Off. If you choose one, an encrypted copy of the vault goes there every time you lock.",
    "Seç…": "Choose…",
    "Yedeği kapat": "Turn off",
    "Kasaların şifreli kopyası nereye konsun?": "Where should the encrypted copies go?",
    "Dosya adını gizle": "Hide file names",
    "Tek dosya kilitlenince kasanın adı “kilitli-3f9ac2d1.kilit” gibi olur. Gerçek ad yalnızca bu programda görünür, "
    "açınca geri gelir. Klasörlerde içindeki adlar zaten gizlidir.":
        "A locked file gets a name like “kilitli-3f9ac2d1.kilit”. The real name is shown only in this app and comes back "
        "when you open it. Names inside folders are always hidden.",
    "Görünüm": "Appearance",
    "Dil (Language)": "Language (Dil)",
    "Sürüm {surum}. Şifren ve dosyaların bu bilgisayardan çıkmaz.":
        "Version {surum}. Your password and files never leave this computer.",
}

_ISLEMLER = {
    "{adet} öğe": ("{adet} item", "{adet} items"),
    "Vazgeç": "Cancel",
    "Durdur": "Stop",
    "Durduruluyor…": "Stopping…",
    "Kapat": "Close",
    "Tamam": "OK",
    "Tekrar dene": "Try again",
    "Kasa": "Vault",
    "Hazırlanıyor…": "Preparing…",
    "yaklaşık {sayi} sn kaldı": "about {sayi} s left",
    "yaklaşık {sayi} dk kaldı": "about {sayi} min left",
    "{saat} sa {dakika} dk": "{saat} h {dakika} min",
    "Beklenmedik hata: {hata}": "Unexpected error: {hata}",
    "Beklenmedik hata:\n{hata}": "Unexpected error:\n{hata}",
    "İşlem yapılamadı": "Could not do that",
    "İşlem durduruldu. Kalan öğeler olduğu gibi duruyor.": "Stopped. The remaining items were left as they are.",
    "Şifre yanlış. Büyük harf ve klavye dilini kontrol et.":
        "Wrong password. Check Caps Lock and the keyboard language.",
    "Caps Lock açık.": "Caps Lock is on.",
    "Şifreni yaz.": "Type your password.",
    "Şifre en az {en_az} karakter olmalı.": "The password needs at least {en_az} characters.",
    "İki şifre aynı değil.": "The two passwords do not match.",
    "Yeni ana şifre": "New master password",
    "Tekrar": "Repeat",
    "Şifreyi göster": "Show password",
    "Şifremi unuttum": "I forgot my password",
    "Birkaç kelimelik bir cümle hem güçlü hem akılda kalıcıdır.":
        "A phrase of a few words is both strong and easy to remember.",
    "En az {en_az} karakter ({uzunluk}/{en_az})": "At least {en_az} characters ({uzunluk}/{en_az})",
    "Zayıf: kolay tahmin edilir": "Weak: easy to guess",
    "İyi": "Good",
    "Güçlü": "Strong",
    "Şifre kontrol ediliyor": "Checking the password",
    "Burası kilitlenemez": "This place cannot be locked",
    "{ad} kilitlenecek": "Lock {ad}",
    "Ana şifreni gir.": "Enter your master password.",
    "{ad} kilitleniyor": "Locking {ad}",
    "{ad} kilitlendi": "{ad} locked",
    "Açmak için kilitli öğeye çift tıkla.": "Double-click the locked item to open it.",
    "Kilitlenemedi": "Could not lock",
    "Bazı öğeler kilitlenmedi": "Some items were not locked",
    "Kilitlendi, dikkat gereken bir şey var": "Locked, but something needs your attention",
    "{adet} öğe kilitlendi.": ("{adet} item locked.", "{adet} items locked."),
    "Kilitlendi. ": "Locked. ",
    "Kilitlendi, ancak yedeği alınamadı. {neden}": "Locked, but the backup failed. {neden}",
    "Şu şifresiz kopyalar hâlâ duruyor:\n": "These unencrypted copies are still there:\n",
    "\nve {sayi} tane daha": "\nand {sayi} more",
    "Açık olduğu programı kapatınca kilitlenir. Başka bir sorun varsa bir dakika sonra yeniden denenecek.":
        "It locks once you close the app it is open in. Any other problem is tried again in a minute.",
    "Kasa hazırlanıyor": "Preparing the vault",
    "Kasa bulunamadı ya da okunamıyor.": "The vault is missing or cannot be read.",
    "Bunlar farklı bir şifreyle kilitlenmiş; o şifreyi gir.":
        "These were locked with a different password; enter that one.",
    "{ad} açılacak": "Open {ad}",
    "Şifreni gir.": "Enter your password.",
    "{ad} açılıyor": "Opening {ad}",
    "{ad}: kilidi kaldır": "Remove the lock from {ad}",
    "İçerik geri çıkar ve şifresiz kalır.": "The content comes back and stays unencrypted.",
    "Bazı öğeler açılmadı": "Some items were not opened",
    "{adet} öğe açıldı.": ("{adet} item opened.", "{adet} items opened."),
    "{ad} artık şifresiz": "{ad} no longer encrypted",
    "İçerik eski yerinde.": "The content is back in its place.",
    "Denetle": "Check",
    "{ad} denetlenecek": "Check {ad}",
    "Kasa açılmadan baştan sona okunup doğrulanır. Şifreni gir.":
        "The vault is read from start to end and verified without opening it. Enter your password.",
    "{ad} denetleniyor": "Checking {ad}",
    "Sorunlu kasa var": "Problem found",
    "Yedeğin varsa bu kasayı ondan geri al.": "If you have a backup, restore this vault from it.",
    "{ad} sağlam": "No damage: {ad}",
    "Kasanın tamamı okundu ve doğrulandı.": "Everything was read and verified.",
    "{ad} şu an açık": "Open now: {ad}",
    "İşin bitince kapat ya da kilitle; şifre tekrar sorulmaz.":
        "Close or lock when done; you won't need the password again.",
    "En geç": "Lock at the latest after",
    "Kilitleniyor…": "Locking…",
    "Kilitlenemedi, {sure} sonra yeniden denenecek.": "Could not lock, will try again in {sure}.",
    "Başka bir programda açık. Orada kapatınca kilitlenecek.": "Open in another app. It will lock once you close it there.",
    "Kapatınca kendiliğinden kilitlenir.": "Locks itself when you close it.",
    "Kapatıldı, birazdan kilitlenecek.": "Closed, will be locked shortly.",
    "Bu programda kapanış anlaşılamıyor; süre dolunca kilitlenir.":
        "Closing cannot be detected in this program; it locks when the time is up.",
    "Hangi programda açık olduğu anlaşılamadı; süre dolunca kilitlenir.":
        "Could not tell which program has it open; it locks when the time is up.",
    "{sayi} öğe açık. Her biri kapatılınca kendiliğinden kilitlenir.":
        "{sayi} items are open. Each locks itself when closed.",
    "\nEn geç {sure} sonra kilitlenir.": "\nLocks in {sure} at the latest.",
    "{ad} kilitli": "Locked: {ad}",
    "Geçici olarak açabilir ya da kilidi tamamen kaldırabilirsin.":
        "You can open it for now or remove the lock for good.",
    "Kilitlendikten sonra eklenen dosyalar şifresiz duruyor. Açıp tekrar kilitlersen onlar da kilitlenir.":
        "Files added after locking are not encrypted. Open and lock again to include them.",
}

_SIMGE = {
    "KilitKasa: {adet} öğe açık": ("KilitKasa: {adet} item open", "KilitKasa: {adet} items open"),
    "KilitKasa: şifre hatırlanıyor": "KilitKasa: remembering the password",
    "{adet} açık öğe kilitleniyor.": ("Locking {adet} open item.", "Locking {adet} open items."),
    "“{ad}” öğesini kilitle": "Lock “{ad}”",
    "KilitKasa'yı aç": "Open KilitKasa",
    "Hepsini kilitle": "Lock all",
    "Şifreyi unut": "Forget the password",
    "{ad} kilitlenemedi": "{ad} could not be locked",
    "{ad} artık yerinde değil": "{ad} is no longer there",
    "{ad} yedeklenemedi": "{ad} could not be backed up",
    "Şifreli kopyası eski yerine kondu.": "Its encrypted copy was put back in its place.",
    "Silinmiş ya da taşınmış; izleme bırakıldı.": "It was deleted or moved; no longer watching it.",
}

_SIFRE = {
    "Devam": "Continue",
    "Değiştir": "Change",
    "Kaydet": "Save",
    "Kaydediliyor": "Saving",
    "Metin": "Text",
    "İlk evcil hayvanının adı?": "Name of your first pet?",
    "İlkokul öğretmeninin adı soyadı?": "Full name of your primary school teacher?",
    "Çocukken oturduğun sokak?": "Street you lived on as a child?",
    "İlk telefonunun modeli?": "Model of your first phone?",
    "En yakın çocukluk arkadaşının adı?": "Name of your best childhood friend?",
    "Annenin doğduğu ilçe?": "Town where your mother was born?",
    "Kilitlediğin her şey bu şifreyle açılır. Unutursan diye sonraki adımda bir kurtarma anahtarı alacaksın.":
        "Everything you lock opens with this password. In the next step you get a recovery key in case you forget it.",
    "Ana şifre hazırlanıyor": "Preparing the master password",
    "Kurtarma anahtarın": "Your recovery key",
    "Şifreni unutursan kasaların bununla açılır. Bir daha gösterilmez.":
        "Opens your vaults if you forget your password. It is not shown again.",
    "Dosyaya kaydet…": "Save to file…",
    "Kâğıda yaz ya da USB'ye kaydet.": "Write it down or save it to a USB drive.",
    "Bunu ele geçiren kasalarını açabilir. Kilitlediğin klasörün içine koyma.":
        "Anyone who gets this can open your vaults. Do not put it in a folder you lock.",
    "Güvenli bir yere kaydettim": "I saved it somewhere safe",
    "Önce kaydettiğini işaretle.": "First tick that you saved it.",
    "Kurtarma anahtarını kaydet": "Save the recovery key",
    "KilitKasa kurtarma anahtarı.txt": "KilitKasa recovery key.txt",
    "KilitKasa kurtarma anahtarı\n\n{anahtar}\n\nAna şifreni unutursan “Şifremi unuttum” ile bunu gir.\n"
    "Bu anahtarı ele geçiren kasalarını açabilir; kasalarla aynı yerde tutma.\n":
        "KilitKasa recovery key\n\n{anahtar}\n\nIf you forget your master password, enter this under “I forgot my password”.\n"
        "Anyone who gets this key can open your vaults; do not keep it next to them.\n",
    "Kaydedildi: {ad}": "Saved: {ad}",
    "Buraya kaydedilemedi, başka yer seç.": "Could not save here, choose another place.",
    "Önce ana şifreni gir.": "First enter your master password.",
    "Yeni kurtarma anahtarı": "New recovery key",
    "Yenisi kasalarına yazılır, eskisi bu kasalarda artık çalışmaz. Önce ana şifreni gir.":
        "The new one is written to your vaults and the old one stops working on them. First enter your master password.",
    "Kurtarma anahtarı hazırlanıyor": "Preparing the recovery key",
    "Şifreni unutursan {sayi} cevabın hepsi istenir. Soruyu listeden seç ya da kendin yaz.":
        "If you forget your password, you will need all {sayi} answers. Choose a question or write your own.",
    "Cevapları bilen ve bu Windows oturumuna giren biri kasalarını açabilir. Sosyal medyadan bulunamayacak cevaplar seç. "
    "Yalnızca bu bilgisayarda çalışır.":
        "Someone who knows the answers and gets into this Windows session can open your vaults. Choose answers that cannot be "
        "found on social media. Works only on this computer.",
    "Güvenlik soruların hazır": "Your security questions are ready",
    "Şifreni unutursan “Şifremi unuttum” ile kullanırsın.":
        "If you forget your password, use them under “I forgot my password”.",
    "Şifreni mi unuttun?": "Forgot your password?",
    "Elinde olanı seç.": "Choose what you have.",
    "Kurtarma anahtarım var": "I have my recovery key",
    "Güvenlik sorularını cevaplayacağım": "I will answer the security questions",
    "Hiçbiri yok": "I have neither",
    "5'li 5 gruptan oluşur. Tire ve büyük harf önemli değil.":
        "Five groups of five. Dashes and capital letters do not matter.",
    "Anahtar deneniyor": "Trying the key",
    "Hepsini cevapla. Büyük harf ve noktalama önemli değil.":
        "Answer all of them. Capitals and punctuation do not matter.",
    "Cevaplar deneniyor": "Trying the answers",
    "Yeni ana şifreni belirle": "Set your new master password",
    "Kasaların bundan sonra bu şifreyle açılır.": "Your vaults open with this password from now on.",
    "Yeni şifre hazırlanıyor": "Preparing the new password",
    "O zaman eski kasalar açılamaz": "Then the old vaults cannot be opened",
    "Şifre, kurtarma anahtarı ya da cevaplar olmadan içerik geri gelmez; arka kapı yok. Yeni bir ana şifreyle başlarsan yeni "
    "kilitlediklerin onunla açılır. Eski kasaların silinmez; şifreyi hatırlarsan yine açılırlar.":
        "Without the password, the recovery key or the answers the content cannot come back; there is no back door. If you start "
        "with a new master password, it opens what you lock from now on. Your old vaults are not deleted; they still open if "
        "you remember the password.",
    "Yeni şifreyle başla": "Start with a new password",
    "Yeni ana şifren hazır": "Your new master password is ready",
    "Eski kasaların eski şifrelerini istemeye devam eder.": "Your old vaults keep asking for their old passwords.",
    "Ana şifreyi değiştir": "Change the master password",
    "Önce şu anki ana şifreni gir.": "First enter your current master password.",
    "Eski şifremi başkası biliyor olabilir (daha uzun sürer)": "Someone may know my old password (takes longer)",
    "Ana şifren hazır": "Your master password is ready",
    "{adet} kasa yeni şifreye geçirilecek.": ("{adet} vault will move to the new password.",
                                              "{adet} vaults will move to the new password."),
    "Eski sürümle kilitlenmiş; yalnızca eski şifresiyle açılır.":
        "Locked with an old version; opens only with its old password.",
    "Ana şifre değiştiriliyor": "Changing the master password",
    "Farklı bir şifreyle kilitli; o şifreyle açılmaya devam eder.":
        "Locked with a different password; it still opens with that one.",
    "\nEski şifreyle açılmaya devam eder.": "\nIt still opens with the old password.",
    "Önce açık öğeleri kilitle": "Lock the open items first",
    "Baştan şifreleme sırasında açık öğe kalırsa eski anahtarla kilitlenir.":
        "Items left open while everything is re-encrypted would be locked with the old key.",
    "Açık öğeler": "Open items",
    "Yeni şifreye geçti, ancak yedeği yenilenemedi. {neden}":
        "Moved to the new password, but its backup was not renewed. {neden}",
    "Durduruldu; ana şifren değişmedi. O ana kadar geçirilen kasalar yeni şifreyle, diğerleri eskisiyle açılır. "
    "Aynı yeni şifreyle tekrarlarsan tamamlanır.":
        "Stopped; your master password has not changed. Vaults done so far open with the new password, the others with the old "
        "one. Repeat with the same new password to finish.",
    "Şu kopyalar hâlâ eski şifreyle açılıyor; gerekmiyorlarsa sil:\n":
        "These copies still open with the old password; delete them if you don't need them:\n",
    "Kasalar baştan şifreleniyor": "Re-encrypting the vaults",
    "Diski takılı olmadığı için yenilenemedi. Eski şifreni, bu kasayı bir kez açıp yeniden kilitleyene kadar sakla.":
        "Could not be renewed because its drive is not connected. Keep your old password until you open and lock this vault again.",
    "Bundan sonra yeni şifreni kullan.": "Use your new password from now on.",
    " Güvenlik soruların varsa yeniden kurman gerekir.":
        " If you had security questions, you need to set them up again.",
    "Ana şifren değişti": "Your master password has changed",
    "Ana şifren değişti, bazı kasalar eskisinde kaldı":
        "Your master password has changed, but some vaults still use the old one",
    "İşlem tamamlanmadı": "Not finished",
}

_HATALAR = {
    "Şifre yanlış.": "Wrong password.",
    "Ana şifre kaydı okunamadı:\n{yol}": "The master password record cannot be read:\n{yol}",
    "Ana şifre kaydı bozuk.": "The master password record is damaged.",
    "Bu kasa senin anahtarını taklit ediyor; başkası hazırlamış olabilir. Açılmadı.":
        "This vault imitates your key; someone else may have made it. It was not opened.",
    "Bu bilgisayarda kurtarma anahtarı kurulmamış.": "There is no recovery key on this computer.",
    "Burada kurtarma anahtarı kurulmamış.": "No recovery key was set here.",
    "Bu kurtarma anahtarı uymuyor.": "This recovery key does not fit.",
    "Kurtarma anahtarı 5'li 5 gruptan oluşur. Eksik ya da fazla harf var.":
        "A recovery key has five groups of five. Some characters are missing or extra.",
    "Kurtarma anahtarında bir harf yanlış yazılmış.": "One character of the recovery key is mistyped.",
    "{sayi} farklı soru seç.": "Choose {sayi} different questions.",
    "Her cevap en az {en_az} harf ya da rakam içermeli.": "Each answer needs at least {en_az} letters or digits.",
    "Cevaplar birbirinden farklı olmalı.": "The answers must be different from each other.",
    "Güvenlik soruları kurulmamış.": "Security questions are not set up.",
    "Güvenlik soruları yalnızca kurulduğu Windows hesabında çalışır. Kurtarma anahtarını kullan.":
        "Security questions work only in the Windows account they were set up in. Use your recovery key.",
    "Cevaplardan en az biri yanlış.": "At least one answer is wrong.",
    "Bu kasa farklı bir şifreyle kilitlenmiş.": "This vault was locked with a different password.",
    "Bu kasa eski sürümle kilitlenmiş; yalnızca şifresiyle açılır.":
        "This vault was locked with an old version; it opens only with its password.",
    "Bu anahtar bu kasaya ait değil.": "This key does not belong to this vault.",
    "Anahtar kaydı bozuk.": "The key record is damaged.",
    "Kasa başlığı bozuk.": "The vault header is damaged.",
    "Kasanın anahtar kaydı bozuk.": "The key record of the vault is damaged.",
    "Bu bir KilitKasa kasası değil ya da bozulmuş.": "This is not a KilitKasa vault, or it is damaged.",
    "Kasa eksik: dosyanın sonu kesilmiş.": "The vault is incomplete: the end of the file is cut off.",
    "Kasa eksik: bilgi kaydı yok.": "The vault is incomplete: its info record is missing.",
    "Kasa bozuk.": "The vault is damaged.",
    "Kasa bozulmuş ya da değiştirilmiş; açılmadı.": "The vault is damaged or was altered; it was not opened.",
    "Kasa içeriği okunamadı.": "The vault content cannot be read.",
    "Kasa beklenmedik bir yol içeriyor; açılmadı.": "The vault contains an unexpected path; it was not opened.",
    "Kasa desteklenmeyen bir öğe içeriyor; açılmadı.": "The vault contains an unsupported item; it was not opened.",
    "Kasa bulunamadı; başka bir pencerede açılmış olabilir.":
        "The vault was not found; it may have been opened in another window.",
    "Yazılan kasa doğrulanamadı. Hiçbir şey silinmedi.": "The new vault could not be verified. Nothing was deleted.",
    "Diskte yeterli boş yer yok. Bu işlem için geçici olarak yaklaşık {boyut} GB gerekiyor.":
        "Not enough free disk space. This needs about {boyut} GB for a short time.",
    "“{ad}” öğesine bağlı büyük bir ek veri var ({akislar}) ve kasaya konamıyor. Hiçbir şey silinmedi.":
        "“{ad}” has a large extra data stream ({akislar}) that does not fit in the vault. Nothing was deleted.",
    "Bağlantı ya da yalnızca bulutta duran öğe kilitlenemez:\n{yol}":
        "Links and cloud-only items cannot be locked:\n{yol}",
    "Öğe kilitlenirken değişti. Hiçbir şey silinmedi.": "The item changed while locking. Nothing was deleted.",
    "Dosya kilitlenirken değişti. Hiçbir şey silinmedi.": "The file changed while locking. Nothing was deleted.",
    "Kilitlenirken içine dosya eklendi ya da bir dosya değişti. Hiçbir şey silinmedi, tekrar dene.":
        "A file was added or changed while locking. Nothing was deleted, try again.",
    "Kilitlenirken yanına aynı adda bir kasa geldi. Hiçbir şey silinmedi.":
        "A vault with the same name appeared while locking. Nothing was deleted.",
    "Bulunamadı:\n{yol}": "Not found:\n{yol}",
    "Bu zaten kilitli bir dosya.": "This file is already locked.",
    "Bu klasör zaten kilitli.": "This folder is already locked.",
    "Bu dosyanın yanında zaten kilitli bir kopyası var.": "There is already a locked copy next to this file.",
    "“{ad}” okunamadı; başka bir programda açık olabilir. Hiçbir şey silinmedi.":
        "“{ad}” cannot be read; it may be open in another program. Nothing was deleted.",
    "Bir dosya başka bir programda açık. Kapatıp tekrar dene. Hiçbir şey silinmedi.":
        "A file is open in another program. Close it and try again. Nothing was deleted.",
    "{ad} (başka bir klasördeki eşi; yeri bulunamadı)": "{ad} (its twin in another folder; location not found)",
    "KilitKasa kurtarılan": "KilitKasa recovered",
    "Yedek klasörüne yazılamadı:\n{klasor}": "Could not write to the backup folder:\n{klasor}",
    "Bir sürücünün tamamı kilitlenemez.": "A whole drive cannot be locked.",
    "Sistem ve program klasörleri kilitlenemez.": "System and program folders cannot be locked.",
    "KilitKasa'nın bulunduğu klasör kilitlenemez.": "The folder KilitKasa runs from cannot be locked.",
    "Masaüstü ve Belgeler gibi ana klasörlerin tamamı kilitlenemez. İçindeki bir alt klasörü seç.":
        "Main folders such as Desktop and Documents cannot be locked as a whole. Choose a folder inside.",
}

_EXPLORER_VE_KOMUTLAR = {
    "Şifrele": "Encrypt",
    "Kilitle / Kilidi aç": "Lock / Unlock",
    "Kilitli öğe": "Locked item",
    "Kilitli öğe (KilitKasa)": "Locked item (KilitKasa)",
    "Kilitli (KilitKasa)": "Locked (KilitKasa)",
    "Dosya ve klasörleri şifreyle kilitler.": "Locks files and folders with a password.",
    "Dosyaları şifreler": "Encrypts files",
    "Klasörleri kilitler ya da açar": "Locks or unlocks folders",
    "Kasaları geçici olarak açar": "Opens vaults temporarily",
    "Kasaların şifresini kalıcı kaldırır": "Removes the lock from vaults for good",
    "Kasaları açmadan sağlam olduklarını doğrular": "Verifies vaults without opening them",
    "Ana şifreyi değiştirir": "Changes the master password",
    "Açık kalan öğe varsa pencereyi gösterir": "Shows the window if something was left open",
    "Sağ tık menüsünü ekler": "Adds the right-click menu",
    "Sağ tık menüsünü kaldırır; kilitli öğeler şifreli kalır":
        "Removes the right-click menu; locked items stay encrypted",
    "çoklu seçim kuyruğunu atla": "skip the multi-selection queue",
    "Sağ tık menüsü eklendi.": "Right-click menu added.",
    "Sağ tık menüsü kaldırıldı. Kilitli öğeler şifreli kaldı.":
        "Right-click menu removed. Locked items stay encrypted.",
    "KilitKasa beklenmedik bir hatayla durdu:\n{hata}": "KilitKasa stopped with an unexpected error:\n{hata}",
}

_GUNCELLEME = {
    "Güncelleme": "Updates",
    "Yeni sürümleri otomatik denetle": "Check for new versions automatically",
    "Günde en çok bir kez GitHub'a sorar, yeni sürüm varsa ana pencerede haber verir. Kapalıyken program internete hiç bağlanmaz.":
        "Asks GitHub at most once a day and tells you in the main window. When off, the app never connects to the internet.",
    "Yeni sürüm var mı?": "Is there a new version?",
    "İndirme sayfasını tarayıcında açar. Sendeki sürüm: {surum}.": "Opens the download page in your browser. Your version: {surum}.",
    "Sayfayı aç": "Open page",
    "Yeni sürüm hazır: {surum}. Sendeki: {eski}.": "New version available: {surum}. Yours: {eski}.",
    "İndirme sayfası": "Download page",
    "Güncelleme ve internet": "Updates and the internet",
    "Seçim senin": "It is your choice",
    "Ayarlar'daki “Yeni sürümleri otomatik denetle” anahtarını istediğin an açıp kapatabilirsin.":
        "Turn “Check for new versions automatically” in Settings on or off at any time.",
    "Açıkken": "When it is on",
    "Günde en çok bir kez GitHub'a son sürümün numarasını sorar. Yenisi varsa ana pencerede görürsün, kendiliğinden bir şey inmez.":
        "It asks GitHub for the latest version number at most once a day. You see new versions in the main window; nothing downloads by itself.",
    "Kapalıyken": "When it is off",
    "Program internete hiç bağlanmaz. Kilitlemek ve açmak için internet hiçbir zaman gerekmez.":
        "The app never connects to the internet. Locking and unlocking never need it.",
    "Ne gönderilir?": "What is sent?",
    "Şifren, dosyaların ve kasa adların gönderilmez. GitHub, her internet sitesi gibi, yalnızca IP adresini görür.":
        "Your password, files and vault names are not sent. GitHub, like any website, only sees your IP address.",
    "Kendin bakmak istersen": "To look yourself",
    "Ayarlar'da “Sayfayı aç”a bas; indirme sayfası tarayıcında açılır.": "Press “Open page” in Settings; the download page opens in your browser.",
    "Nasıl güncellenir?": "How do I update?",
    "Açık öğelerini kilitle, programı kapat ve yeni KilitKasa-Kur.exe dosyasını çalıştır. Şifren, ayarların ve kasaların kalır.":
        "Lock your open items, close the app and run the new KilitKasa-Kur.exe. Your password, settings and vaults are kept.",
}

_KURULUM = {
    "Programı kaldır": "Uninstall the app",
    "Programı, kısayollarını ve sağ tık menüsünü siler. Kasalar şifreli kalır.":
        "Deletes the app, its shortcuts and the right-click menu. Vaults stay encrypted.",
    "Kaldır…": "Uninstall…",
    "KilitKasa kaldırıldı": "KilitKasa was removed",
    "Kalan program dosyaları bu pencere kapanınca silinir.": "The remaining app files are deleted when this window closes.",
    "KilitKasa kurulumu": "KilitKasa setup",
    "KilitKasa'yı kur": "Install KilitKasa",
    "KilitKasa'yı güncelle": "Update KilitKasa",
    "Sürüm {surum}. Yalnızca senin hesabına kurulur; yönetici izni ve internet istemez.":
        "Version {surum}. Installs for your account only; needs no administrator rights and no internet.",
    "Başlat menüsüne eklenir": "Added to the Start menu",
    "Explorer'ın sağ tık menüsüne eklenir": "Added to the right-click menu in File Explorer",
    "Windows Ayarlar'daki uygulamalar listesinden kaldırılabilir": "Can be removed from the apps list in Windows Settings",
    "Masaüstüne kısayol koy": "Put a shortcut on the desktop",
    "Oturum açınca kilitlenmemiş öğeleri hatırlat": "Remind me of unlocked items when I sign in",
    "Kur": "Install",
    "Güncelle": "Update",
    "Kuruluyor…": "Installing…",
    "Birkaç saniye sürer.": "This takes a few seconds.",
    "KilitKasa hazır": "KilitKasa is ready",
    "Kurulum bitti, programı şimdi açabilirsin.": "Setup is complete. You can open the app now.",
    "Kurulum dosyasını Geri Dönüşüm Kutusu'na taşı": "Move the setup file to the Recycle Bin",
    "Açarsan “{ad}” bu pencere kapanınca kutuya taşınır. Kapalıyken olduğu yerde kalır.":
        "If you turn this on, “{ad}” moves to the bin when this window closes. Otherwise it stays where it is.",
    "Yeni sürümleri otomatik denetle (günde bir, internetten)": "Check for new versions automatically (daily, online)",
    "KilitKasa'yı kaldır": "Uninstall KilitKasa",
    "Kilitli dosyaların aranıyor": "Looking for your locked files",
    "Program silinmeden önce diskler taranıyor. Henüz hiçbir şey silinmedi.":
        "Your drives are being searched before the app is removed. Nothing has been deleted yet.",
    "{sayi} klasöre bakıldı": "{sayi} folders checked",
    "{adet} kilitli öğe bulundu": ("{adet} locked item found", "{adet} locked items found"),
    "Program silinince bunlar şifreli kalır ve açılmaz. Önce Vazgeç'e basıp kilitlerini kaldırman önerilir.":
        "Without the app these stay encrypted and cannot be opened. We suggest you press Cancel and remove their locks first.",
    "Kilitli dosya bulunamadı": "No locked files found",
    "KilitKasa'yı kaldırabilirsin.": "You can uninstall KilitKasa.",
    "Şifre bilgilerin ve ayarların silinmez; programı yeniden kurarsan kasaların açılır. Takılı olmayan USB ve diskler taranamaz.":
        "Your password data and settings are kept; if you install the app again, your vaults open. Drives that are not connected cannot be searched.",
    "Anladım: kilitli dosyalarım bu program olmadan açılmaz.": "I understand: my locked files cannot be opened without this app.",
    "{adet} öğe şu an açık ve şifresiz. Önce onları kilitle.":
        ("{adet} item is open and not encrypted. Lock it first.", "{adet} items are open and not encrypted. Lock them first."),
    "Kurulum klasörüne yazılamadı:\n{yol}": "Could not write to the install folder:\n{yol}",
    "Programın eski sürümü (KilitAraci) şu an açık. Açık öğelerini kilitle, penceresini kapat ve yeniden dene.":
        "The old version of the app (KilitAraci) is running. Lock your open items, close its window and try again.",
    "KilitKasa şu an açık. Açık öğelerini kilitle, penceresini kapat ve yeniden dene.":
        "KilitKasa is running. Lock your open items, close its window and try again.",
    "Kısayol oluşturulamadı:\n{yol}": "Could not create the shortcut:\n{yol}",
    "Kurulum programıyla kurulan KilitKasa'yı kaldırır": "Uninstalls the KilitKasa installed by the setup program",
}

METINLER = {**_GUNCELLEME, **_KURULUM, **_ANA_PENCERE, **_KILAVUZ, **_KOSULLAR, **_AYARLAR, **_ISLEMLER, **_SIMGE, **_SIFRE, **_HATALAR, **_EXPLORER_VE_KOMUTLAR}
