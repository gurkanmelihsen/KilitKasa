"""İlk açılışta kendiliğinden gelen, sonra üstteki düğmeden açılan kullanım kılavuzu."""
import customtkinter as ctk

from ..dil import cevir, isaret
from ..kasa import KASA_ADI, UZANTI
from . import tema as t


# Kılavuza herkesin görmesi gereken bir bölüm eklenince artırılır; eskisini görmüş olana da bir kez daha gelir.
KILAVUZ_SURUMU = 3


class KilavuzSayfasi(ctk.CTkFrame):
    def __init__(self, pencere):
        super().__init__(pencere, fg_color="transparent")
        self.p, self.yazi = pencere, pencere.yazi
        self._sira, self._ic = 0, None
        self._tuslar = {"<Right>": self.ileri, "<Left>": self.geri, "<Escape>": pencere.kilavuz_bitti,
                        "<Down>": lambda: self._alan.tekerlek(-120), "<Up>": lambda: self._alan.tekerlek(120)}
        for tus, islev in self._tuslar.items():
            pencere.bind(tus, lambda _, i=islev: i())
        self._ciz()

    def destroy(self):
        for tus in self._tuslar:
            self.p.unbind(tus)
        super().destroy()

    def ileri(self):
        self._git(self._sira + 1)

    def geri(self):
        self._git(self._sira - 1)

    def _git(self, sira):
        if 0 <= sira < len(ADIMLAR):
            self._sira = sira
            self._ciz()

    def _ciz(self):
        if self._ic:
            self._ic.destroy()
        self._ic = t.saydam(self, expand=True, fill="both")
        baslik, cizim, satirlar = ADIMLAR[self._sira]
        self._alt_bolum()
        self._ilerleme()
        ctk.CTkLabel(self._ic, text=cevir(baslik), font=self.yazi.baslik, text_color=t.METIN).pack(anchor="w", pady=(10, 8))
        self._alan = t.Kayan(self._ic)
        self._alan.pack(fill="both", expand=True)
        if isinstance(cizim, tuple):
            self._maddeler(*cizim, satirlar)
            return
        sahne = t.kart(self._alan.ic)
        sahne.pack(fill="x", padx=(0, 8), pady=(0, 14))
        icerik = ctk.CTkFrame(sahne, fg_color="transparent")
        icerik.pack(padx=12, pady=20)
        cizim(self, icerik)
        for ad, aciklama in satirlar:
            self._yazi(t.saydam(self._alan.ic, pady=(0, 10)), ad, aciklama, 630)

    def _yazi(self, ust, ad, aciklama, genislik):
        ctk.CTkLabel(ust, text=cevir(ad), font=self.yazi.kalin, text_color=t.METIN, height=20).pack(anchor="w")
        ctk.CTkLabel(ust, text=cevir(aciklama), font=self.yazi.govde, text_color=t.SOLUK, wraplength=genislik,
                     justify="left", height=20).pack(anchor="w")

    def _maddeler(self, simge, renk, zemin, satirlar):
        kutu = t.kart(self._alan.ic)
        kutu.pack(fill="x", padx=(0, 8))
        for sira, (ad, aciklama) in enumerate(satirlar):
            if sira:
                t.ayirici(kutu, padx=(66, 18))
            satir = t.saydam(kutu, padx=18, pady=9)
            t.simge_kutusu(satir, 34, simge, self.yazi.simge, zemin, renk).pack(side="left", anchor="n", padx=(0, 14), pady=3)
            self._yazi(t.saydam(satir, side="left", expand=True), ad, aciklama, 570)

    def _ilerleme(self):
        serit = t.saydam(self._ic)
        for sira in range(len(ADIMLAR)):
            serit.grid_columnconfigure(sira, weight=1, uniform="adim")
            ctk.CTkFrame(serit, width=1, height=4, corner_radius=2, fg_color=t.KILITLI if sira <= self._sira else t.CIZGI
                         ).grid(row=0, column=sira, sticky="ew", padx=3)

    def _alt_bolum(self):
        alt, son = t.saydam(self._ic, side="bottom", pady=(8, 0)), self._sira == len(ADIMLAR) - 1
        if son:
            self._dugme(alt, self.p.kilavuz_sonrasi(), self.p.kilavuz_bitti, "birincil", width=130).pack(side="right")
        else:
            self._dugme(alt, cevir("İleri"), self.ileri, "birincil").pack(side="right")
        if self._sira:
            self._dugme(alt, cevir("Geri"), self.geri, "ikincil").pack(side="right", padx=(0, 8))
        if not son:
            self._dugme(alt, cevir("Kılavuzu geç"), self.p.kilavuz_bitti, "yalin", width=110).pack(side="left")
        ctk.CTkLabel(alt, text=f"{self._sira + 1} / {len(ADIMLAR)}", font=self.yazi.kucuk,
                     text_color=t.SOLUK).place(relx=0.5, rely=0.5, anchor="center")

    def _dugme(self, ust, metin, komut, tur, **secenek):
        return t.dugme(ust, metin, komut, tur, self.yazi.kalin if tur == "birincil" else self.yazi.govde, **secenek)

    def _oge(self, ust, ad, alt, simge=None, acik=None):
        """Dosya ya da klasör kutusu. `acik` None ise kilitle ilgisi olmayan sıradan bir öğedir."""
        renk = {None: {}, False: {"fg_color": t.KILITLI_ZEMIN, "border_color": t.KILITLI},
                True: {"fg_color": t.ACIK_ZEMIN, "border_color": t.ACIK}}[acik]
        kutu = t.kart(ust, **renk)
        resim = ctk.CTkLabel(kutu, text=simge, font=self.yazi.simge, text_color=t.SOLUK) if simge else \
            ctk.CTkLabel(kutu, text="", image=t.kilit_simgesi(22, bool(acik)))
        resim.pack(side="left", padx=(12, 10), pady=8)
        yazi = t.saydam(kutu, side="left", padx=(0, 14), pady=5)
        ctk.CTkLabel(yazi, text=ad, font=self.yazi.kalin, text_color=t.METIN, height=18).pack(anchor="w")
        ctk.CTkLabel(yazi, text=alt, font=self.yazi.kucuk, height=16,
                     text_color={None: t.SOLUK, False: t.KILITLI, True: t.ACIK}[acik]).pack(anchor="w")
        return kutu

    def _ok(self, ust, metin=""):
        kutu = ctk.CTkFrame(ust, fg_color="transparent")
        ctk.CTkLabel(kutu, text=t.Simge.ILERI, font=self.yazi.simge, text_color=t.SOLUK, height=22).pack()
        if metin:
            ctk.CTkLabel(kutu, text=metin, font=self.yazi.kucuk, text_color=t.SOLUK, height=16).pack()
        return kutu

    def icindekiler_cizimi(self, ust):
        t.simge_kutusu(ust, 56, resim=t.kilit_simgesi(32)).grid(row=0, column=0, columnspan=2, pady=(0, 10))
        for sira, (baslik, _, _) in enumerate(ADIMLAR[1:], 1):
            t.dugme(ust, f"{sira + 1}.  {cevir(baslik)}", lambda s=sira: self._git(s), "ikincil", self.yazi.govde, width=280,
                    anchor="w").grid(row=1 + (sira - 1) // 2, column=(sira - 1) % 2, padx=5, pady=4)

    def kasa_cizimi(self, ust):
        satirlar = ((cevir("foto.png"), cevir("herkes açabilir"), t.Simge.RESIM, cevir("foto.png") + UZANTI),
                    (cevir("Tatil"), cevir("klasör, 12 dosya"), t.Simge.KLASOR, cevir("Tatil") + " \\ " + KASA_ADI))
        for sira, (ad, alt, simge, kasa) in enumerate(satirlar):
            self._oge(ust, ad, alt, simge).grid(row=sira, column=0, sticky="ew", pady=5)
            self._ok(ust).grid(row=sira, column=1, padx=22)
            self._oge(ust, kasa, cevir("şifresiz açılmaz"), acik=False).grid(row=sira, column=2, sticky="ew", pady=5)

    def yollar_cizimi(self, ust):
        birak = t.kart(ust, border_width=2)
        birak.pack(side="left")
        ctk.CTkLabel(birak, text=t.Simge.YUKLE, font=self.yazi.simge, text_color=t.SOLUK, height=26).pack(pady=(18, 0))
        ctk.CTkLabel(birak, text=cevir("Buraya bırak"), font=self.yazi.kalin, text_color=t.METIN).pack(padx=46, pady=(2, 16))
        ctk.CTkLabel(ust, text=cevir("ya da"), font=self.yazi.govde, text_color=t.SOLUK).pack(side="left", padx=26)
        menu = t.kart(ust)
        menu.pack(side="left")
        for sira, (ad, secili) in enumerate(((cevir("Kopyala"), False), (cevir("Şifrele"), True), (cevir("Özellikler"), False))):
            satir = ctk.CTkFrame(menu, corner_radius=6, fg_color=t.KILITLI_ZEMIN if secili else "transparent")
            satir.pack(fill="x", padx=6, pady=(6 if not sira else 0, 6 if sira == 2 else 0))
            ctk.CTkLabel(satir, text="", image=t.kilit_simgesi(16) if secili else None, width=20).pack(side="left", padx=(10, 6), pady=3)
            ctk.CTkLabel(satir, text=ad, font=self.yazi.kalin if secili else self.yazi.govde,
                         text_color=t.METIN if secili else t.SOLUK).pack(side="left", padx=(0, 60), pady=3)

    def acma_cizimi(self, ust):
        ad = cevir("rapor.docx")
        for parca in (self._oge(ust, ad, cevir("kilitli"), acik=False), self._ok(ust, cevir("çift tıkla")),
                      self._oge(ust, ad, cevir("açık"), acik=True), self._ok(ust, cevir("kapat")),
                      self._oge(ust, ad, cevir("kilitli"), acik=False)):
            parca.pack(side="left", padx=9)

    def anahtar_cizimi(self, ust):
        for ad, ornek in ((cevir("Ana şifre"), "•" * 14), (cevir("Kurtarma anahtarı"), "-".join(["•" * 5] * 5))):
            kutu = t.kart(ust, fg_color=t.KILITLI_ZEMIN)
            kutu.pack(side="left", padx=8)
            ctk.CTkLabel(kutu, text=ad, font=self.yazi.kalin, text_color=t.METIN, height=20).pack(anchor="w", padx=18, pady=(14, 2))
            ctk.CTkLabel(kutu, text=ornek, font=self.yazi.kod, text_color=t.KILITLI, height=22).pack(anchor="w", padx=18, pady=(0, 14))


ADIMLAR = (
    (isaret("Hoş geldin, burası kullanım kılavuzu"), KilavuzSayfasi.icindekiler_cizimi, (
        (isaret("Önce kısa bir tur"),
         isaret("Bitirince program açılır. İleri düğmesiyle ya da sağ ok tuşuyla gez, istediğin bölüme yukarıdan atla.")),
        (isaret("Son üç bölümü atlama"),
         isaret("Dosyalarını kaybetmene yol açabilecek durumlar orada. Kılavuzu sonra ana penceredeki Kılavuz düğmesinden açabilirsin.")))),
    (isaret("Kilitleyince ne olur?"), KilavuzSayfasi.kasa_cizimi, (
        (isaret("Dosya kasaya girer"),
         isaret("Yerine adı .kilit ile biten şifreli bir kasa gelir. Şifren olmadan içi okunamaz.")),
        (isaret("Klasör yerinde kalır"),
         isaret("İçindekiler, dosya adları dahil, klasördeki tek bir kasada toplanır.")),
        (isaret("Renk durumu söyler"), isaret("Yeşil kilitli, turuncu açık demektir.")))),
    (isaret("Nasıl kilitlerim?"), KilavuzSayfasi.yollar_cizimi, (
        (isaret("Sürükle bırak"), isaret("Dosyayı ya da klasörü ana pencereye bırak ve ana şifreni gir.")),
        (isaret("Sağ tıkla"),
         isaret("Explorer'da dosyaya sağ tıklayıp “Şifrele”yi, klasöre sağ tıklayıp “Kilitle / Kilidi aç”ı seç.")),
        (isaret("Menüde göremiyorsan"),
         isaret("Windows 11'de “Diğer seçenekleri göster”e bas (Shift+F10). Yine yoksa sağ tık menüsünü Ayarlar'dan aç.")))),
    (isaret("Nasıl açarım?"), KilavuzSayfasi.acma_cizimi, (
        (isaret("Çift tıkla"),
         isaret("Kilitli dosyaya ya da klasörün içindeki KİLİTLİ.kilit dosyasına çift tıkla, şifreni gir.")),
        (isaret("İşin bitince kapat"),
         isaret("Birkaç saniye sonra kendiliğinden kilitlenir. Kapandığı anlaşılamazsa Ayarlar'daki süreyi bekler.")),
        (isaret("Şifreyi tamamen kaldır"),
         isaret("Listede “Kilidi kaldır”a bas. Dosya eski haline döner, kendiliğinden açılmaz ve bir daha şifre sormaz.")))),
    (isaret("Neyi kaybetmemelisin?"), KilavuzSayfasi.anahtar_cizimi, (
        (isaret("Ana şifren"),
         isaret("İstediğin zaman değiştirebilirsin. Unutursan kimse senin yerine sıfırlayamaz; kurtarma anahtarın ya da güvenlik soruların gerekir.")),
        (isaret("Kurtarma anahtarın"),
         isaret("Bir kez gösterilir. Kâğıda yaz ya da USB'ye kaydet, kasalarla aynı yerde tutma. Doğru yazdığını Ayarlar'daki “Sına” ile denetle.")),
        (isaret("Kasa dosyaları"), isaret("Bir .kilit dosyasını silersen içindekiler de gider. Önemli dosyalarının yedeğini tut.")))),
    (isaret("Güncelleme ve internet"), (t.Simge.YENILE, t.KILITLI, t.KILITLI_ZEMIN), (
        (isaret("Seçim senin"),
         isaret("Ayarlar'daki “Yeni sürümleri otomatik denetle” anahtarını istediğin an açıp kapatabilirsin.")),
        (isaret("Açıkken"),
         isaret("Günde en çok bir kez GitHub'a son sürümün numarasını sorar. Yenisi varsa ana pencerede görürsün, kendiliğinden bir şey inmez.")),
        (isaret("Kapalıyken"),
         isaret("Program internete hiç bağlanmaz. Kilitlemek ve açmak için internet hiçbir zaman gerekmez.")),
        (isaret("Ne gönderilir?"),
         isaret("Şifren, dosyaların ve kasa adların gönderilmez. GitHub, her internet sitesi gibi, yalnızca IP adresini görür.")),
        (isaret("Kendin bakmak istersen"), isaret("Ayarlar'da “Sayfayı aç”a bas; indirme sayfası tarayıcında açılır.")),
        (isaret("Nasıl güncellenir?"),
         isaret("Açık öğelerini kilitle, programı kapat ve yeni KilitKasa-Kur.exe dosyasını çalıştır. Şifren, ayarların ve kasaların kalır.")))),
    (isaret("Güvenli kullanım"), (t.Simge.TAMAM, t.KILITLI, t.KILITLI_ZEMIN), (
        (isaret("Önce önemsiz bir dosyayla dene"), isaret("Kilitle, aç, içeriğine bak. Alışmadan önemli dosyalara geçme.")),
        (isaret("Ayrı bir yedek tut"),
         isaret("Önemli dosyalarının bir kopyası başka bir diskte dursun. Ayarlar'daki yedek klasörü kasaların şifreli kopyasını saklar.")),
        (isaret("Kurtarma anahtarını bilgisayardan ayır"),
         isaret("Kâğıda yaz ya da USB'ye kaydet. Masaüstünde duran anahtarı bulan herkes kasalarını açabilir.")),
        (isaret("Özel dosyaların için bir klasör aç"),
         isaret("Hepsini onun içine koyup tek klasörü kilitle. Masaüstünün ve Belgeler'in tamamı kilitlenemez.")),
        (isaret("Kalkmadan önce listeye bak"),
         isaret("Turuncu satır, o öğenin açık ve şifresiz olduğunu söyler. “Şimdi kilitle”ye bas.")),
        (isaret("Ara sıra denetle"), isaret("Kasanın yanındaki üç noktadan “Sağlam mı denetle”yi seç. Bozulmayı erken görürsün.")))),
    (isaret("Yanlış kullanım"), (t.Simge.CARPI, t.HATA, t.HATA_ZEMIN), (
        (isaret(".kilit dosyasını silme"), isaret("O dosya kısayol değil, içeriğin kendisidir. Silersen içindekiler de gider.")),
        (isaret("Kurtarma anahtarını kilitleme"),
         isaret("Anahtarın tek kopyası kasanın içindeyse, şifreni unuttuğunda ona da ulaşamazsın.")),
        (isaret("Tek kopyayı kasaya emanet etme"), isaret("Kilitlemek yedeklemek değildir. Disk bozulursa kasa da bozulur.")),
        (isaret("Program ve oyun klasörlerini kilitleme"), isaret("Dosyalarını bulamayan program çalışmaz. Belge, resim ve arşiv kilitle.")),
        (isaret("Kilitlenirken bilgisayarı zorla kapatma"),
         isaret("Yarım kalan iş sonraki açılışta toparlanır, ama o ana kadar dosya şifresiz kalır.")),
        (isaret("Şifreni başkasıyla paylaşma"), isaret("Tek şifre bütün kasalarını açar. Paylaştıysan Ayarlar'dan değiştir.")))),
    (isaret("Riskler"), (t.Simge.UYARI, t.ACIK, t.ACIK_ZEMIN), (
        (isaret("Unutulan şifrenin arka kapısı yok"),
         isaret("Şifren, kurtarma anahtarın ve güvenlik soruların yoksa içerik geri gelmez. Geliştirici de açamaz.")),
        (isaret("Açıkken koruma yok"), isaret("Açtığın dosya, yeniden kilitlenene kadar diskte şifresiz durur.")),
        (isaret("Büyük dosya kapanışa yetişmeyebilir"),
         isaret("Bilgisayar kapanırken Windows süre tanımazsa öğe açık kalır. Büyük dosyaları kapatmadan önce kendin kilitle.")),
        (isaret("Eski izler kalabilir"),
         isaret("SSD'de silinen orijinalin izi, OneDrive'da eski sürümü, Windows'ta resmin küçük önizlemesi kalabilir.")),
        (isaret("Kayıp olmayacağına söz verilemez"),
         isaret("Program orijinali şifreli kopyayı doğrulamadan silmez, ama bağımsız bir denetimden geçmedi. Yedeğin olsun.")))),
)
