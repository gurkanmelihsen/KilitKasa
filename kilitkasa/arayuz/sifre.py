"""Ana şifre akışları: kurulum, değiştirme, kurtarma, güvenlik soruları ve sıfırlama."""
import os
from tkinter import filedialog

import customtkinter as ctk

from .. import kasa as ks, yedek
from ..dil import cevir, isaret
from ..hatalar import Iptal, KilitHatasi, YanlisSifre
from ..hesap import SORU_SAYISI, KurtarmaDeneyici, SifreDeneyici
from ..sifreleme import AnaAnahtar
from . import tema as t
from .islem import YANLIS_SIFRE, hata_metni

ORNEK_SORULAR = (isaret("İlk evcil hayvanının adı?"), isaret("İlkokul öğretmeninin adı soyadı?"),
                 isaret("Çocukken oturduğun sokak?"), isaret("İlk telefonunun modeli?"),
                 isaret("En yakın çocukluk arkadaşının adı?"), isaret("Annenin doğduğu ilçe?"))
KURTARMA_DOSYASI = isaret("KilitKasa kurtarma anahtarı.txt")


class _Akis:
    def __init__(self, pencere, devam=None):
        self.p, self.m = pencere, pencere.merkez
        self.hesap = self.m.hesap
        self.devam = devam or (lambda _ana: self.p.destroy())
        self._yazilan = ""

    def _calistir(self, baslik, islev, tamam, yanlis=None):
        """İşlevi arka planda çalıştırır; YanlisSifre ve KilitHatasi `yanlis(metin)` ile aynı görünüme döner."""
        def hata(e):
            if yanlis and isinstance(e, KilitHatasi):
                yanlis(cevir(YANLIS_SIFRE) if e.metin == "Şifre yanlış." else str(e))
            else:
                self.p.sonuc(cevir("İşlem yapılamadı"), sorunlar=[(cevir("Ana şifre"), hata_metni(e))])
        self.p.ilerleme(baslik, lambda _: islev(), tamam, hata, belirsiz=True)

    def _anahtar_iste(self, aciklama, tamam, ikincil, hata=""):
        g = self.p._yeni_gorunum(cevir("Kurtarma anahtarı"), aciklama)
        self.kutu = self.p.giris_kutusu(g)
        self.kutu.pack_configure(pady=(18, 0))
        self.kutu.configure(font=self.p.yazi.kod, justify="center")
        self.kutu.insert(0, self._yazilan if hata else "")
        self.p.metin(g, hata, self.p.yazi.kucuk, t.HATA, pady=(8, 0)).configure(height=18)

        def onayla():
            self._yazilan = self.kutu.get()
            tamam(self._yazilan)
        self.p.dugmeler((cevir("Devam"), onayla, "birincil"), (*ikincil, "ikincil"))
        self.p.sigdir()
        self.p.odakla(self.kutu)
        self.p.akis = self


class KurtarmaSinamaAkisi(_Akis):
    """Saklanan kurtarma anahtarının doğru yazıldığını, şifre unutulmadan önce gösterir. Hiçbir şeyi değiştirmez."""

    def baslat(self, hata=""):
        self._anahtar_iste(cevir("Kâğıda ya da dosyaya kaydettiğin anahtarı yaz; doğru olup olmadığına bakılır. Hiçbir şey değişmez."),
                           self._sina, (cevir("Vazgeç"), self.p.destroy), hata)

    def _sina(self, metin):
        self._calistir(cevir("Anahtar deneniyor"), lambda: self.hesap.kurtarmayla_ac(metin), self._dogru, self.baslat)

    def _dogru(self, _ana):
        self.p.sonuc(cevir("Kurtarma anahtarın doğru"), cevir("Şifreni unutursan bununla yeni şifre belirleyebilirsin. Güvenli yerinde sakla."))


class KurulumAkisi(_Akis):
    """İlk ana şifreyi belirler, kurtarma anahtarını gösterir ve `devam(ana)` ile sürer."""

    def baslat(self):
        self.p.sifre_iste(cevir("Ana şifreni belirle"),
                          cevir("Kilitlediğin her şey bu şifreyle açılır. Unutursan diye sonraki adımda "
                                "bir kurtarma anahtarı alacaksın."), self._olustur, cevir("Devam"), yeni=True)

    def _olustur(self, sifre):
        def is_():
            return self.hesap.kurtarma_uret(self.hesap.olustur(sifre))
        self._calistir(cevir("Ana şifre hazırlanıyor"), is_,
                       lambda sonuc: KurtarmaGorunumu(self.p, self.devam).goster(*sonuc))


class KurtarmaGorunumu(_Akis):
    """Kurtarma anahtarını bir kez gösterir; sakladığını onaylamadan ilerletmez."""

    def goster(self, ana, metin):
        g = self.p._yeni_gorunum(cevir("Kurtarma anahtarın"),
                                 cevir("Şifreni unutursan kasaların bununla açılır. Bir daha gösterilmez."))
        kutu = t.kart(g, fg_color=t.KILITLI_ZEMIN)
        kutu.pack(fill="x", pady=(18, 0))
        satir = ctk.CTkEntry(kutu, font=self.p.yazi.kod, justify="center", border_width=0, height=52, fg_color="transparent",
                             text_color=t.METIN)
        satir.insert(0, metin)
        satir.configure(state="readonly")
        satir.pack(fill="x", padx=8, pady=4)
        alt = t.saydam(g, pady=(10, 0))
        t.dugme(alt, cevir("Dosyaya kaydet…"), lambda: self._kaydet(metin), "ikincil", self.p.yazi.kucuk,
                height=30).pack(side="left")
        self._durum = self.p.metin(alt, cevir("Kâğıda yaz ya da USB'ye kaydet."), self.p.yazi.kucuk, t.SOLUK, genislik=250,
                                   side="left", padx=(10, 0))
        self.p.metin(g, cevir("Bunu ele geçiren kasalarını açabilir. Kilitlediğin klasörün içine koyma."), self.p.yazi.kucuk,
                     t.ACIK, pady=(12, 0))
        self.sakladim = ctk.BooleanVar(value=False)
        self.p._onay_kutusu(g, cevir("Güvenli bir yere kaydettim"), self.sakladim).pack(anchor="w", pady=(12, 0))

        def ilerle():
            if self.sakladim.get():
                self.devam(ana)
            else:
                self._durum.configure(text=cevir("Önce kaydettiğini işaretle."), text_color=t.HATA)
        self.p.dugmeler((cevir("Devam"), ilerle, "birincil"))
        self.p.kapanirken = ilerle
        self.p.sigdir()
        self.p.kurtarma_metni, self.p.kurtarma_gorunumu = metin, self

    def _kaydet(self, metin):
        yol = filedialog.asksaveasfilename(parent=self.p, title=cevir("Kurtarma anahtarını kaydet"),
                                           initialfile=cevir(KURTARMA_DOSYASI), defaultextension=".txt",
                                           filetypes=[(cevir("Metin"), "*.txt")])
        if not yol:
            return
        try:
            with open(yol, "w", encoding="utf-8-sig") as f:
                f.write(cevir("KilitKasa kurtarma anahtarı\n\n{anahtar}\n\nAna şifreni unutursan “Şifremi unuttum” ile bunu gir.\n"
                              "Bu anahtarı ele geçiren kasalarını açabilir; kasalarla aynı yerde tutma.\n", anahtar=metin))
            self._durum.configure(text=cevir("Kaydedildi: {ad}", ad=os.path.basename(yol)), text_color=t.KILITLI)
        except OSError:
            self._durum.configure(text=cevir("Buraya kaydedilemedi, başka yer seç."), text_color=t.HATA)


class _SifreliAkis(_Akis):
    """Önce ana şifreyi soran akışların ortak başlangıcı."""

    BASLIK, ACIKLAMA = "", isaret("Önce ana şifreni gir.")

    def baslat(self):
        self._sor()

    def _sor(self, hata=""):
        self.p.sifre_iste(cevir(self.BASLIK), cevir(self.ACIKLAMA), self._kontrol, cevir("Devam"), hata,
                          unuttum=lambda: KurtarmaAkisi(self.p, self._kurtarildi, self._sor).baslat())

    def _kontrol(self, sifre):
        self.sifre = sifre
        self._calistir(cevir("Şifre kontrol ediliyor"), lambda: self.hesap.ac(sifre), self._acildi, self._sor)

    def _kurtarildi(self, ana):
        self._acildi(ana)

    def _acildi(self, ana):
        raise NotImplementedError


class KurtarmaYenilemeAkisi(_SifreliAkis):
    BASLIK = isaret("Yeni kurtarma anahtarı")
    ACIKLAMA = isaret("Yenisi kasalarına yazılır, eskisi bu kasalarda artık çalışmaz. Önce ana şifreni gir.")

    def _acildi(self, ana):
        def bitti(sonuc):
            self.m.yuvalari_yay()
            KurtarmaGorunumu(self.p, self.devam).goster(*sonuc)
        self._calistir(cevir("Kurtarma anahtarı hazırlanıyor"), lambda: self.hesap.kurtarma_uret(ana), bitti)


class SorularAkisi(_SifreliAkis):
    BASLIK = isaret("Güvenlik soruları")

    def _acildi(self, ana, hata=""):
        g = self.p._yeni_gorunum(cevir("Güvenlik soruları"), cevir(
            "Şifreni unutursan {sayi} cevabın hepsi istenir. Soruyu listeden seç ya da kendin yaz.", sayi=SORU_SAYISI))
        self.sorular, self.cevaplar = [], []
        ornekler = [cevir(soru) for soru in ORNEK_SORULAR]
        onceki = getattr(self, "_girilen", list(zip(ornekler, [""] * SORU_SAYISI)))
        for sira in range(SORU_SAYISI):
            soru = ctk.CTkComboBox(g, values=ornekler, font=self.p.yazi.kucuk, height=32, corner_radius=8,
                                   border_width=1, fg_color=t.YUZEY, border_color=t.CIZGI, button_color=t.CIZGI,
                                   button_hover_color=t.SECIM_UZERI, text_color=t.METIN, dropdown_font=self.p.yazi.kucuk,
                                   dropdown_fg_color=t.YUZEY, dropdown_text_color=t.METIN,
                                   dropdown_hover_color=t.SECIM_UZERI)
            soru.set(onceki[sira][0])
            soru.pack(fill="x", pady=(16 if sira else 18, 4))
            cevap = self.p.giris_kutusu(g)
            cevap.insert(0, onceki[sira][1])
            self.sorular.append(soru)
            self.cevaplar.append(cevap)
        self.p.metin(g, cevir("Cevapları bilen ve bu Windows oturumuna giren biri kasalarını açabilir. Sosyal medyadan "
                              "bulunamayacak cevaplar seç. Yalnızca bu bilgisayarda çalışır."), self.p.yazi.kucuk, t.ACIK,
                     pady=(12, 0))
        self.p.metin(g, hata, self.p.yazi.kucuk, t.HATA, pady=(6, 0)).configure(height=18)
        self.p.dugmeler((cevir("Kaydet"), lambda: self._kaydet(ana), "birincil"),
                        (cevir("Vazgeç"), self.p.destroy, "ikincil"))
        self.p.sigdir()
        self.p.odakla(self.cevaplar[0])
        self.p.akis = self

    def _kaydet(self, ana):
        self._girilen = [(s.get().strip(), c.get()) for s, c in zip(self.sorular, self.cevaplar)]
        self._calistir(cevir("Kaydediliyor"), lambda: self.hesap.sorulari_kur(ana, self._girilen),
                       lambda _: self.p.sonuc(cevir("Güvenlik soruların hazır"),
                                              cevir("Şifreni unutursan “Şifremi unuttum” ile kullanırsın.")),
                       lambda metin: self._acildi(ana, metin))


class KurtarmaAkisi(_Akis):
    """“Şifremi unuttum”: kurtarma anahtarı ya da güvenlik soruları ile yeni şifre belirletir."""

    def __init__(self, pencere, devam, geri, kasalar=()):
        super().__init__(pencere, devam)
        self.geri, self.kasalar = geri, list(kasalar)

    def baslat(self):
        g = self.p._yeni_gorunum(cevir("Şifreni mi unuttun?"), cevir("Elinde olanı seç."))
        yollar = [(cevir("Kurtarma anahtarım var"), self._anahtar_sor)]
        if self.hesap.sorular():
            yollar.append((cevir("Güvenlik sorularını cevaplayacağım"), self._sorulari_sor))
        yollar.append((cevir("Hiçbiri yok"), self._hicbiri))
        for sira, (metin, komut) in enumerate(yollar):
            t.dugme(g, metin, komut, "ikincil", self.p.yazi.govde, height=42, anchor="w").pack(
                fill="x", pady=(18 if not sira else 8, 0))
        self.p.dugmeler((cevir("Geri"), self.geri, "ikincil"))
        self.p.unbind("<Return>")
        self.p.sigdir()
        self.p.akis = self

    def _anahtar_sor(self, hata=""):
        self._anahtar_iste(cevir("5'li 5 gruptan oluşur. Tire ve büyük harf önemli değil."), self._anahtarla_ac,
                           (cevir("Geri"), self.baslat), hata)

    def _anahtarla_ac(self, metin):
        def is_():
            try:
                return self.hesap.kurtarmayla_ac(metin)
            except YanlisSifre:
                deneyici, son = KurtarmaDeneyici(metin, self.hesap), None
                for kasa in self.kasalar:
                    try:
                        return deneyici.anahtarlar(kasa)[0]
                    except YanlisSifre as e:
                        son = e
                raise son or YanlisSifre("Bu kurtarma anahtarı uymuyor.")
        self._calistir(cevir("Anahtar deneniyor"), is_, self._yeni_sifre, self._anahtar_sor)

    def _sorulari_sor(self, hata=""):
        g = self.p._yeni_gorunum(cevir("Güvenlik soruları"), cevir("Hepsini cevapla. Büyük harf ve noktalama önemli değil."))
        self.cevaplar = []
        for soru in self.hesap.sorular():
            self.p.metin(g, soru, self.p.yazi.kucuk, t.SOLUK, pady=(14, 2))
            self.cevaplar.append(self.p.giris_kutusu(g))
        self.p.metin(g, hata, self.p.yazi.kucuk, t.HATA, pady=(8, 0)).configure(height=18)
        self.p.dugmeler((cevir("Devam"), lambda: self._cevapla([k.get() for k in self.cevaplar]), "birincil"),
                        (cevir("Geri"), self.baslat, "ikincil"))
        self.p.sigdir()
        self.p.odakla(self.cevaplar[0])

    def _cevapla(self, cevaplar):
        self._calistir(cevir("Cevaplar deneniyor"), lambda: self.hesap.sorularla_ac(cevaplar), self._yeni_sifre,
                       self._sorulari_sor)

    def _yeni_sifre(self, ana):
        self.p.sifre_iste(cevir("Yeni ana şifreni belirle"), cevir("Kasaların bundan sonra bu şifreyle açılır."),
                          lambda sifre: self._uygula(ana, sifre), cevir("Değiştir"), yeni=True)

    def _uygula(self, ana, sifre):
        def is_():
            if not self.hesap.var_mi() or self.hesap.benim_mi(ana):
                return self.hesap.sifre_degistir(ana, sifre)
            # Kasa başka bir ana şifreye ait: bu bilgisayardaki hesaba dokunmadan yalnızca o kasalar yenilenir.
            yeni = ana.sifre_degistir(sifre)
            for kasa in self.kasalar:
                ks.yuvalari_yenile(kasa, yeni.yuvalar)
            return yeni

        def bitti(yeni):
            self.m.yuvalari_yay()
            self.devam(yeni)
        self._calistir(cevir("Yeni şifre hazırlanıyor"), is_, bitti)

    def _hicbiri(self):
        def bitti(_ana):
            self.p.sonuc(cevir("Yeni ana şifren hazır"), cevir("Eski kasaların eski şifrelerini istemeye devam eder."))
        self.p.secim(cevir("O zaman eski kasalar açılamaz"),
                     cevir("Şifre, kurtarma anahtarı ya da cevaplar olmadan içerik geri gelmez; arka kapı yok. Yeni bir ana şifreyle "
                           "başlarsan yeni kilitlediklerin onunla açılır. Eski kasaların silinmez; şifreyi hatırlarsan yine açılırlar."),
                     (cevir("Yeni şifreyle başla"), KurulumAkisi(self.p, bitti).baslat, "birincil"),
                     (cevir("Geri"), self.baslat, "ikincil"), renk=t.ACIK)


class SifreDegistirmeAkisi(_SifreliAkis):
    """Ana şifreyi değiştirir. Çoğu kasada yalnızca baştaki anahtar yuvası yenilenir."""

    BASLIK, ACIKLAMA = isaret("Ana şifreyi değiştir"), isaret("Önce şu anki ana şifreni gir.")
    ELE_GECTI = isaret("Eski şifremi başkası biliyor olabilir (daha uzun sürer)")

    def baslat(self):
        if self.hesap.var_mi():
            self._sor()
        else:
            KurulumAkisi(self.p, lambda _: self.p.sonuc(cevir("Ana şifren hazır"))).baslat()

    def _acildi(self, ana):
        adet = len(self.m.kayit.mevcut()[0])
        self.p.sifre_iste(cevir("Yeni ana şifre"), cevir("{adet} kasa yeni şifreye geçirilecek.", adet=adet) if adet else "",
                          lambda yeni, bastan: self._bastan(ana, yeni) if bastan else self._hizli(ana, yeni),
                          cevir("Değiştir"), yeni=True, secenek=cevir(self.ELE_GECTI))

    def _kurtarildi(self, ana):
        """Yeni şifre kurtarma sırasında zaten belirlendi; geriye yalnızca sürüm 1 kasalarını bildirmek kalır."""
        eskiler = [k for k in self.m.kayit.mevcut()[0] if isinstance(ks.baslik_oku(k), ks.EskiBaslik)]
        self._bitti([(self.m.ad(k), cevir("Eski sürümle kilitlenmiş; yalnızca eski şifresiyle açılır.")) for k in eskiler])

    def _hizli(self, ana, yeni):
        eski_sifre = getattr(self, "sifre", None)

        def is_(bildir):
            guncel, sorunlar = self.hesap.sifre_degistir(ana, yeni), []
            self.m.oturum.koy(guncel)
            kasalar = self.m.kayit.mevcut()[0]
            for sira, kasa in enumerate(kasalar):
                self._kasayi_gecir(kasa, eski_sifre, guncel, sorunlar,
                                   lambda oran: bildir((sira + oran) / len(kasalar), self.m.ad(kasa)))
            return sorunlar
        self.p.ilerleme(cevir("Ana şifre değiştiriliyor"), is_, self._bitti, self._hata)

    def _kasayi_gecir(self, kasa, eski_sifre, guncel, sorunlar, bildir):
        ad = self.m.ad(kasa)
        try:
            baslik = ks.baslik_oku(kasa)
            if isinstance(baslik, ks.EskiBaslik) and eski_sifre:
                ks.yeniden_sifrele(kasa, ks.eski_anahtar(kasa, eski_sifre), guncel, bildir)
            elif isinstance(baslik, ks.EskiBaslik) or baslik.kimlik != guncel.kimlik:
                raise YanlisSifre
            else:
                ks.yuvalari_yenile(kasa, guncel.yuvalar)
        except YanlisSifre:
            sorunlar.append((ad, cevir("Farklı bir şifreyle kilitli; o şifreyle açılmaya devam eder.")))
        except Exception as e:
            sorunlar.append((ad, hata_metni(e) + cevir("\nEski şifreyle açılmaya devam eder.")))

    def _bastan(self, ana, yeni):
        if self.m.kayit.mevcut()[1]:
            self.p.sonuc(cevir("Önce açık öğeleri kilitle"),
                         cevir("Baştan şifreleme sırasında açık öğe kalırsa eski anahtarla kilitlenir."),
                         [(cevir("Açık öğeler"), "\n".join(map(os.path.basename, self.m.kayit.mevcut()[1])))])
            return
        eski_sifre = getattr(self, "sifre", None)

        def is_(bildir):
            yepyeni, metin = AnaAnahtar.uret(yeni).kurtarma_uret()
            kasalar, sorunlar = self.m.kayit.mevcut()[0], []
            for sira, kasa in enumerate(kasalar):
                ad = self.m.ad(kasa)
                try:
                    acan = self._eski_anahtari_bul(kasa, ana, eski_sifre, yeni)
                    ks.yeniden_sifrele(kasa, acan, yepyeni, lambda oran: bildir((sira + oran) / len(kasalar), ad))
                    yedek_sorunu = yedek.eskisini_birakma(kasa, self.m.ayarlar)
                    if yedek_sorunu:
                        sorunlar.append((ad, cevir("Yeni şifreye geçti, ancak yedeği yenilenemedi. {neden}",
                                                   neden=yedek_sorunu)))
                except Iptal:
                    raise Iptal("Durduruldu; ana şifren değişmedi. O ana kadar geçirilen kasalar yeni şifreyle, "
                                "diğerleri eskisiyle açılır. Aynı yeni şifreyle tekrarlarsan tamamlanır.") from None
                except YanlisSifre:
                    sorunlar.append((ad, cevir("Farklı bir şifreyle kilitli; o şifreyle açılmaya devam eder.")))
                except Exception as e:
                    sorunlar.append((ad, hata_metni(e) + cevir("\nEski şifreyle açılmaya devam eder.")))
            eski_yedekler = yedek.anahtari_tasiyanlar(ana.kimlik, self.m.ayarlar)
            if eski_yedekler:
                sorunlar.append((cevir("Yedek klasörü"),
                                 cevir("Şu kopyalar hâlâ eski şifreyle açılıyor; gerekmiyorlarsa sil:\n")
                                 + "\n".join(eski_yedekler)))
            self.hesap.yerine_koy(yepyeni, yeni)
            self.m.oturum.unut()
            return yepyeni, metin, sorunlar

        def bitti(sonuc):
            yepyeni, metin, sorunlar = sonuc
            KurtarmaGorunumu(self.p, lambda _: self._bitti(sorunlar, bastan=True)).goster(yepyeni, metin)
        self.p.ilerleme(cevir("Kasalar baştan şifreleniyor"), is_, bitti, self._hata)

    @staticmethod
    def _eski_anahtari_bul(kasa, ana, eski_sifre, yeni):
        """Yarıda kalmış bir denemede bazı kasalar zaten yeni şifrede olabilir; sırayla denenir."""
        if ana.uyar_mi(ks.baslik_oku(kasa)):
            return ana
        for sifre in filter(None, (eski_sifre, yeni)):
            try:
                return SifreDeneyici(sifre).anahtarlar(kasa)[0]
            except YanlisSifre:
                continue
        raise YanlisSifre

    def _bitti(self, sorunlar, bastan=False):
        for kasa in self.m.kayit.ulasilamayan():
            sorunlar.append((kasa, cevir("Diski takılı olmadığı için yenilenemedi. Eski şifreni, bu kasayı bir kez açıp yeniden "
                                         "kilitleyene kadar sakla.")))
        aciklama = cevir("Bundan sonra yeni şifreni kullan.")
        if bastan:
            aciklama += cevir(" Güvenlik soruların varsa yeniden kurman gerekir.")
        self.p.sonuc(cevir("Ana şifren değişti, bazı kasalar eskisinde kaldı") if sorunlar else cevir("Ana şifren değişti"),
                     aciklama, sorunlar)

    def _hata(self, hata):
        self.p.sonuc(cevir("İşlem tamamlanmadı"), sorunlar=[(cevir("Ana şifre"), hata_metni(hata))])
