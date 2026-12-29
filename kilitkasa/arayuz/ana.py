"""Ana pencere: açık öğeler, bırakma alanı, kilitli kasalar ve ilk açılış."""
import os
import time
from datetime import date, datetime
from tkinter import filedialog

import customtkinter as ctk

from .. import SURUM, kasa as ks, windows as win
from ..dil import cevir, secili
from ..gunluk import hata_kaydet
from ..surum_denetimi import sayfayi_ac
from . import tema as t
from .ayarlar import AyarlarSayfasi
from .islem import durum_metni, sure_metni
from .kilavuz import KILAVUZ_SURUMU, KilavuzSayfasi
from .kosullar import KosullarSayfasi
from .surukle import birakmayi_ac

GORUNEN_SINIRI = 100
_TAZELEME_MS, _KILITLENIRKEN_MS = 1000, 100


def kisalt(yol, sinir=52):
    return yol if len(yol) <= sinir else yol[:sinir // 3] + "…" + yol[-(sinir - sinir // 3 - 1):]


def boyut_metni(bayt):
    for birim in ("B", "KB", "MB", "GB"):
        if bayt < 1024 or birim == "GB":
            if birim in ("B", "KB") or bayt >= 100:
                return f"{bayt:.0f} {birim}"
            metin = f"{bayt:.1f} {birim}"
            return metin.replace(".", ",") if secili() == "tr" else metin
        bayt /= 1024


def zaman_metni(zaman):
    an = datetime.fromtimestamp(zaman)
    gun = {0: cevir("bugün"), 1: cevir("dün")}.get((date.today() - an.date()).days) or an.strftime(cevir("%d.%m.%Y"))
    return f"{gun} {an.strftime(cevir('%H.%M'))}"


class AnaPencere(t.Pencere):
    def __init__(self, merkez):
        super().__init__("KilitKasa")
        self.merkez = merkez
        self.minsize(700, 520)
        self._govde, self._sayfa = None, None
        self.yeni_surum = ""
        self._ust_bolum()
        self.surumu_denetle()
        self.sayfa_ac(self._acilis_sayfasi())
        self.ortala(760, 640)
        birakmayi_ac(self, t.kok(), self._birakildi)

    def surumu_denetle(self):
        """Bilinen yeni sürümü hemen gösterir; ayar açıksa ve günü geldiyse arkada yeniden sorar."""
        denetim = self.merkez.surum_denetimi

        def goster(_=None):
            self.yeni_surum = denetim.yeni_surum()
        goster()
        if denetim.zamani_mi() and not self.merkez.onay_gerekli_mi():
            self.arkada(denetim.denetle, goster, hata_kaydet)

    def _yeni_kullanici_mi(self):
        return not self.merkez.ayarlar.oku()["karsilandi"] and not self.merkez.hesap.var_mi()

    def _acilis_sayfasi(self):
        """Açık kalmış öğe varken kılavuz araya girmez; pencere o öğeyi göstermek için açılmış olabilir."""
        if self.merkez.onay_gerekli_mi():
            return "kosullar"
        if self.merkez.ayarlar.oku()["kilavuz_surumu"] < KILAVUZ_SURUMU and not self.merkez.kayit.mevcut()[1]:
            return "kilavuz"
        return "karsilama" if self._yeni_kullanici_mi() else "kasalar"

    def kilavuz_sonrasi(self):
        """Kılavuzun son düğmesinin yazısı."""
        return cevir("Kuruluma geç") if self._yeni_kullanici_mi() else cevir("Programa geç")

    def kilavuz_bitti(self):
        self.merkez.ayarlar.yaz("kilavuz_surumu", KILAVUZ_SURUMU)
        if self.merkez.bekleyenleri_ac():
            self.destroy()
        else:
            self.sayfa_ac(self._acilis_sayfasi())

    def kosullari_goster(self):
        if self._sayfa != "kosullar":
            self.sayfa_ac("kosullar")

    def kosullar_kabul(self):
        self.merkez.onaylandi()
        self.surumu_denetle()
        self.sayfa_ac(self._acilis_sayfasi())

    def destroy(self):
        self.merkez.onaylanmadi()
        super().destroy()

    def _ust_bolum(self):
        ust = t.saydam(self, padx=28, pady=(22, 14))
        ctk.CTkLabel(ust, text="", image=t.kilit_simgesi(28)).pack(side="left")
        self._baslik = ctk.CTkLabel(ust, text="", font=self.yazi.buyuk, text_color=t.METIN)
        self._baslik.pack(side="left", padx=(10, 0))
        self._ayar_dugmesi = t.dugme(ust, cevir("Ayarlar"), self._ayar_degistir, "ikincil", self.yazi.govde)
        self._kilavuz_dugmesi = t.dugme(ust, cevir("Kılavuz"), lambda: self.sayfa_ac("kilavuz"), "yalin", self.yazi.govde)

    def _ayar_degistir(self):
        self.sayfa_ac(self._acilis_sayfasi() if self._sayfa == "ayarlar" else "ayarlar")

    def _geri_var_mi(self):
        return self._sayfa == "ayarlar" or self._sayfa == "kosullar" and not self.merkez.onay_gerekli_mi()

    def sayfa_ac(self, ad):
        if self._govde:
            self._govde.destroy()
        self._sayfa = ad
        self.basligi_yaz()
        self._govde = {"kasalar": KasalarSayfasi, "ayarlar": AyarlarSayfasi, "karsilama": KarsilamaSayfasi,
                       "kilavuz": KilavuzSayfasi, "kosullar": KosullarSayfasi}[ad](self)
        self._govde.pack(fill="both", expand=True, padx=28, pady=(0, 22))

    def basligi_yaz(self):
        """Başlık hangi sayfada olunduğunu söyler; tanıtım ve kurulumda programın kendi düğmeleri görünmez."""
        baslik = {"kilavuz": cevir("Kullanım kılavuzu"), "kosullar": cevir("Koşullar ve gizlilik"), "karsilama": cevir("Kurulum"),
                  "ayarlar": cevir("Ayarlar")}.get(self._sayfa, "KilitKasa")
        self._baslik.configure(text=baslik)
        self.title("KilitKasa" if baslik == "KilitKasa" else f"{baslik} - KilitKasa")
        self._ayar_dugmesi.configure(text=cevir("Geri") if self._geri_var_mi() else cevir("Ayarlar"))
        self._kilavuz_dugmesi.configure(text=cevir("Kılavuz"))
        self._ayar_dugmesi.pack_forget()
        self._kilavuz_dugmesi.pack_forget()
        if self._sayfa == "kasalar" or self._geri_var_mi():
            self._ayar_dugmesi.pack(side="right")
        if self._sayfa == "kasalar":
            self._kilavuz_dugmesi.pack(side="right", padx=(0, 6))

    def islem(self, komut, *yollar):
        pencere = self.merkez.istek(komut, yollar, ust=self)
        pencere.bind("<Destroy>", lambda e: e.widget is pencere and self._islem_kapandi(), add="+")

    def _islem_kapandi(self):
        if self.yasiyor_mu() and hasattr(self._govde, "yenile"):
            self.after_idle(lambda: self.yasiyor_mu() and self._govde.yenile())

    def tazele(self):
        if hasattr(self._govde, "izle"):
            self._govde.izle()

    def _birakildi(self, yollar):
        if self.yasiyor_mu() and yollar:
            self.islem("dosya", *map(os.path.normpath, yollar))


class KarsilamaSayfasi(ctk.CTkFrame):
    """İlk açılışta üç adım: ana şifre, güvenlik soruları (isteğe bağlı) ve sağ tık menüsü."""

    def __init__(self, pencere):
        super().__init__(pencere, fg_color="transparent")
        self.p, self.m = pencere, pencere.merkez
        self._ic = None
        self.yenile()

    def yenile(self):
        if self._ic:
            self._ic.destroy()
        self._ic = t.saydam(self, expand=True, fill="both")
        ctk.CTkLabel(self._ic, text=cevir("Kilitlemeye üç adım"), font=self.p.yazi.baslik,
                     text_color=t.METIN).pack(anchor="w", pady=(8, 2))
        ctk.CTkLabel(self._ic, text=cevir("Dosyaların bu bilgisayardan çıkmaz. Şifreni kimse senin yerine sıfırlayamaz."),
                     font=self.p.yazi.govde, text_color=t.SOLUK).pack(anchor="w", pady=(0, 14))
        hazir, sorular = self.m.hesap.var_mi(), bool(self.m.hesap.sorular())
        self._adim("1", cevir("Ana şifreni belirle"),
                   cevir("Bir de kurtarma anahtarı alacaksın; onu kâğıda ya da USB'ye kaydet."), hazir,
                   None if hazir else lambda ust: t.dugme(ust, cevir("Başla"), lambda: self._islem("sifre-kur"), "birincil",
                                                          self.p.yazi.kalin))
        self._adim("2", cevir("Güvenlik soruları"),
                   cevir("İsteğe bağlı. Şifreni unutursan bu bilgisayarda işe yarar."), sorular,
                   (lambda ust: t.dugme(ust, cevir("Kur…"), lambda: self._islem("sorular"), "ikincil", self.p.yazi.govde))
                   if hazir and not sorular else None)
        menu = AyarlarSayfasi.anahtar
        from ..kabuk import SagTikMenusu
        kayit = SagTikMenusu()
        self._adim("3", cevir("Sağ tık menüsü"), cevir("Dosya ve klasörleri doğrudan Explorer'dan kilitle."), False,
                   menu(kayit.kurulu_mu(), lambda acik: kayit.kur() if acik else kayit.kaldir()))
        t.dugme(self._ic, cevir("Kullanmaya başla") if hazir else cevir("Şimdilik geç"), self._bitir,
                "birincil" if hazir else "yalin", self.p.yazi.kalin, height=40, width=170).pack(anchor="e", pady=(12, 0))

    def _adim(self, no, baslik, aciklama, tamam, uretici):
        kutu = t.kart(self._ic)
        kutu.pack(fill="x", pady=(0, 10))
        t.simge_kutusu(kutu, 36, t.Simge.TAMAM if tamam else no, self.p.yazi.simge if tamam else self.p.yazi.kalin
                       ).pack(side="left", padx=(18, 14), pady=18)
        if uretici:
            uretici(kutu).pack(side="right", padx=16)
        yazi = t.saydam(kutu, side="left", expand=True, padx=(0, 16), pady=12)
        ctk.CTkLabel(yazi, text=baslik, font=self.p.yazi.kalin, text_color=t.METIN, height=22).pack(anchor="w")
        ctk.CTkLabel(yazi, text=aciklama, font=self.p.yazi.kucuk, text_color=t.SOLUK, wraplength=420, justify="left").pack(anchor="w")

    def _islem(self, komut):
        self.p.islem(komut)

    def _bitir(self):
        self.m.ayarlar.yaz("karsilandi", True)
        self.p.sayfa_ac("kasalar")


class KasalarSayfasi(ctk.CTkFrame):
    def __init__(self, pencere):
        super().__init__(pencere, fg_color="transparent")
        self.p, self.m = pencere, pencere.merkez
        self._gosterilen, self._acik_imza, self._canli = None, None, {}
        self._uyari_yeri = t.saydam(self)
        self._acik_yeri = t.saydam(self)
        self._birakma_alani()
        self._liste_basi()
        self._liste, self._siradaki = None, None
        self.izle()

    def yenile(self):
        self._gosterilen = self._acik_imza = None
        self._guncelle()

    def izle(self):
        """Listeyi hemen yeniler ve sonraki bakışı kurar; bir öğe kilitlenirken daha sık bakar."""
        if self._siradaki:
            self.after_cancel(self._siradaki)
        self._guncelle()
        kilitleniyor = any(oge.kilitleniyor for oge in self.m.nobetci.ogeler())
        self._siradaki = self.after(_KILITLENIRKEN_MS if kilitleniyor else _TAZELEME_MS, self.izle)

    def destroy(self):
        self.after_cancel(self._siradaki)
        super().destroy()

    def _guncelle(self):
        kilitli, acik = self.m.kayit.mevcut()
        izlenen = {os.path.normcase(o.hedef): o for o in self.m.nobetci.ogeler()}
        imza = (tuple(acik), tuple(sorted(izlenen)), self.m.hesap.kurtarma_var_mi(), self.p.yeni_surum)
        if imza != self._acik_imza:
            self._acik_imza = imza
            self._uyariyi_ciz()
            self._aciklari_ciz(acik, izlenen)
        for yol, (etiket, dugme) in self._canli.items():
            oge = izlenen.get(yol)
            if oge:
                kalan = ""
                if oge.bitis and not oge.kilitleniyor:
                    kalan = cevir(" En geç {sure} sonra.", sure=sure_metni(oge.bitis - time.time()))
                self._yaz(etiket, durum_metni(oge) + kalan)
                self._yaz(dugme, cevir("%{oran}", oran=int(oge.oran * 100)) if oge.kilitleniyor else cevir("Şimdi kilitle"))
        self._zamanlar = self.m.kayit.kilitlenme_zamanlari()
        simdiki = (tuple(kilitli), tuple(self.m.kayit.ulasilamayan()), self._ara.get().strip().casefold(),
                   tuple(self._zamanlar.items()), date.today())
        if simdiki != self._gosterilen:
            if self._gosterilen and simdiki[0] != self._gosterilen[0]:
                self.m.yuvalari_yay()
            self._gosterilen = simdiki
            self._listeyi_ciz(*simdiki[:3])

    @staticmethod
    def _yaz(parca, metin):
        if parca.cget("text") != metin:
            parca.configure(text=metin)

    @staticmethod
    def _bosalt(yer):
        for parca in yer.winfo_children():
            parca.destroy()
        yer.configure(height=1)

    def _uyariyi_ciz(self):
        self._bosalt(self._uyari_yeri)
        if self.p.yeni_surum:
            self._bildirim(cevir("Yeni sürüm hazır: {surum}. Sendeki: {eski}.", surum=self.p.yeni_surum, eski=SURUM),
                           cevir("İndirme sayfası"), sayfayi_ac, t.KILITLI, t.KILITLI_ZEMIN)
        if self.m.hesap.var_mi() and not self.m.hesap.kurtarma_var_mi():
            self._bildirim(cevir("Kurtarma anahtarın yok. Şifreni unutursan hiçbir kasan açılmaz."),
                           cevir("Oluştur…"), lambda: self.p.islem("kurtarma-yenile"), t.ACIK, t.ACIK_ZEMIN)

    def _bildirim(self, metin, dugme, komut, renk, zemin):
        kutu = t.kart(self._uyari_yeri, fg_color=zemin, border_color=renk)
        kutu.pack(fill="x", pady=(0, 10))
        t.dugme(kutu, dugme, komut, "ikincil", self.p.yazi.govde, height=32, border_color=renk).pack(side="right", padx=12, pady=10)
        ctk.CTkLabel(kutu, text=metin, font=self.p.yazi.govde, text_color=renk).pack(side="left", padx=16)

    def _aciklari_ciz(self, acik, izlenen):
        self._bosalt(self._acik_yeri)
        self._canli = {}
        for yol in acik:
            oge = izlenen.get(os.path.normcase(yol))
            kutu = t.kart(self._acik_yeri, border_color=t.ACIK, fg_color=t.ACIK_ZEMIN if oge else t.YUZEY)
            kutu.pack(fill="x", pady=(0, 8))
            ctk.CTkLabel(kutu, text="", image=t.kilit_simgesi(22, True)).pack(side="left", padx=(16, 12), pady=12)
            daha = t.dugme(kutu, t.Simge.DAHA, None, "yalin", self.p.yazi.simge, height=32, width=36)
            daha.configure(command=lambda d=daha, y=yol: t.acilir_menu(
                self.p, d, (cevir("Göster"), lambda: self.m.goster(y)),
                *([(cevir("30 dakika daha ver"), lambda: self._uzat(y))] if self._sureli_mi(y) else [])))
            daha.pack(side="right", padx=(0, 10))
            dugme = t.dugme(kutu, cevir("Şimdi kilitle") if oge else cevir("Kilitle"), lambda y=yol: self._acigi_kilitle(y),
                            "birincil", self.p.yazi.govde, height=32, width=110)
            dugme.pack(side="right", padx=(0, 4))
            t.dugme(kutu, cevir("Kilidi kaldır"), lambda y=yol: self._kilidi_kaldir(y), "yalin", self.p.yazi.govde,
                    height=32, width=96).pack(side="right", padx=(0, 4))
            yazi = t.saydam(kutu, side="left", expand=True, padx=(0, 8), pady=8)
            ctk.CTkLabel(yazi, text=cevir("{ad} açık", ad=kisalt(os.path.basename(yol), 36)), font=self.p.yazi.kalin,
                         text_color=t.METIN, height=20).pack(anchor="w")
            durum = ctk.CTkLabel(yazi, text="" if oge else cevir("Açık kalmış ve izlenmiyor; kendiliğinden kilitlenmez."),
                                 font=self.p.yazi.kucuk, text_color=t.ACIK, height=18, wraplength=330, justify="left")
            durum.pack(anchor="w")
            if oge:
                self._canli[os.path.normcase(yol)] = (durum, dugme)

    def _acigi_kilitle(self, yol):
        if self.m.nobetci.oge(yol):
            self.m.nobetci.kilitle([yol])
            self.izle()
        else:
            self.p.islem("klasor" if os.path.isdir(yol) else "dosya", yol)

    def _sureli_mi(self, yol):
        oge = self.m.nobetci.oge(yol)
        return bool(oge and oge.bitis)

    def _uzat(self, yol):
        if self._sureli_mi(yol):
            oge = self.m.nobetci.oge(yol)
            oge.bitis = max(oge.bitis, time.time()) + 30 * 60
        self._guncelle()

    def _kilidi_kaldir(self, yol):
        self.m.kilitsiz_birak(yol)
        self._guncelle()

    def _birakma_alani(self):
        kutu = t.kart(self, border_width=2)
        kutu.pack(fill="x")
        t.simge_kutusu(kutu, 40, t.Simge.YUKLE, self.p.yazi.simge).pack(pady=(16, 4))
        ctk.CTkLabel(kutu, text=cevir("Kilitlemek için dosya ya da klasörü buraya bırak"), font=self.p.yazi.kalin,
                     text_color=t.METIN).pack(pady=(2, 6))
        satir = ctk.CTkFrame(kutu, fg_color="transparent")
        satir.pack(pady=(0, 16))
        t.dugme(satir, cevir("Klasör seç…"), self._klasor_sec, "ikincil", self.p.yazi.govde, height=32,
                width=110).pack(side="left", padx=4)
        t.dugme(satir, cevir("Dosya seç…"), self._dosya_sec, "ikincil", self.p.yazi.govde, height=32,
                width=110).pack(side="left", padx=4)

    def _liste_basi(self):
        satir = t.saydam(self, pady=(16, 8))
        self._baslik = ctk.CTkLabel(satir, text="", font=self.p.yazi.kalin, text_color=t.SOLUK)
        self._baslik.pack(side="left")
        self._ara_dugmesi = t.dugme(satir, cevir("Kasa bul…"), self._kasa_ara, "yalin", self.p.yazi.govde, height=32,
                                    width=80)
        self._ara_dugmesi.pack(side="right")
        self._ara = ctk.CTkEntry(satir, placeholder_text=cevir("Kasalarda ara"), font=self.p.yazi.kucuk, height=32,
                                 width=190, corner_radius=8, border_width=1, fg_color=t.YUZEY, border_color=t.CIZGI, text_color=t.METIN,
                                 placeholder_text_color=t.SOLUK)
        self._ara.pack(side="right", padx=(0, 6))
        self._ara.bind("<KeyRelease>", lambda _: self._guncelle(), add="+")

    def _listeyi_ciz(self, kilitli, ulasilamayan, aranan):
        if self._liste:
            self._liste.destroy()
        self._yaz(self._baslik, cevir("Kilitli ({sayi})", sayi=len(kilitli) + len(ulasilamayan)))
        uygun = [(k, k in ulasilamayan) for k in [*reversed(kilitli), *ulasilamayan] if aranan in self.m.ad(k).casefold()]
        if not uygun:
            self._liste = t.kart(self)
            self._liste.pack(fill="both", expand=True)
            ctk.CTkLabel(self._liste, text=cevir("Eşleşen kasa yok.") if aranan else cevir("Henüz kilitli bir şey yok."),
                         font=self.p.yazi.govde, text_color=t.SOLUK).place(relx=0.5, rely=0.5, anchor="center")
            return
        self._liste = t.Kayan(self, t.YUZEY, corner_radius=t.KOSE, border_width=1, border_color=t.CIZGI)
        self._liste.pack(fill="both", expand=True)
        for sira, (kasa, uzakta) in enumerate(uygun[:GORUNEN_SINIRI]):
            if sira:
                t.ayirici(self._liste.ic, padx=(56, 8))
            self._satir(kasa, uzakta)
        if len(uygun) > GORUNEN_SINIRI:
            ctk.CTkLabel(self._liste.ic, text=cevir("{adet} kasa daha var; aramayla daralt.", adet=len(uygun) - GORUNEN_SINIRI),
                         font=self.p.yazi.kucuk, text_color=t.SOLUK).pack(pady=10)

    def _satir(self, kasa, uzakta):
        klasor_mu, ad = os.path.basename(kasa) == ks.KASA_ADI, self.m.ad(kasa)
        yer = os.path.dirname(os.path.dirname(kasa) if klasor_mu else kasa)
        satir = t.saydam(self._liste.ic, padx=4, pady=7)
        simge = t.Simge.USB if uzakta else t.Simge.KLASOR if klasor_mu else t.Simge.dosya(ad)
        t.simge_kutusu(satir, 34, simge, self.p.yazi.simge, *((t.SECIM_UZERI, t.SOLUK) if uzakta else ())
                       ).pack(side="left", padx=(6, 12))
        daha = t.dugme(satir, t.Simge.DAHA, None, "yalin", self.p.yazi.simge, height=32, width=36)
        daha.configure(command=lambda: t.acilir_menu(self.p, daha, *self._menu(kasa, uzakta)))
        daha.pack(side="right", padx=(0, 4))
        if not uzakta:
            t.dugme(satir, cevir("Kilidi kaldır"), lambda: self.p.islem("kaldir", kasa), "yalin", self.p.yazi.govde,
                    height=32, width=96).pack(side="right", padx=(0, 4))
            t.dugme(satir, cevir("Aç"), lambda: self.p.islem("ac", kasa), "ikincil", self.p.yazi.govde, height=32,
                    width=64).pack(side="right", padx=(0, 4))
        yazi = t.saydam(satir, side="left", expand=True)
        ctk.CTkLabel(yazi, text=kisalt(ad, 44), font=self.p.yazi.kalin, text_color=t.METIN, height=20).pack(anchor="w")
        ctk.CTkLabel(yazi, text=self._ayrinti(kasa, yer, uzakta), font=self.p.yazi.kucuk, text_color=t.SOLUK, height=18,
                     anchor="w").pack(fill="x")

    def _ayrinti(self, kasa, yer, uzakta):
        if uzakta:
            return cevir("{disk} diski takılı değil", disk=os.path.splitdrive(kasa)[0])
        try:
            boy = os.path.getsize(win.uzun_yol(kasa))
        except OSError:
            return kisalt(yer)
        parcalar, zaman = [boyut_metni(boy), kisalt(yer, 32)], self._zamanlar.get(os.path.normcase(kasa))
        if zaman:
            parcalar.insert(0, cevir("Kilitlendi: {zaman}", zaman=zaman_metni(zaman)))
        return "  ·  ".join(parcalar)

    def _menu(self, kasa, uzakta):
        unut = (cevir("Listeden çıkar (kasa silinmez)"), lambda: self.m.kayit.unut(kasa))
        if uzakta:
            return (unut,)
        return ((cevir("Klasörünü göster"), lambda: self.m.goster(os.path.dirname(kasa))),
                (cevir("Sağlam mı denetle"), lambda: self.p.islem("denetle", kasa)), None, unut)

    def _klasor_sec(self):
        yol = filedialog.askdirectory(parent=self.p, title=cevir("Kilitlenecek klasörü seç"), mustexist=True)
        if yol:
            self.p.islem("klasor", os.path.normpath(yol))

    def _dosya_sec(self):
        yollar = filedialog.askopenfilenames(parent=self.p, title=cevir("Kilitlenecek dosyaları seç"))
        if yollar:
            self.p.islem("dosya", *map(os.path.normpath, yollar))

    def _kasa_ara(self):
        kok = filedialog.askdirectory(parent=self.p, title=cevir("Kasaların aranacağı klasörü seç"), mustexist=True)
        if not kok:
            return
        self._ara_dugmesi.configure(state="disabled", text=cevir("Aranıyor…"))

        def ara():
            bulunan = [os.path.normpath(os.path.join(dizin, ad)) for dizin, _, adlar in os.walk(kok)
                       for ad in adlar if ad.lower().endswith(ks.UZANTI)]
            self.m.kayit.ekle(bulunan)
            return len(bulunan)

        def bitti(metin):
            if self.winfo_exists():
                self._ara_dugmesi.configure(state="normal", text=metin)
                self.after(3000, lambda: self.winfo_exists() and self._ara_dugmesi.configure(text=cevir("Kasa bul…")))
        self.p.arkada(ara, lambda adet: bitti(cevir("{sayi} bulundu", sayi=adet)), lambda _: bitti(cevir("Okunamadı")))
