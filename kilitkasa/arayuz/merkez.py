"""Programın tek süreçteki merkezi: istekleri pencerelere dağıtır, açık öğeleri ve oturumu tutar."""
import os
import threading
import time

from .. import kasa as ks
from ..depo import Ayarlar, KasaKaydi
from ..dil import cevir, isaret
from ..hatalar import KilitHatasi
from ..hesap import Hesap
from ..kilitleme import Kilitleyici
from ..nobetci import Nobetci
from ..surum_denetimi import SurumDenetimi
from . import tema as t
from .kosullar import KOSUL_SURUMU
from .islem import IslemPenceresi, hedefi_goster, islem_penceresi, kasa_gorunen_adi, sifresiz_kalanlar
from .tepsi import Tepsi

_YASAM_MS = 400


class Oturum:
    """İstenirse ana anahtarı kısa süre bellekte tutar; şifre her işlemde yeniden sorulmaz."""

    def __init__(self, hesap, ayarlar):
        self._hesap, self._ayarlar = hesap, ayarlar
        self._ana, self._bitis = None, 0

    def koy(self, ana):
        dakika = self._ayarlar.oku()["hatirla_dk"]
        if dakika and self._hesap.benim_mi(ana):
            self._ana, self._bitis = ana, time.time() + dakika * 60

    def al(self):
        if self._ana and time.time() >= self._bitis:
            self.unut()
        return self._ana

    def unut(self):
        self._ana = None


class Merkez:
    def __init__(self, kopya=None, gelenler=None):
        self.kok = t.kok()
        self.hesap, self.kayit, self.ayarlar = Hesap(), KasaKaydi(), Ayarlar()
        self.kilitleyici = Kilitleyici(self.hesap, self.kayit, self.ayarlar)
        self.surum_denetimi = SurumDenetimi(self.ayarlar)
        self.oturum = Oturum(self.hesap, self.ayarlar)
        self.nobetci = Nobetci(self.hesap, self.kayit, self.ayarlar, lambda *olay: self.kok.arayuzde(self._olay, *olay))
        self.ana_pencere, self._onay_bekleyenler = None, []
        self._kopya, self._gelenler, self._tepsi = kopya, gelenler, None

    def calis(self, komut, yollar):
        self.kilitleyici.yarim_kalanlari_topla()
        self.istek(komut, yollar)
        self.yuvalari_yay()
        self.kok.after(_YASAM_MS, self._yasam)
        self.kok.mainloop()

    def istek(self, komut, yollar=(), ust=None):
        """Bir komutun penceresini açar; açılan pencereyi döndürür."""
        from .ana import AnaPencere
        from .sifre import KurtarmaSinamaAkisi, KurtarmaYenilemeAkisi, KurulumAkisi, SifreDegistirmeAkisi, SorularAkisi
        akislar = {"sifre-degistir": SifreDegistirmeAkisi, "kurtarma-yenile": KurtarmaYenilemeAkisi, "kurtarma-sina": KurtarmaSinamaAkisi,
                   "sorular": SorularAkisi, "sifre-kur": KurulumAkisi}
        if komut != "programi-kaldir" and self.onay_gerekli_mi():
            if yollar or komut in akislar:
                self._onay_bekleyenler.append((komut, yollar))
            pencere = self._ana_pencereyi_ac(AnaPencere)
            pencere.kosullari_goster()
            return pencere
        if komut in akislar:
            pencere = IslemPenceresi(self, ust)
            akislar[komut](pencere).baslat()
            return pencere
        if komut == "programi-kaldir":
            from .kurucu import KaldirmaPenceresi
            pencere = KaldirmaPenceresi(self, ust)
            pencere.goster()
            return pencere
        if yollar:
            return islem_penceresi(self, komut, list(yollar), ust)
        return self._ana_pencereyi_ac(AnaPencere)

    def _ana_pencereyi_ac(self, sinif):
        if not (self.ana_pencere and self.ana_pencere.yasiyor_mu()):
            self.ana_pencere = sinif(self)
        self.ana_pencere.goster()
        return self.ana_pencere

    def onay_gerekli_mi(self):
        """Açık kalmış öğe varken metinler araya girmez; önce o öğe kilitlenebilmelidir."""
        return self.ayarlar.oku()["kosul_surumu"] < KOSUL_SURUMU and not self.kayit.mevcut()[1]

    def onaylandi(self):
        """Onayı yazar; ardından kılavuz, daha önce görmüş olana da yeniden gelir."""
        self.ayarlar.guncelle(lambda veri: veri.update(kosul_surumu=KOSUL_SURUMU, kilavuz_surumu=0))

    def bekleyenleri_ac(self):
        """Onay beklerken gelmiş istekler varsa onları açar ve True döner."""
        bekleyenler, self._onay_bekleyenler = self._onay_bekleyenler, []
        for istek in bekleyenler:
            self.istek(*istek)
        return bool(bekleyenler)

    def onaylanmadi(self):
        self._onay_bekleyenler = []

    def ad(self, kasa):
        """Kasanın kullanıcıya gösterilecek adı; gizlenmişse gerçek adı."""
        return self.kayit.gercek_ad(kasa) or kasa_gorunen_adi(kasa)

    def kilitsiz_birak(self, hedef):
        """Öğeyi kalıcı olarak şifresiz bırakır; izlemeyi ve kenardaki şifreli kopyayı da kaldırır."""
        self.nobetci.birak(hedef)
        self.kayit.acigi_unut(hedef)
        ks.saklananlari_sil(hedef)

    def yuvalari_yay(self):
        """Şifre değişikliğini, o sırada takılı olmayan diskteki kasalara da sonradan işler. Şifre gerektirmez."""
        yuvalar = self.hesap.yuvalar()

        def is_():
            for kasa in self.kayit.mevcut()[0]:
                try:
                    ks.yuvalari_yenile(kasa, yuvalar)
                except (OSError, KilitHatasi):
                    continue
        if yuvalar:
            threading.Thread(target=is_, daemon=True).start()

    def _yasam(self):
        """Yeni istekleri alır, simgeyi günceller ve yapılacak iş kalmadığında programı kapatır."""
        while self._gelenler and not self._gelenler.empty():
            self.istek(*self._gelenler.get_nowait())
        self._tepsiyi_guncelle()
        if self._bos_mu() and (not self._kopya or self._kopya.birak(self._bos_mu)):
            self.kapat()
            self.kok.quit()
            return
        self.kok.after(_YASAM_MS, self._yasam)

    def _bos_mu(self):
        return not (self.kok.pencereler() or self.nobetci.ogeler() or self.nobetci.mesgul_mu() or self.oturum.al()
                    or self.kok.bekleyen_is_var_mi() or (self._gelenler and not self._gelenler.empty()))

    def kapat(self):
        self.nobetci.durdur()
        if self._tepsi:
            self._tepsi.kapat()
            self._tepsi = None

    def _tepsiyi_guncelle(self):
        ogeler, oturum = self.nobetci.ogeler(), self.oturum.al()
        if not ogeler and not oturum:
            if self._tepsi:
                self._tepsi.gizle()
            return
        if not self._tepsi:
            self._tepsi = Tepsi(t.varlik("kilit.ico"), lambda ad: self.kok.arayuzde(self._tepsi_olayi, ad),
                                self.kapanis_nedeni, self.kapaniyor)
        menu = [(f"kilitle:{o.hedef}", cevir("“{ad}” öğesini kilitle", ad=o.ad)) for o in ogeler[:10]]
        if len(ogeler) > 1:
            menu.append(("hepsini", cevir("Hepsini kilitle")))
        if ogeler:
            menu.append(None)
        menu.append(("tikla", cevir("KilitKasa'yı aç")))
        if oturum:
            menu.append(("unut", cevir("Şifreyi unut")))
        ipucu = cevir("KilitKasa: {adet} öğe açık", adet=len(ogeler)) if ogeler else cevir("KilitKasa: şifre hatırlanıyor")
        self._tepsi.goster(ipucu, menu)

    def _tepsi_olayi(self, ad):
        if ad == "tikla":
            self.istek(None)
        elif ad == "hepsini":
            self.nobetci.kilitle()
        elif ad == "unut":
            self.oturum.unut()
        elif ad == "ekran_kilitlendi":
            self.ekran_kilitlendi()
        elif ad.startswith("kilitle:"):
            self.nobetci.kilitle([ad.removeprefix("kilitle:")])

    def ekran_kilitlendi(self):
        self.oturum.unut()
        if self.ayarlar.oku()["ekran_kilidinde_kilitle"]:
            self.nobetci.kilitle()

    def kapanis_nedeni(self):
        """Kapanış sırasında kilitlenecek öğe varsa Windows'un göstereceği açıklama."""
        adet = len(self.nobetci.ogeler())
        return cevir("{adet} açık öğe kilitleniyor.", adet=adet) if adet and self.ayarlar.oku()["kapanista_kilitle"] else ""

    def kapaniyor(self):
        """Arayüzün değil simgenin iş parçacığında çalışır; dönünce Windows programı her an sonlandırabilir."""
        if self.kapanis_nedeni():
            self.nobetci.bitene_kadar_kilitle()

    def _olay(self, olay, hedef, ayrinti):
        if self.ana_pencere and self.ana_pencere.yasiyor_mu():
            self.ana_pencere.tazele()
        ad = os.path.basename(hedef)
        if olay == "kilitlendi" and ayrinti:
            pencere = IslemPenceresi(self)
            pencere.sonuc(cevir("Kilitlendi, dikkat gereken bir şey var"), "", [
                (ad, sifresiz_kalanlar(ayrinti))])
        elif self._tepsi:
            baslik, metin = {"kilitlendi": (isaret("{ad} kilitlendi"), cevir("Açmak için kilitli öğeye çift tıkla.")),
                             "kilitlenemedi": (isaret("{ad} kilitlenemedi"), ayrinti or ""),
                             "kayboldu": (isaret("{ad} artık yerinde değil"),
                                          cevir("Şifreli kopyası eski yerine kondu.") if ayrinti
                                          else cevir("Silinmiş ya da taşınmış; izleme bırakıldı.")),
                             "yedeklenemedi": (isaret("{ad} yedeklenemedi"), ayrinti)}[olay]
            self._tepsi.bildirim(cevir(baslik, ad=ad), metin)

    @staticmethod
    def goster(yol):
        hedefi_goster(yol)
