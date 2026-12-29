"""Ana penceredeki ayarlar sayfası."""
import os
from tkinter import filedialog

import customtkinter as ctk

from .. import SURUM, dil
from ..dil import cevir, isaret
from ..kurulum import Kurulum
from ..kabuk import AcilisHatirlatmasi, SagTikMenusu, kapanis_siniri
from ..surum_denetimi import bildirimi_ac, sayfayi_ac
from . import tema as t
from .islem import SURELER

TEMALAR = {isaret("Sistem"): "system", isaret("Açık"): "light", isaret("Koyu"): "dark"}
HATIRLAMA = {isaret("Kapalı"): 0, isaret("5 dk"): 5, isaret("15 dk"): 15}
DILLER = {isaret("Sistem"): "", "Türkçe": "tr", "English": "en"}


class AyarlarSayfasi(t.Kayan):
    def __init__(self, pencere):
        super().__init__(pencere)
        self.p, self.m = pencere, pencere.merkez
        self.menu, self.hatirlatma = SagTikMenusu(), AcilisHatirlatmasi()
        self._icerik = None
        self.yenile()

    def yenile(self):
        if self._icerik:
            self._icerik.destroy()
        self._icerik = t.saydam(self.ic, padx=(0, 8))
        ayar, yaz = self.m.ayarlar.oku(), self.m.ayarlar.yaz
        self._bolum(cevir("Kilitleme"), [
            (cevir("Sağ tık menüsü"),
             cevir("Explorer'da “Şifrele” ve “Kilitle / Kilidi aç”. Windows 11'de “Diğer seçenekleri göster” altında."),
             self.anahtar(self.menu.kurulu_mu(), lambda acik: self.menu.kur() if acik else self.menu.kaldir())),
            (cevir("Kapatınca kilitle"),
             cevir("Açtığın dosyayı ya da klasör penceresini kapatınca birkaç saniye içinde kilitlenir."),
             self.anahtar(ayar["kapaninca_kilitle"], lambda acik: yaz("kapaninca_kilitle", acik))),
            (cevir("En geç kilitlenme"), cevir("Açık unutulan öğeler bu süre sonunda kilitlenir."),
             self._secici(SURELER, ayar["otomatik_dk"], lambda dk: yaz("otomatik_dk", dk))),
            (cevir("Ekran kilitlenince kilitle"), cevir("Win+L ile ekranı kilitlediğinde açık öğeler de kilitlenir."),
             self.anahtar(ayar["ekran_kilidinde_kilitle"], lambda acik: yaz("ekran_kilidinde_kilitle", acik))),
            (cevir("Bilgisayar kapanırken kilitle"),
             self._kapanis_aciklamasi(),
             self.anahtar(ayar["kapanista_kilitle"], lambda acik: yaz("kapanista_kilitle", acik))),
            (cevir("Açık kalanları hatırlat"), cevir("Oturum açtığında kilitlenmemiş öğe varsa bu pencere gelir."),
             self.anahtar(self.hatirlatma.acik_mi(), self.hatirlatma.ayarla)),
        ])
        sorular = bool(self.m.hesap.sorular())
        self._bolum(cevir("Şifre"), [
            (cevir("Ana şifre"), cevir("Kasaların hepsi yeni şifreye geçirilir."),
             self._dugme(cevir("Değiştir…"), "sifre-degistir")),
            (cevir("Kurtarma anahtarı"), cevir("Var. Doğru sakladığını sına; kaybettiysen yenisini üret.") if self.m.hesap.kurtarma_var_mi()
             else cevir("Yok. Şifreni unutursan hiçbir kasan açılmaz."),
             self._kurtarma_dugmeleri if self.m.hesap.kurtarma_var_mi()
             else self._dugme(cevir("Yenisini üret…"), "kurtarma-yenile")),
            (cevir("Güvenlik soruları"), cevir("Kurulu. Yalnızca bu bilgisayarda çalışır.") if sorular
             else cevir("İsteğe bağlı. Şifreni unutursan bu bilgisayarda işe yarar."),
             self._sorular_dugmeleri if sorular else self._dugme(cevir("Kur…"), "sorular")),
            (cevir("Şifreyi hatırla"),
             cevir("Doğru girdikten sonra bu süre boyunca yeniden sorulmaz. Ekran kilitlenince unutulur."),
             self._secici(HATIRLAMA, ayar["hatirla_dk"], self._hatirlama_degisti)),
        ])
        yedek = ayar["yedek_klasoru"]
        self._bolum(cevir("Diğer"), [
            (cevir("Yedek klasörü"),
             yedek or cevir("Kapalı. Seçersen her kilitlemede kasanın şifreli bir kopyası oraya da konur."),
             self._yedek_dugmeleri if yedek else lambda ust: t.dugme(ust, cevir("Seç…"), self._yedek_sec, "ikincil",
                                                                     self.p.yazi.govde)),
            (cevir("Dosya adını gizle"),
             cevir("Tek dosya kilitlenince kasanın adı “kilitli-3f9ac2d1.kilit” gibi olur. Gerçek ad yalnızca bu programda "
                   "görünür, açınca geri gelir. Klasörlerde içindeki adlar zaten gizlidir."),
             self.anahtar(ayar["ad_gizle"], lambda acik: yaz("ad_gizle", acik))),
            (cevir("Görünüm"), "", self._secici(TEMALAR, ayar["tema"], self._tema)),
            (cevir("Dil (Language)"), "", self._secici(DILLER, ayar["dil"], self._dil)),
            *([(cevir("Programı kaldır"), cevir("Programı, kısayollarını ve sağ tık menüsünü siler. Kasalar şifreli kalır."),
                self._dugme(cevir("Kaldır…"), "programi-kaldir"))] if Kurulum().bu_kopya_mi() else []),
        ])
        self._bolum(cevir("Güncelleme"), [
            (cevir("Yeni sürümleri otomatik denetle"),
             cevir("Günde en çok bir kez GitHub'a sorar, yeni sürüm varsa ana pencerede haber verir. Kapalıyken program internete "
                   "hiç bağlanmaz."),
             self.anahtar(self.m.surum_denetimi.acik_mi(), self._surum_denetimi_degisti)),
            (cevir("Yeni sürüm var mı?"),
             cevir("İndirme sayfasını tarayıcında açar. Sendeki sürüm: {surum}.", surum=SURUM),
             lambda ust: t.dugme(ust, cevir("Sayfayı aç"), sayfayi_ac, "ikincil", self.p.yazi.govde)),
        ])
        lisanslar = t.varlik("LISANSLAR.txt")
        self._bolum(cevir("Hakkında"), [
            (cevir("Öneri ya da sorun bildir"),
             cevir("GitHub'daki formu tarayıcında açar. GitHub hesabı gerekir ve yazdıkların herkese açık olur; şifreni ya da özel "
                   "bilgini yazma."),
             lambda ust: t.dugme(ust, cevir("Yaz…"), bildirimi_ac, "ikincil", self.p.yazi.govde)),
            (cevir("Koşullar ve gizlilik"), cevir("Kullanım koşulları, sorumluluk sınırı ve hangi bilginin nerede durduğu."),
             lambda ust: t.dugme(ust, cevir("Oku"), lambda: self.p.sayfa_ac("kosullar"), "ikincil", self.p.yazi.govde)),
            *([(cevir("Üçüncü taraf lisansları"), cevir("Programın içindeki açık kaynak bileşenlerin lisans metinleri."),
                lambda ust: t.dugme(ust, cevir("Lisanslar"), lambda: os.startfile(lisanslar), "ikincil", self.p.yazi.govde))]
              if os.path.exists(lisanslar) else []),
        ])
        ctk.CTkLabel(self._icerik, text=cevir("Sürüm {surum}. Şifren ve dosyaların bu bilgisayardan çıkmaz.", surum=SURUM),
                     font=self.p.yazi.kucuk, text_color=t.SOLUK).pack(anchor="w", pady=(2, 8))

    @staticmethod
    def _kapanis_aciklamasi():
        metin, saniye = cevir("Kapatınca, yeniden başlatınca ya da oturumu kapatınca açık öğeler de kilitlenir."), kapanis_siniri()
        if saniye is None:
            return metin
        return metin + " " + cevir("Bu bilgisayarda Windows programlara yalnızca {saniye} sn tanıyor; büyük öğeler açık kalabilir.",
                                   saniye=saniye)

    def _bolum(self, baslik, satirlar):
        ctk.CTkLabel(self._icerik, text=baslik, font=self.p.yazi.kalin, text_color=t.SOLUK).pack(anchor="w", pady=(0, 6))
        kutu = t.kart(self._icerik)
        kutu.pack(fill="x", pady=(0, 16))
        for sira, (ad, aciklama, uretici) in enumerate(satirlar):
            if sira:
                t.ayirici(kutu, padx=20)
            satir = t.saydam(kutu, padx=20, pady=11)
            uretici(satir).pack(side="right", padx=(16, 0))
            yazi = t.saydam(satir, side="left", expand=True)
            ctk.CTkLabel(yazi, text=ad, font=self.p.yazi.kalin, text_color=t.METIN, height=22).pack(anchor="w")
            if aciklama:
                ctk.CTkLabel(yazi, text=aciklama, font=self.p.yazi.kucuk, text_color=t.SOLUK, wraplength=380,
                             justify="left").pack(anchor="w")

    @staticmethod
    def anahtar(acik, degisince):
        return lambda ust: t.anahtar(ust, acik, degisince)

    def _secici(self, secenekler, secili, degisince):
        return lambda ust: t.secici(ust, secenekler, secili, degisince, self.p.yazi.kucuk)

    def _dugme(self, metin, komut):
        return lambda ust: t.dugme(ust, metin, lambda: self.m.istek(komut, ust=self.p), "ikincil", self.p.yazi.govde)

    def _ikili(self, ust, sol, sag):
        kutu = ctk.CTkFrame(ust, fg_color="transparent")
        t.dugme(kutu, *sag, "ikincil", self.p.yazi.govde).pack(side="right")
        t.dugme(kutu, *sol, "yalin", self.p.yazi.govde, width=60).pack(side="right", padx=(0, 6))
        return kutu

    def _kurtarma_dugmeleri(self, ust):
        return self._ikili(ust, (cevir("Sına…"), lambda: self.m.istek("kurtarma-sina", ust=self.p)),
                           (cevir("Yenisini üret…"), lambda: self.m.istek("kurtarma-yenile", ust=self.p)))

    def _sorular_dugmeleri(self, ust):
        return self._ikili(ust, (cevir("Kaldır"), self._sorulari_kaldir),
                           (cevir("Değiştir…"), lambda: self.m.istek("sorular", ust=self.p)))

    def _yedek_dugmeleri(self, ust):
        return self._ikili(ust, (cevir("Yedeği kapat"), lambda: self._yedek_ayarla("")),
                           (cevir("Değiştir…"), self._yedek_sec))

    def _sorulari_kaldir(self):
        self.m.hesap.sorulari_kaldir()
        self.yenile()

    def _surum_denetimi_degisti(self, acik):
        self.m.surum_denetimi.ayarla(acik)
        self.p.surumu_denetle()

    def _hatirlama_degisti(self, dakika):
        self.m.ayarlar.yaz("hatirla_dk", dakika)
        if not dakika:
            self.m.oturum.unut()

    def _yedek_sec(self):
        klasor = filedialog.askdirectory(parent=self.p, title=cevir("Kasaların şifreli kopyası nereye konsun?"),
                                         mustexist=True)
        if klasor:
            self._yedek_ayarla(os.path.normpath(klasor))

    def _yedek_ayarla(self, klasor):
        self.m.ayarlar.yaz("yedek_klasoru", klasor)
        self.yenile()

    def _dil(self, deger):
        self.m.ayarlar.yaz("dil", deger)
        dil.sec(deger)
        if self.menu.kurulu_mu():
            self.menu.kur()
        self.after_idle(self._dili_goster)

    def _dili_goster(self):
        self.p.basligi_yaz()
        self.yenile()

    def _tema(self, deger):
        self.m.ayarlar.yaz("tema", deger)
        ctk.set_appearance_mode(deger)
