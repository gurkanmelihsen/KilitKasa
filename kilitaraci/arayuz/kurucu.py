"""Kurma ve kaldırma pencereleri."""
import os

import customtkinter as ctk

from .. import SURUM
from ..dil import cevir
from ..depo import Ayarlar
from ..kurulum import KasaTaramasi, Kurulum, acik_oge_uyarisi, kapaninca_kutuya_tasi, kurulum_dosyasi
from ..surum_denetimi import SurumDenetimi
from . import tema as t
from .islem import IslemPenceresi, hata_metni

_GENISLIK = 480


class KurulumPenceresi(IslemPenceresi):
    """Tek dosyalık kurulum programının tek penceresi: seçenekler, kurulum ve sonuç."""

    def __init__(self, paket):
        super().__init__(None)
        self.paket, self.kurulum = paket, Kurulum()
        self.surum_denetimi = SurumDenetimi(Ayarlar())
        self.masaustu, self.hatirlat, self.denetle = True, True, self.surum_denetimi.onerilen()
        self.dosyayi_at, self._atilacak = True, None
        self.guncelleme = self.kurulum.kurulu_mu()
        self.title(cevir("KilitAraci kurulumu"))
        self._secenekler()
        self.ortala(_GENISLIK, self._boy())

    def _boy(self):
        self.update_idletasks()
        return round(self.winfo_reqheight() / self._get_window_scaling())

    def _secenekler(self, hata=""):
        govde = self._yeni_gorunum(
            cevir("KilitAraci'yı güncelle") if self.guncelleme else cevir("KilitAraci'yı kur"),
            cevir("Sürüm {surum}. Yalnızca senin hesabına kurulur; yönetici izni ve internet istemez.", surum=SURUM))
        kutu = t.kart(govde)
        kutu.pack(fill="x", pady=(18, 0))
        for metin in (cevir("Başlat menüsüne eklenir"), cevir("Explorer'ın sağ tık menüsüne eklenir"),
                      cevir("Windows Ayarlar'daki uygulamalar listesinden kaldırılabilir")):
            satir = t.saydam(kutu, padx=16, pady=(10, 0))
            ctk.CTkLabel(satir, text=t.Simge.TAMAM, font=self.yazi.simge, text_color=t.KILITLI, width=24, height=20).pack(side="left")
            ctk.CTkLabel(satir, text=metin, font=self.yazi.govde, text_color=t.METIN, height=20).pack(side="left", padx=(8, 0))
        t.ayirici(kutu, padx=16, pady=(12, 4))
        for ad, metin in (("masaustu", cevir("Masaüstüne kısayol koy")),
                          ("hatirlat", cevir("Oturum açınca kilitlenmemiş öğeleri hatırlat")),
                          ("denetle", cevir("Yeni sürümleri otomatik denetle (günde bir, internetten)"))):
            self._anahtarli_satir(kutu, ad, metin)
        ctk.CTkFrame(kutu, width=1, height=8, fg_color="transparent").pack(pady=(0, 2))
        if hata:
            self.metin(govde, hata, renk=t.HATA, genislik=_GENISLIK - 48, pady=(12, 0))
        self._dugmeler(govde, (cevir("Güncelle") if self.guncelleme else cevir("Kur"), self.kur), (cevir("Vazgeç"), self.destroy))

    def _anahtarli_satir(self, kutu, ad, metin):
        satir = t.saydam(kutu, padx=(16, 8), pady=2)
        t.anahtar(satir, getattr(self, ad), lambda acik: setattr(self, ad, acik)).pack(side="right")
        ctk.CTkLabel(satir, text=metin, font=self.yazi.govde, text_color=t.METIN).pack(side="left")

    def _dugmeler(self, govde, birincil, ikincil):
        alt = t.saydam(govde, pady=(20, 0))
        t.dugme(alt, *birincil, "birincil", self.yazi.kalin, width=150, height=40).pack(side="right")
        t.dugme(alt, *ikincil, "ikincil", self.yazi.govde, height=40).pack(side="right", padx=(0, 8))
        self.bind("<Return>", lambda _: birincil[1]())

    def _kapat_istegi(self):
        if not self._calisiyor:
            self.destroy()

    def kur(self):
        if self._calisiyor:
            return
        self._calisiyor = True
        govde = self._yeni_gorunum(cevir("Kuruluyor…"), cevir("Birkaç saniye sürer."))
        cubuk = ctk.CTkProgressBar(govde, mode="indeterminate", height=6, progress_color=t.KILITLI, fg_color=t.CIZGI)
        cubuk.pack(fill="x", pady=(28, 0))
        cubuk.start()
        self.arkada(self._kur, self._kuruldu, self._olmadi)

    def _kur(self):
        self.kurulum.kur(self.paket, self.masaustu, self.hatirlat)
        self.surum_denetimi.ayarla(self.denetle)

    def _olmadi(self, hata):
        self._calisiyor = False
        self._secenekler(hata_metni(hata))
        self.ortala(_GENISLIK, self._boy())

    def _kuruldu(self, _):
        self._calisiyor = False
        self._atilacak = kurulum_dosyasi()
        govde = self._yeni_gorunum(cevir("KilitAraci hazır"), cevir("Kurulum bitti, programı şimdi açabilirsin."))
        if self._atilacak:
            kutu = t.kart(govde)
            kutu.pack(fill="x", pady=(18, 0))
            t.saydam(kutu, pady=(6, 0)).configure(height=1)
            self._anahtarli_satir(kutu, "dosyayi_at", cevir("Kurulum dosyasını Geri Dönüşüm Kutusu'na taşı"))
            self.metin(kutu, cevir("Artık gerekmiyor. Bu pencere kapanınca “{ad}” kutuya taşınır; istemezsen anahtarı kapat.",
                                   ad=os.path.basename(self._atilacak)), self.yazi.kucuk, t.SOLUK, padx=16, pady=(0, 12))
        self._dugmeler(govde, (cevir("KilitAraci'yı aç"), self._ac), (cevir("Kapat"), self.destroy))
        self.geometry(f"{_GENISLIK}x{self._boy()}")

    def destroy(self):
        if self._atilacak and self.dosyayi_at:
            kapaninca_kutuya_tasi(self._atilacak)
        self._atilacak = None
        super().destroy()

    def _ac(self):
        self.kurulum.calistir()
        self.destroy()


class KaldirmaPenceresi(IslemPenceresi):
    """Ayarlar, Başlat menüsü ve Windows'un uygulamalar listesi kaldırmak için buraya gelir.

    Diskler taranıp kilitli dosyalar gösterilmeden ve kullanıcı onaylamadan hiçbir şey silinmez.
    """

    _GORUNEN = 100

    def __init__(self, merkez, ust=None):
        super().__init__(merkez, ust)
        self.kurulum, self.tarama = Kurulum(), KasaTaramasi()
        if not self._acik_varsa_dur():
            self._tara()
        self.ortala(_GENISLIK, 480)

    def destroy(self):
        self.tarama.iptal = True
        super().destroy()

    def _acik_varsa_dur(self):
        uyari = acik_oge_uyarisi(len(self.merkez.kayit.mevcut()[1]))
        if uyari:
            govde = self._yeni_gorunum(cevir("KilitAraci'yı kaldır"), uyari, acik=True)
            t.dugme(t.saydam(govde, side="bottom"), cevir("Kapat"), self.destroy, "ikincil", self.yazi.govde).pack(side="right")
        return bool(uyari)

    def _tara(self):
        govde = self._yeni_gorunum(cevir("Kilitli dosyaların aranıyor"),
                                   cevir("Program silinmeden önce diskler taranıyor. Henüz hiçbir şey silinmedi."))
        cubuk = ctk.CTkProgressBar(govde, mode="indeterminate", height=6, progress_color=t.KILITLI, fg_color=t.CIZGI)
        cubuk.pack(fill="x", pady=(28, 8))
        cubuk.start()
        sayac = self.metin(govde, "", self.yazi.kucuk, t.SOLUK)
        t.dugme(t.saydam(govde, side="bottom"), cevir("Vazgeç"), self.destroy, "ikincil", self.yazi.govde).pack(side="right")

        def say():
            if sayac.winfo_exists():
                sayac.configure(text=cevir("{sayi} klasöre bakıldı", sayi=self.tarama.klasor_sayisi))
                sayac.after(200, say)
        say()
        self.arkada(self.tarama.tara, self._onay_iste, lambda hata: self._onay_iste([], hata_metni(hata)))

    def _kasalar(self, bulunan):
        """Diskte bulunanlar, listede olup taranmayan yerde kalanlar ve diski takılı olmayanlar; her biri bir kez."""
        hepsi = {}
        for kasa in (*bulunan, *self.merkez.kayit.mevcut()[0], *self.merkez.kayit.ulasilamayan()):
            hepsi.setdefault(os.path.normcase(os.path.realpath(kasa)), kasa)
        return list(hepsi.values())

    def _onay_iste(self, bulunan, hata=""):
        kasalar = self._kasalar(bulunan)
        if kasalar:
            govde = self._yeni_gorunum(
                cevir("{adet} kilitli öğe bulundu", adet=len(kasalar)),
                cevir("Program silinince bunlar şifreli kalır ve açılmaz. Önce Vazgeç'e basıp kilitlerini kaldırman önerilir."),
                acik=True)
            liste = t.Kayan(govde, t.YUZEY, corner_radius=t.KOSE, border_width=1, border_color=t.CIZGI)
            for sira, kasa in enumerate(kasalar[:self._GORUNEN]):
                if sira:
                    t.ayirici(liste.ic, padx=8)
                satir = t.saydam(liste.ic, padx=10, pady=5)
                for metin, yazi, renk in ((self.merkez.ad(kasa), self.yazi.kalin, t.METIN), (os.path.dirname(kasa), self.yazi.kucuk, t.SOLUK)):
                    ctk.CTkLabel(satir, text=metin if len(metin) < 64 else metin[:20] + "…" + metin[-42:], font=yazi, text_color=renk,
                                 height=18).pack(anchor="w")
            if len(kasalar) > self._GORUNEN:
                self.metin(liste.ic, cevir("\nve {sayi} tane daha", sayi=len(kasalar) - self._GORUNEN).strip(), padx=10, pady=8)
        else:
            govde, liste = self._yeni_gorunum(cevir("Kilitli dosya bulunamadı"), cevir("KilitAraci'yı kaldırabilirsin.")), None
        alt = t.saydam(govde, side="bottom", pady=(14, 0))
        onay = ctk.BooleanVar(value=False)
        self.metin(govde, hata or cevir("Şifre bilgilerin ve ayarların silinmez; programı yeniden kurarsan kasaların açılır. Takılı olmayan "
                                        "USB ve diskler taranamaz."), self.yazi.kucuk, t.HATA if hata else t.SOLUK, side="bottom", pady=(8, 0))
        kutu = self._onay_kutusu(govde, cevir("Anladım: kilitli dosyalarım bu program olmadan açılmaz."), onay,
                                lambda: kaldir.configure(state="normal" if onay.get() else "disabled",
                                                         fg_color=t.KILITLI if onay.get() else t.CIZGI))
        kutu.pack(side="bottom", anchor="w", pady=(12, 0))
        if liste:
            liste.pack(fill="both", expand=True, pady=(16, 0))
        kaldir = t.dugme(alt, cevir("Kaldır"), self.kaldir, "birincil", self.yazi.kalin, state="disabled", fg_color=t.CIZGI,
                         text_color_disabled=t.SOLUK)
        kaldir.pack(side="right")
        t.dugme(alt, cevir("Vazgeç"), self.destroy, "ikincil", self.yazi.govde).pack(side="right", padx=(0, 8))
        alt.lift()  # Tab, onay kutusundan sonra düğmelere gelsin

    def kaldir(self):
        """Pencere beklerken başka bir öğe açılmış olabilir; silmeden hemen önce yeniden bakılır."""
        if self._acik_varsa_dur():
            return
        self.kurulum.kaldir()
        self.merkez.oturum.unut()
        for pencere in t.kok().pencereler():
            if pencere is not self:
                pencere.destroy()
        govde = self._yeni_gorunum(cevir("KilitAraci kaldırıldı"), cevir("Kalan program dosyaları bu pencere kapanınca silinir."))
        t.dugme(t.saydam(govde, side="bottom"), cevir("Kapat"), self.destroy, "birincil", self.yazi.kalin).pack(side="right")
        self.bind("<Return>", lambda _: self.destroy())


def kurulumu_calistir(paket):
    """Kurulum programının ana döngüsü; pencere kapanınca biter."""
    pencere = KurulumPenceresi(paket)
    pencere.bind("<Destroy>", lambda e: e.widget is pencere and t.kok().after_idle(t.kok().quit), add="+")
    pencere.goster()
    t.kok().mainloop()
