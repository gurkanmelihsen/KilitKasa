"""Tek pencerede yürüyen işlemler: kilitleme, açma, denetleme ve açık öğe görünümü."""
import ctypes
import os
import subprocess
import threading
import time

import customtkinter as ctk

from .. import kasa as ks
from ..dil import cevir, isaret
from ..gunluk import hata_kaydet
from ..hatalar import Iptal, KilitHatasi, YanlisSifre
from ..hesap import EN_AZ_SIFRE, AnahtarDeneyici, SifreDeneyici
from ..kullanim import Kullanim
from ..sifreleme import TUR_KLASOR
from ..yasaklar import yasak_mi
from . import tema as t
from .sifre_gucu import sifre_gucu

GENISLIK = 460
KENAR = 24
SURELER = {isaret("Kapalı"): 0, isaret("15 dk"): 15, isaret("30 dk"): 30, isaret("1 saat"): 60}
YANLIS_SIFRE = isaret("Şifre yanlış. Büyük harf ve klavye dilini kontrol et.")
CALISTIRILABILIR = {u.lower() for u in os.environ.get("PATHEXT", "").split(";")} | set(
    ".exe .com .bat .cmd .lnk .ps1 .url .scr .pyw .msix .msixbundle .appinstaller .application .settingcontent-ms .search-ms "
    ".searchconnector-ms .wsb .jar .iso".split())
EXPLORER = os.path.join(os.environ["SystemRoot"], "explorer.exe")
_CAPS_LOCK = 0x14


def kasa_gorunen_adi(kasa):
    if os.path.basename(kasa) == ks.KASA_ADI:
        return os.path.basename(os.path.dirname(kasa))
    return os.path.basename(kasa).removesuffix(ks.UZANTI)


def ozet_ad(adlar):
    return f"“{adlar[0]}”" if len(adlar) == 1 else cevir("{adet} öğe", adet=len(adlar))


def hata_metni(hata):
    if isinstance(hata, KilitHatasi):
        return str(hata)
    hata_kaydet(hata)
    return cevir("Beklenmedik hata: {hata}", hata=hata)


def sifresiz_kalanlar(yollar, sinir=10):
    metin = cevir("Şu şifresiz kopyalar hâlâ duruyor:\n") + "\n".join(yollar[:sinir])
    return metin + (cevir("\nve {sayi} tane daha", sayi=len(yollar) - sinir) if len(yollar) > sinir else "")


def calistirilir_mi(yol):
    """Açılınca kod çalıştırabilecek bir tür mü? Kendi listemizi Windows'un tehlikeli tür listesi tamamlar."""
    uzanti = os.path.splitext(yol.rstrip(". "))[1].lower()
    return uzanti in CALISTIRILABILIR or bool(uzanti and ctypes.windll.shlwapi.AssocIsDangerous(ctypes.c_wchar_p(uzanti)))


def hedefi_goster(yol):
    """Klasörü ya da belgeyi açar; çalıştırılabilir dosyayı yalnızca Explorer'da seçer."""
    if os.path.isfile(yol) and calistirilir_mi(yol):
        subprocess.Popen(f'"{EXPLORER}" /select,"{yol}"')
        return
    try:
        os.startfile(yol)
    except OSError:
        pass


def sure_metni(saniye):
    saniye = max(int(saniye), 0)
    if saniye < 3600:
        return f"{saniye // 60}:{saniye % 60:02d}"
    return cevir("{saat} sa {dakika} dk", saat=saniye // 3600, dakika=saniye % 3600 // 60)


def durum_metni(oge):
    """Açık öğenin şu anki durumunu ve ne zaman kilitleneceğini anlatan tek cümle."""
    if oge.kilitleniyor:
        return cevir("Kilitleniyor…")
    if oge.uyari and oge.tutuluyor:
        return cevir("Başka bir programda açık. Orada kapatınca kilitlenecek.")
    if oge.uyari and time.time() < oge.bekle:
        return cevir("Kilitlenemedi, {sure} sonra yeniden denenecek.", sure=sure_metni(oge.bekle - time.time()))
    kapanma = {Kullanim.KULLANIMDA: cevir("Kapatınca kendiliğinden kilitlenir."),
               Kullanim.KAPANDI: cevir("Kapatıldı, birazdan kilitlenecek."),
               Kullanim.BELIRSIZ: cevir("Bu programda kapanış anlaşılamıyor; süre dolunca kilitlenir.")}.get(oge.kullanim)
    if not kapanma:
        kapanma = cevir("Kapatınca kendiliğinden kilitlenir.") if time.time() - oge.baslangic < 30 else \
            cevir("Hangi programda açık olduğu anlaşılamadı; süre dolunca kilitlenir.")
    return kapanma


class IslemPenceresi(t.Pencere):
    """Görünümleri sırayla aynı çerçevede gösteren küçük pencere."""

    def __init__(self, merkez, ust=None):
        super().__init__("KilitKasa", ust)
        self.merkez = merkez
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self._kapat_istegi)
        self.bind("<Escape>", lambda _: self._kapat_istegi())
        self._govde = None
        self._iptal = threading.Event()
        self._calisiyor = False
        self.kapanirken = None

    def _kapat_istegi(self):
        if self._calisiyor:
            self.iptal_et()
        elif self.kapanirken:
            self.kapanirken()
        else:
            self.destroy()

    def _yeni_gorunum(self, baslik, aciklama="", acik=False, renk=None):
        if self._govde:
            self._govde.destroy()
        self.unbind("<Return>")
        self.kapanirken = None
        self._govde = ctk.CTkFrame(self, fg_color="transparent")
        self._govde.pack(fill="both", expand=True, padx=KENAR, pady=KENAR)
        ust = ctk.CTkFrame(self._govde, fg_color="transparent")
        ust.pack(fill="x")
        zemin = t.ACIK_ZEMIN if acik or renk else t.KILITLI_ZEMIN
        kutu = ctk.CTkFrame(ust, width=48, height=48, corner_radius=12, fg_color=zemin)
        kutu.pack(side="left", anchor="n")
        kutu.pack_propagate(False)
        ctk.CTkLabel(kutu, text="", image=t.kilit_simgesi(26, acik, renk)).pack(expand=True)
        yazi = ctk.CTkFrame(ust, fg_color="transparent")
        yazi.pack(side="left", fill="x", expand=True, padx=(14, 0))
        self.metin(yazi, baslik, self.yazi.baslik, genislik=340)
        if aciklama:
            self.metin(yazi, aciklama, renk=t.SOLUK, genislik=340)
        return self._govde

    def metin(self, ust, icerik, yazi=None, renk=t.METIN, genislik=GENISLIK - 2 * KENAR, **pack):
        etiket = ctk.CTkLabel(ust, text=icerik, font=yazi or self.yazi.govde, text_color=renk,
                              wraplength=genislik, justify="left", anchor="w")
        etiket.pack(anchor="w", **pack)
        return etiket

    def dugmeler(self, *tanimlar):
        """(metin, komut, tür) üçlülerini sağdan sola dizer; ilki Enter'a bağlanır."""
        satir = ctk.CTkFrame(self._govde, fg_color="transparent")
        satir.pack(fill="x", side="bottom", pady=(20, 0))
        for metin, komut, tur in tanimlar:
            t.dugme(satir, metin, komut, tur, self.yazi.kalin if tur == "birincil" else self.yazi.govde
                    ).pack(side="right", padx=(8, 0))
        self.bind("<Return>", lambda _: tanimlar[0][1]())

    def sigdir(self):
        self.update_idletasks()
        yukseklik = int(self._govde.winfo_reqheight() / self._get_window_scaling()) + 2 * KENAR
        if self.state() == "withdrawn":
            self.ortala(GENISLIK, yukseklik)
            self.goster()
        else:
            self.geometry(f"{GENISLIK}x{yukseklik}")

    def sifre_iste(self, baslik, aciklama, tamam, dugme, hata="", yeni=False, unuttum=None, secenek=None):
        """Şifre görünümü. `yeni` tekrar kutusu ve güç göstergesi ekler; `secenek` metinli bir onay kutusudur.

        Onay kutusu varsa `tamam(şifre, seçili mi)`, yoksa `tamam(şifre)` çağrılır.
        """
        g = self._yeni_gorunum(baslik, aciklama)
        self.metin(g, cevir("Yeni ana şifre") if yeni else cevir("Şifre"), self.yazi.kucuk, t.SOLUK, pady=(18, 2))
        kutular = [self.giris_kutusu(g, gizli=True)]
        if yeni:
            self._guc_gostergesi(g, kutular[0])
            self.metin(g, cevir("Tekrar"), self.yazi.kucuk, t.SOLUK, pady=(8, 2))
            kutular.append(self.giris_kutusu(g, gizli=True))
        satir = t.saydam(g, pady=(10, 0))
        acik = ctk.BooleanVar(value=False)
        self._onay_kutusu(satir, cevir("Şifreyi göster"), acik, lambda: [
            k.configure(show="" if acik.get() else "●") for k in kutular]).pack(side="left")
        if unuttum:
            t.dugme(satir, cevir("Şifremi unuttum"), unuttum, "yalin", self.yazi.kucuk, height=26,
                    width=60).pack(side="right")
        ek = ctk.BooleanVar(value=False)
        if secenek:
            self._onay_kutusu(g, secenek, ek).pack(anchor="w", pady=(10, 0))
        hata_etiketi = self.metin(g, hata, self.yazi.kucuk, t.HATA, pady=(8, 0))
        hata_etiketi.configure(height=18)
        self._caps_lock_uyarisi(kutular, hata_etiketi)

        def onayla():
            sifre = kutular[0].get()
            sorun = self._sifre_sorunu(sifre, kutular)
            if sorun:
                hata_etiketi.configure(text=sorun)
                self.sigdir()
                return
            tamam(sifre, ek.get()) if secenek else tamam(sifre)
        self.dugmeler((dugme, onayla, "birincil"), (cevir("Vazgeç"), self._kapat_istegi, "ikincil"))
        self.sigdir()
        self.odakla(kutular[0])
        self.sifre_kutulari, self.onayla, self.ek_secim = kutular, onayla, ek

    def _onay_kutusu(self, ust, metin, degisken, komut=None):
        return t.onay_kutusu(ust, metin, degisken, self.yazi.kucuk, komut)

    @staticmethod
    def _caps_lock_uyarisi(kutular, etiket):
        uyari = cevir("Caps Lock açık.")

        def bak(_):
            acik = ctypes.windll.user32.GetKeyState(_CAPS_LOCK) & 1
            if acik and not etiket.cget("text"):
                etiket.configure(text=uyari)
            elif not acik and etiket.cget("text") == uyari:
                etiket.configure(text="")
        for kutu in kutular:
            kutu.bind("<KeyRelease>", bak, add="+")
            kutu.bind("<FocusIn>", bak, add="+")

    @staticmethod
    def _sifre_sorunu(sifre, kutular):
        if not sifre:
            return cevir("Şifreni yaz.")
        if len(kutular) == 2:
            if len(sifre) < EN_AZ_SIFRE:
                return cevir("Şifre en az {en_az} karakter olmalı.", en_az=EN_AZ_SIFRE)
            if sifre != kutular[1].get():
                return cevir("İki şifre aynı değil.")
        return None

    def giris_kutusu(self, ust, gizli=False):
        kutu = ctk.CTkEntry(ust, show="●" if gizli else "", height=40, corner_radius=8, border_width=1, font=self.yazi.govde,
                            fg_color=t.YUZEY, border_color=t.CIZGI, text_color=t.METIN)
        kutu.pack(fill="x")
        kutu.bind("<FocusIn>", lambda _: kutu.configure(border_color=t.KILITLI), add="+")
        kutu.bind("<FocusOut>", lambda _: kutu.configure(border_color=t.CIZGI), add="+")
        return kutu

    def _guc_gostergesi(self, ust, kutu):
        cubuk = ctk.CTkProgressBar(ust, height=4, corner_radius=2, fg_color=t.CIZGI, progress_color=t.CIZGI)
        cubuk.set(0)
        cubuk.pack(fill="x", pady=(8, 2))
        etiket = self.metin(ust, cevir("Birkaç kelimelik bir cümle hem güçlü hem akılda kalıcıdır."), self.yazi.kucuk,
                            t.SOLUK)

        def yenile(_):
            duzey, aciklama = sifre_gucu(kutu.get())
            renk = (t.HATA, t.HATA, t.ACIK, t.KILITLI)[duzey]
            cubuk.configure(progress_color=renk)
            cubuk.set((duzey + 1) / 4 if kutu.get() else 0)
            etiket.configure(text=aciklama, text_color=renk)
        kutu.bind("<KeyRelease>", yenile, add="+")

    def ilerleme(self, baslik, is_, tamam, hata, belirsiz=False):
        """is_(bildir) işlevini arka planda çalıştırır; bildir(oran, ayrıntı) iptal istenince Iptal fırlatır."""
        g = self._yeni_gorunum(baslik)
        ayrinti = self.metin(g, cevir("Hazırlanıyor…"), self.yazi.kucuk, t.SOLUK, pady=(18, 6))
        cubuk = ctk.CTkProgressBar(g, height=8, corner_radius=4, fg_color=t.CIZGI, progress_color=t.KILITLI,
                                   mode="indeterminate" if belirsiz else "determinate")
        cubuk.pack(fill="x")
        cubuk.start() if belirsiz else cubuk.set(0)
        self.dugmeler((cevir("Durdur"), self.iptal_et, "ikincil"))
        self._ayrinti = ayrinti
        self._iptal.clear()
        self._calisiyor = True
        self.sigdir()
        basladi, son = time.monotonic(), [0.0]

        def bildir(oran, metin):
            if self._iptal.is_set():
                raise Iptal("İşlem durduruldu. Kalan öğeler olduğu gibi duruyor.")
            simdi = time.monotonic()
            if simdi - son[0] > 0.08 or oran >= 1:
                son[0] = simdi
                t.kok().arayuzde(goster, oran, metin, simdi - basladi)

        def goster(oran, metin, gecen):
            if not self._calisiyor or self._iptal.is_set() or belirsiz or not self.yasiyor_mu():
                return
            cubuk.set(oran)
            kalan = gecen / oran - gecen if oran > 0.05 and gecen > 2 else None
            ayrinti.configure(text=cevir("%{oran}", oran=int(oran * 100)) + f"  {metin}"
                              + (f"  ({self._sure(kalan)})" if kalan else ""))

        def bitince(islev):
            def sarili(deger):
                self._calisiyor = False
                if belirsiz:
                    cubuk.stop()
                islev(deger)
            return sarili
        self.arkada(lambda: is_(bildir), bitince(tamam), bitince(hata))

    @staticmethod
    def _sure(saniye):
        if saniye < 60:
            return cevir("yaklaşık {sayi} sn kaldı", sayi=int(saniye) + 1)
        return cevir("yaklaşık {sayi} dk kaldı", sayi=round(saniye / 60))

    def iptal_et(self):
        if self._calisiyor:
            self._iptal.set()
            self._ayrinti.configure(text=cevir("Durduruluyor…"))

    def sonuc(self, baslik, aciklama="", sorunlar=(), acik=False, tekrar=None, kapaninca=None, gosterilen=None):
        g = self._yeni_gorunum(baslik, aciklama, acik, t.HATA if sorunlar else None)
        if sorunlar:
            kutu = ctk.CTkTextbox(g, height=min(56 + 42 * len(sorunlar), 220), font=self.yazi.kucuk, wrap="word",
                                  corner_radius=8, fg_color=t.YUZEY, text_color=t.METIN, border_width=1,
                                  border_color=t.CIZGI)
            kutu.insert("1.0", "\n\n".join(f"{ad}\n{neden}" for ad, neden in sorunlar))
            kutu.configure(state="disabled")
            kutu.pack(fill="x", pady=(16, 0))
        kapat = kapaninca or self.destroy
        tanimlar = [(cevir("Tekrar dene"), tekrar, "birincil"), (cevir("Kapat"), kapat, "ikincil")] if tekrar else \
            [(cevir("Tamam"), kapat, "birincil")]
        if gosterilen:
            tanimlar.append((cevir("Göster"), lambda: (hedefi_goster(gosterilen), kapat()), "ikincil"))
        self.dugmeler(*tanimlar)
        self.kapanirken = kapat
        self.sigdir()

    def secim(self, baslik, aciklama, *tanimlar, renk=None):
        self._yeni_gorunum(baslik, aciklama, renk=renk)
        self.dugmeler(*tanimlar)
        self.sigdir()


class KilitlemeAkisi:
    """Ana şifreyi alır ve verilen öğeleri sırayla kilitler."""

    def __init__(self, pencere, hedefler, ana=None):
        self.p, self.m, self.hedefler, self.ana = pencere, pencere.merkez, hedefler, ana
        self.ad = ozet_ad([os.path.basename(h) for h in hedefler])

    def baslat(self):
        if self.ana:
            self._kilitle()
            return
        nedenler = [(os.path.basename(h) or h, yasak_mi(h)) for h in self.hedefler]
        yasaklar = [(ad, neden) for ad, neden in nedenler if neden]
        if yasaklar:
            self.p.sonuc(cevir("Burası kilitlenemez"), sorunlar=yasaklar)
        elif all(self.m.nobetci.oge(h) for h in self.hedefler):
            AcikGorunumu(self.p, self.hedefler).kilitle()
        elif not self.m.hesap.var_mi():
            from .sifre import KurulumAkisi
            KurulumAkisi(self.p, self._anahtarla).baslat()
        elif self.m.oturum.al():
            self._anahtarla(self.m.oturum.al())
        else:
            self._sor()

    def _sor(self, hata=""):
        self.p.sifre_iste(cevir("{ad} kilitlenecek", ad=self.ad), cevir("Ana şifreni gir."), self._kontrol, cevir("Kilitle"),
                          hata, unuttum=self._unuttum)

    def _unuttum(self):
        from .sifre import KurtarmaAkisi
        KurtarmaAkisi(self.p, self._anahtarla, self._sor).baslat()

    def _kontrol(self, sifre):
        self.p.ilerleme(cevir("Şifre kontrol ediliyor"), lambda _: self.m.hesap.ac(sifre), self._anahtarla, self._hata,
                        belirsiz=True)

    def _hata(self, hata):
        if isinstance(hata, YanlisSifre):
            self._sor(cevir(YANLIS_SIFRE))
        else:
            self.p.sonuc(cevir("Kilitlenemedi"), sorunlar=[(self.ad, hata_metni(hata))])

    def _anahtarla(self, ana):
        self.ana = ana
        self.m.oturum.koy(ana)
        self._kilitle()

    def _kilitle(self):
        def is_(bildir):
            sorunlar, kalanlar = [], []
            for sira, hedef in enumerate(self.hedefler):
                ad = os.path.basename(hedef)
                try:
                    kalan, yedek_sorunu = self.m.kilitleyici.kilitle(
                        hedef, self.ana, lambda oran: bildir((sira + oran) / len(self.hedefler), ad))
                except Iptal as e:
                    sorunlar += [(os.path.basename(h), str(e)) for h in self.hedefler[sira:]]
                    kalanlar += self.hedefler[sira:]
                    break
                except Exception as e:
                    sorunlar.append((ad, hata_metni(e)))
                    kalanlar.append(hedef)
                    continue
                self.m.nobetci.birak(hedef)
                if kalan:
                    sorunlar.append((ad, cevir("Kilitlendi. ") + sifresiz_kalanlar(kalan)))
                if yedek_sorunu:
                    sorunlar.append((ad, cevir("Kilitlendi, ancak yedeği alınamadı. {neden}", neden=yedek_sorunu)))
            return sorunlar, kalanlar
        self.p.ilerleme(cevir("{ad} kilitleniyor", ad=self.ad), is_, self._bitti, self._hata)

    def _bitti(self, sonuc):
        sorunlar, kalanlar = sonuc
        if sorunlar:
            tamam = len(self.hedefler) - len(kalanlar)
            tekrar = KilitlemeAkisi(self.p, kalanlar, self.ana).baslat if kalanlar else None
            self.p.sonuc(cevir("Bazı öğeler kilitlenmedi") if kalanlar else cevir("Kilitlendi, dikkat gereken bir şey var"),
                         cevir("{adet} öğe kilitlendi.", adet=tamam) if tamam else "", sorunlar, tekrar=tekrar)
        else:
            self.p.sonuc(cevir("{ad} kilitlendi", ad=self.ad), cevir("Açmak için kilitli öğeye çift tıkla."))


class _KasaAkisi:
    """Kasaların anahtarını bulur; farklı şifreyle kilitlenmiş olanlar için yeniden sorar."""

    DUGME, SURUYOR = isaret("Aç"), isaret("{ad} açılıyor")

    def __init__(self, pencere, kasalar):
        self.p, self.m, self.kalan = pencere, pencere.merkez, list(kasalar)
        self.sorunlar = []

    def baslat(self):
        def is_(_):
            for kasa in self.kalan:
                ks.kurtar(os.path.dirname(kasa))
        self.p.ilerleme(cevir("Kasa hazırlanıyor"), is_, lambda _: self._hazir(), self._hata, belirsiz=True)

    def _hazir(self):
        for kasa in list(self.kalan):
            try:
                ks.baslik_oku(kasa)
            except (OSError, KilitHatasi) as e:
                self.kalan.remove(kasa)
                neden = str(e) if isinstance(e, KilitHatasi) else cevir("Kasa bulunamadı ya da okunamıyor.")
                self.sorunlar.append((self.m.ad(kasa), neden))
        ana = self.m.oturum.al()
        if not self.kalan:
            self._bitir()
        elif ana:
            self._isle(AnahtarDeneyici(ana), sessiz=True)
        else:
            self._sor()

    def _ad(self):
        return ozet_ad([self.m.ad(k) for k in self.kalan])

    def _baslik(self):
        """(başlık, açıklama)"""
        raise NotImplementedError

    def _kasa_isle(self, kasa, acan, kilitleyen, bildir):
        raise NotImplementedError

    def _bitir(self):
        raise NotImplementedError

    def _yarim_mi(self):
        return bool(self.sorunlar)

    def _sor(self, hata=""):
        baslik, aciklama = self._baslik()
        self.p.sifre_iste(baslik, aciklama, lambda sifre: self._isle(SifreDeneyici(sifre, self.m.hesap)), cevir(self.DUGME),
                          hata, unuttum=self._unuttum)
        if self._yarim_mi():
            self.p.kapanirken = self._bitir

    def _unuttum(self):
        from .sifre import KurtarmaAkisi
        KurtarmaAkisi(self.p, lambda ana: self._isle(AnahtarDeneyici(ana)), self._sor, self.kalan).baslat()

    def _isle(self, deneyici, sessiz=False):
        kasalar = list(self.kalan)

        def is_(bildir):
            yanlis = []
            for sira, kasa in enumerate(kasalar):
                ad = self.m.ad(kasa)
                try:
                    bildir(sira / len(kasalar), ad)
                    acan, kilitleyen = deneyici.anahtarlar(kasa)
                    self._kasa_isle(kasa, acan, kilitleyen, lambda oran: bildir((sira + oran) / len(kasalar), ad))
                    self.m.oturum.koy(kilitleyen)
                except YanlisSifre:
                    yanlis.append(kasa)
                except Iptal as e:
                    self.sorunlar += [(self.m.ad(k), str(e)) for k in kasalar[sira:] + yanlis]
                    return []
                except Exception as e:
                    self.sorunlar.append((ad, hata_metni(e)))
            return yanlis
        self.p.ilerleme(cevir(self.SURUYOR, ad=self._ad()), is_, lambda yanlis: self._sonraki(yanlis, sessiz), self._hata)

    def _sonraki(self, yanlis, sessiz):
        ilk_deneme = len(yanlis) == len(self.kalan)
        self.kalan = yanlis
        if not yanlis:
            self._bitir()
        elif ilk_deneme:
            self._sor("" if sessiz else cevir(YANLIS_SIFRE))
        else:
            self._sor(cevir("Bunlar farklı bir şifreyle kilitlenmiş; o şifreyi gir."))

    def _hata(self, hata):
        self.p.sonuc(cevir("İşlem yapılamadı"), sorunlar=[(cevir("Kasa"), hata_metni(hata))])


class AcmaAkisi(_KasaAkisi):
    def __init__(self, pencere, kasalar, kalici=False):
        super().__init__(pencere, kasalar)
        self.kalici, self.acilanlar = kalici, []
        self.DUGME = isaret("Kilidi kaldır") if kalici else isaret("Aç")

    def _baslik(self):
        if self.kalici:
            return cevir("{ad}: kilidi kaldır", ad=self._ad()), cevir("İçerik geri çıkar ve şifresiz kalır.")
        return cevir("{ad} açılacak", ad=self._ad()), cevir("Şifreni gir.")

    def _yarim_mi(self):
        return bool(self.sorunlar or self.acilanlar)

    def _kasa_isle(self, kasa, acan, kilitleyen, bildir):
        hedef, saklanan = (ks.kilidi_ac(kasa, acan, bildir), None) if self.kalici else ks.gecici_ac(kasa, acan, bildir)
        self.acilanlar.append(hedef)
        self.m.kayit.acildi(kasa, hedef, self.kalici)
        if not self.kalici:
            self.m.nobetci.ekle(hedef, kilitleyen, saklanan)

    def _bitir(self):
        adlar = [os.path.basename(h) for h in self.acilanlar]
        tek = self.acilanlar[0] if len(adlar) == 1 else None
        if tek and not self.kalici:
            hedefi_goster(tek)
        devam = AcikGorunumu(self.p, self.acilanlar).goster if adlar and not self.kalici else None
        if self.sorunlar:
            self.p.sonuc(cevir("Bazı öğeler açılmadı"), cevir("{adet} öğe açıldı.", adet=len(adlar)) if adlar else "",
                         self.sorunlar, kapaninca=devam)
        elif devam:
            devam()
        elif adlar:
            self.p.sonuc(cevir("{ad} artık şifresiz", ad=ozet_ad(adlar)), cevir("İçerik eski yerinde."), acik=True,
                         gosterilen=tek)
        else:
            self.p.destroy()


class DenetimAkisi(_KasaAkisi):
    """Kasaları açmadan baştan sona okuyup sağlam olduklarını doğrular."""

    DUGME, SURUYOR = isaret("Denetle"), isaret("{ad} denetleniyor")

    def __init__(self, pencere, kasalar):
        super().__init__(pencere, kasalar)
        self.saglam = []

    def _baslik(self):
        return cevir("{ad} denetlenecek", ad=self._ad()), cevir("Kasa açılmadan baştan sona okunup doğrulanır. Şifreni gir.")

    def _kasa_isle(self, kasa, acan, _kilitleyen, bildir):
        ks.denetle(kasa, acan, bildir)
        self.saglam.append(self.m.ad(kasa))

    def _bitir(self):
        if self.sorunlar:
            self.p.sonuc(cevir("Sorunlu kasa var"), cevir("Yedeğin varsa bu kasayı ondan geri al."), self.sorunlar)
        elif self.saglam:
            self.p.sonuc(cevir("{ad} sağlam", ad=ozet_ad(self.saglam)), cevir("Kasanın tamamı okundu ve doğrulandı."))
        else:
            self.p.destroy()


class AcikGorunumu:
    """Öğeler açıkken duran görünüm. İzleme nöbetçide sürer; pencere kapansa da kilitleme çalışır."""

    def __init__(self, pencere, hedefler):
        self.p, self.m, self.hedefler = pencere, pencere.merkez, list(hedefler)

    def _ogeler(self):
        return [o for o in map(self.m.nobetci.oge, self.hedefler) if o]

    def goster(self):
        adlar = [os.path.basename(h) for h in self.hedefler]
        g = self.p._yeni_gorunum(cevir("{ad} şu an açık", ad=ozet_ad(adlar)),
                                 cevir("İşin bitince kapat ya da kilitle; şifre tekrar sorulmaz."),
                                 acik=True)
        satir = t.saydam(g, pady=(18, 0))
        self.p.metin(satir, cevir("En geç"), self.p.yazi.kucuk, t.SOLUK, side="left")
        t.secici(satir, SURELER, self.m.ayarlar.oku()["otomatik_dk"], self._sure_secildi, self.p.yazi.kucuk).pack(side="right")
        self._durum = self.p.metin(g, " ", self.p.yazi.kucuk, t.SOLUK, pady=(8, 0))
        dugmeler = [(cevir("Şimdi kilitle"), self.kilitle, "birincil"), (cevir("Kilidi kaldır"), self._birak, "yalin")]
        if len(adlar) == 1:
            dugmeler.insert(1, (cevir("Göster"), lambda: hedefi_goster(self.hedefler[0]), "ikincil"))
        self.p.dugmeler(*dugmeler)
        self.p.unbind("<Return>")
        self.p.sigdir()
        self._yenile(self.p._govde)

    def _yenile(self, govde):
        """Bu görünüm ekrandayken durumu saniyede iki kez yazar."""
        if not self.p.yasiyor_mu() or self.p._govde is not govde:
            return
        ogeler = self._ogeler()
        if not ogeler:
            self.p.destroy()
            return
        if len(ogeler) == 1:
            metin = durum_metni(ogeler[0])
        else:
            metin = cevir("{sayi} öğe açık. Her biri kapatılınca kendiliğinden kilitlenir.", sayi=len(ogeler))
        bitis = min((o.bitis for o in ogeler if o.bitis), default=None)
        if bitis and not any(o.kilitleniyor for o in ogeler):
            metin += cevir("\nEn geç {sure} sonra kilitlenir.", sure=sure_metni(bitis - time.time()))
        if metin != self._durum.cget("text"):
            self._durum.configure(text=metin)
        self.p.after(500, lambda: self._yenile(govde))

    def _sure_secildi(self, dakika):
        self.m.ayarlar.yaz("otomatik_dk", dakika)
        for oge in self._ogeler():
            self.m.nobetci.sure_ver(oge.hedef, dakika)

    def kilitle(self):
        """Öğeleri nöbetçiye kilitletir; ilerlemeyi ve sonucu bu pencerede gösterir."""
        bekleyen = [o.hedef for o in self._ogeler()]
        for oge in self._ogeler():
            oge.uyari = ""
        self.m.nobetci.kilitle(bekleyen)

        def is_(bildir):
            while True:
                ogeler = self._ogeler()
                if not any(o.kilitleniyor for o in ogeler):
                    return [(o.ad, o.uyari) for o in ogeler if o.uyari]
                bitti = len(bekleyen) - len(ogeler)
                bildir((bitti + sum(o.oran or 0 for o in ogeler)) / len(bekleyen), ogeler[0].ad)
                time.sleep(0.05)
        self.p.ilerleme(cevir("{ad} kilitleniyor", ad=ozet_ad([os.path.basename(h) for h in bekleyen])), is_, self._bitti,
                        lambda _: self.goster())

    def _bitti(self, sorunlar):
        if sorunlar:
            self.p.sonuc(cevir("Bazı öğeler kilitlenmedi"), cevir("Açık olduğu programı kapatınca kilitlenir. Başka bir sorun varsa bir dakika sonra yeniden denenecek."), sorunlar,
                         tekrar=self.kilitle, kapaninca=self.goster)
        else:
            self.p.destroy()

    def _birak(self):
        for hedef in self.hedefler:
            self.m.kilitsiz_birak(hedef)
        self.p.destroy()


def _kasalari_ayir(yollar):
    """Seçimi (kilitli kasalar, kilitlenecek öğeler) olarak ayırır."""
    kasalar, acik = [], []
    for yol in yollar:
        if os.path.isdir(yol):
            ks.kurtar(yol)
            kasalar.append(ks.kasa_yolu(yol)) if ks.durum(yol) != "acik" else acik.append(yol)
        else:
            (kasalar if yol.lower().endswith(ks.UZANTI) else acik).append(yol)
    return kasalar, acik


def _ekli_mi(kasa):
    """Klasöre kilitlendikten sonra şifresiz dosya eklenmiş mi?"""
    try:
        return os.path.basename(kasa) == ks.KASA_ADI and ks.baslik_oku(kasa).tur == TUR_KLASOR \
            and ks.durum(os.path.dirname(kasa)) == "kilitli_ekli"
    except (OSError, KilitHatasi):
        return False


def islem_penceresi(merkez, komut, yollar, ust=None):
    p = IslemPenceresi(merkez, ust)
    if komut == "denetle":
        DenetimAkisi(p, yollar).baslat()
        return p
    if komut in ("ac", "kaldir"):
        AcmaAkisi(p, yollar, kalici=komut == "kaldir").baslat()
        return p
    kasalar, acik = _kasalari_ayir(yollar)
    if acik:
        KilitlemeAkisi(p, acik).baslat()
        return p
    aciklama = cevir("Kilitlendikten sonra eklenen dosyalar şifresiz duruyor. Açıp tekrar kilitlersen onlar da kilitlenir.") \
        if any(map(_ekli_mi, kasalar)) else cevir("Geçici olarak açabilir ya da kilidi tamamen kaldırabilirsin.")
    p.secim(cevir("{ad} kilitli", ad=ozet_ad([merkez.ad(k) for k in kasalar])), aciklama,
            (cevir("Aç"), AcmaAkisi(p, kasalar).baslat, "birincil"),
            (cevir("Kilidi kaldır"), AcmaAkisi(p, kasalar, kalici=True).baslat, "ikincil"))
    return p
