"""Geçici olarak açılmış öğeleri izler; kapanınca ya da süresi dolunca kilitler."""
import os
import threading
import time
from dataclasses import dataclass, field

from . import kasa as ks, windows as win
from .dil import cevir
from .gunluk import hata_kaydet
from .hatalar import KilitHatasi, Kullanimda
from .kilitleme import Kilitleyici
from .kullanim import Kullanim, KullanimIzleyici
from .sifreleme import AnaAnahtar

KAPANMA_BEKLEMESI = {False: 5, True: 10}
KAYBOLMA_BEKLEMESI = 3
YENIDEN_DENEME = 60
TUTULURKEN_BEKLEME = {False: 1, True: 10}
KAPANIS_DENEMESI, KAPANIS_ARASI = 3, 1.0
SAYILACAK_DOSYA = 2000
_ADIM = 1.0


@dataclass
class AcikOge:
    hedef: str
    ana: AnaAnahtar = field(repr=False)
    bitis: float | None
    izleyici: KullanimIzleyici
    klasor_mu: bool
    saklanan: ks.Saklanan | None = None
    kullanim: Kullanim = Kullanim.BEKLIYOR
    kapanma: float | None = None
    yok_olma: float | None = None
    bekle: float = 0
    baslangic: float = field(default_factory=time.time)
    oran: float | None = None
    uyari: str = ""
    tutuluyor: bool = False
    istendi: bool = False
    bosalma: float | None = None

    @property
    def ad(self):
        return os.path.basename(self.hedef)

    @property
    def kilitleniyor(self):
        return self.oran is not None


def _boyut(oge):
    """Kapanış sırası için yaklaşık boyut. Çok dosyalı klasör saymakla vakit harcanmaz, en sona kalır."""
    yollar = (os.path.join(dizin, ad) for dizin, _, adlar in os.walk(oge.hedef) for ad in adlar) if oge.klasor_mu else [oge.hedef]
    toplam = 0
    for sayi, yol in enumerate(yollar, 1):
        if sayi > SAYILACAK_DOSYA:
            return float("inf")
        try:
            toplam += os.path.getsize(yol)
        except OSError:
            continue
    return toplam


class Nobetci:
    """Kendi iş parçacığında çalışır; olup biteni `bildir(olay, hedef, ayrinti)` ile haber verir.

    Olaylar: "kilitlendi" (ayrıntı: silinemeyen dosyalar), "kilitlenemedi" ve "yedeklenemedi" (ayrıntı: neden),
    "kayboldu" (ayrıntı: şifreli kopya geri kondu mu).
    """

    def __init__(self, hesap, kayit, ayarlar, bildir):
        self._kilitleyici = Kilitleyici(hesap, kayit, ayarlar)
        self._kayit, self._ayarlar, self._bildir = kayit, ayarlar, bildir
        self._ogeler, self._kilit = {}, threading.RLock()
        self._uyandir, self._izliyor = threading.Event(), False
        self._calisan = 0

    def ekle(self, hedef, ana, saklanan=None):
        dakika = self._ayarlar.oku()["otomatik_dk"]
        oge = AcikOge(hedef, ana, time.time() + dakika * 60 if dakika else None, KullanimIzleyici(hedef),
                      os.path.isdir(hedef), saklanan)
        with self._kilit:
            self._ogeler[os.path.normcase(hedef)] = oge
            if not self._izliyor:
                self._izliyor = True
                self._uyandir.clear()
                threading.Thread(target=self._calis, daemon=True).start()

    def ogeler(self):
        with self._kilit:
            return list(self._ogeler.values())

    def oge(self, hedef):
        with self._kilit:
            return self._ogeler.get(os.path.normcase(hedef))

    def birak(self, hedef):
        """İzlemeyi bırakır; öğe şifresiz kalır."""
        with self._kilit:
            self._ogeler.pop(os.path.normcase(hedef), None)

    def sure_ver(self, hedef, dakika):
        """Kalan süreyi baştan başlatır; 0 süreyi kapatır."""
        oge = self.oge(hedef)
        if oge:
            oge.bitis = time.time() + dakika * 60 if dakika else None
            oge.istendi = False

    def kilitle(self, hedefler=None):
        """Verilen (yoksa bütün) öğeleri hemen, arka planda kilitler; şu an olmuyorsa olana kadar yeniden denenir."""
        for oge in self.ogeler():
            if hedefler is None or oge.hedef in hedefler:
                oge.istendi, oge.uyari = True, ""
                self._baslat(oge)

    def bitene_kadar_kilitle(self):
        """Bütün öğeleri kilitler ve bitmesini bekler; dosyayı yeni bırakan programlar için birkaç kez dener.

        Windows süreyi keserse geride en az öğe kalsın diye küçükten büyüğe, teker teker gider.
        """
        for sira in range(KAPANIS_DENEMESI):
            if sira:
                time.sleep(KAPANIS_ARASI)
            for oge in sorted(self.ogeler(), key=_boyut):
                if self._ustlen(oge):
                    self._sarili_kilitle(oge)
            while self.mesgul_mu():
                time.sleep(0.02)
            if not self.ogeler():
                return

    def mesgul_mu(self):
        """Kilitleme ya da yedekleme sürüyor mu? Program bu sırada kapanmamalı."""
        return self._calisan > 0

    def durdur(self):
        self._uyandir.set()

    def _devam_mi(self):
        with self._kilit:
            self._izliyor = bool(self._ogeler) and not self._uyandir.is_set()
            return self._izliyor

    def _calis(self):
        while self._devam_mi():
            ayar = self._ayarlar.oku()
            for oge in self.ogeler():
                try:
                    self._bak(oge, ayar)
                except (OSError, KilitHatasi) as hata:
                    hata_kaydet(hata)
            self._uyandir.wait(_ADIM)

    def _bak(self, oge, ayar):
        if oge.kilitleniyor:
            return
        if not os.path.exists(oge.hedef):
            self._kaybolana_bak(oge)
            return
        oge.yok_olma = None
        if ayar["kapaninca_kilitle"]:
            oge.kullanim = oge.izleyici.bak()
        simdi = time.time()
        kapandi = ayar["kapaninca_kilitle"] and oge.kullanim is Kullanim.KAPANDI
        oge.kapanma = (oge.kapanma or simdi) if kapandi else None
        if simdi < oge.bekle:
            return
        zamani = (kapandi and simdi - oge.kapanma >= KAPANMA_BEKLEMESI[oge.klasor_mu]) or (oge.bitis and simdi >= oge.bitis)
        istek = oge.istendi and oge.kullanim is not Kullanim.KULLANIMDA
        if (zamani or istek) and not self._hala_tutuluyor(oge):
            self._baslat(oge)

    @staticmethod
    def _hala_tutuluyor(oge):
        """Programlar kaydederken dosyayı bir an bırakır; meşgul bulunan dosyanın bir süre boş kalması beklenir."""
        if not oge.tutuluyor or oge.klasor_mu:
            return False
        try:
            win.tutan_yoksa_gec(oge.hedef)
        except OSError:
            oge.bosalma = None
            return True
        oge.bosalma = oge.bosalma or time.time()
        return time.time() - oge.bosalma < KAPANMA_BEKLEMESI[False]

    def _kaybolana_bak(self, oge):
        """Programlar kaydederken dosyayı bir an yok edebilir; ancak yokluğu sürerse izleme bırakılır."""
        oge.yok_olma = oge.yok_olma or time.time()
        if time.time() - oge.yok_olma < KAYBOLMA_BEKLEMESI:
            return
        self.birak(oge.hedef)
        ks.kurtar(os.path.dirname(oge.hedef))
        kasa = oge.hedef + ks.UZANTI
        geri_kondu = not oge.klasor_mu and os.path.exists(kasa)
        if geri_kondu:
            self._kayit.kilitlendi(oge.hedef, kasa)
        self._bildir("kayboldu", oge.hedef, geri_kondu)

    def _ustlen(self, oge):
        """Öğeyi kilitleniyor diye işaretler; başkası zaten kilitliyorsa False döner."""
        with self._kilit:
            if oge.kilitleniyor or self.oge(oge.hedef) is not oge:
                return False
            oge.oran = 0.0
            self._calisan += 1
            return True

    def _baslat(self, oge):
        if self._ustlen(oge):
            threading.Thread(target=self._sarili_kilitle, args=(oge,), daemon=True).start()

    def _sarili_kilitle(self, oge):
        try:
            self._kilitle(oge)
        finally:
            with self._kilit:
                self._calisan -= 1

    def _kilitle(self, oge):
        try:
            kalan, yedek_sorunu = self._kilitleyici.kilitle(
                oge.hedef, oge.ana, lambda oran: setattr(oge, "oran", oran), oge.saklanan)
        except Exception as hata:
            if not isinstance(hata, KilitHatasi):
                hata_kaydet(hata)
            onceki, oge.uyari = oge.uyari, str(hata) if isinstance(hata, KilitHatasi) else cevir("Beklenmedik hata: {hata}", hata=hata)
            oge.tutuluyor, oge.bosalma = isinstance(hata, Kullanimda), None
            oge.bekle = time.time() + (TUTULURKEN_BEKLEME[oge.klasor_mu] if oge.tutuluyor else YENIDEN_DENEME)
            oge.oran = None
            if oge.uyari != onceki:
                self._bildir("kilitlenemedi", oge.hedef, oge.uyari)
            return
        self.birak(oge.hedef)
        self._bildir("kilitlendi", oge.hedef, kalan)
        if yedek_sorunu:
            self._bildir("yedeklenemedi", oge.hedef, yedek_sorunu)
