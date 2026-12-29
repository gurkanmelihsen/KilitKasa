import os
import subprocess
import sys
import time
from unittest import mock

from kilitkasa import kasa, nobetci as nb, yedek
from kilitkasa.depo import Ayarlar, KasaKaydi
from kilitkasa.hatalar import KilitHatasi
from kilitkasa.hesap import Hesap, SifreDeneyici
from kilitkasa.kullanim import Kullanim
from kilitkasa.nobetci import Nobetci

from .ortak import SIFRE, GeciciOrtam, icerik, yaz

YENI = "bambaska-bir-cumle"


class NobetciTestleri(GeciciOrtam):
    def setUp(self):
        super().setUp()
        self.kullanim = Kullanim.BEKLIYOR
        for yama in (mock.patch.object(nb, "_ADIM", 0.02), mock.patch.dict(nb.KAPANMA_BEKLEMESI, {False: 0.1, True: 0.1}),
                     mock.patch.object(nb.KullanimIzleyici, "bak", lambda _: self.kullanim)):
            yama.start()
            self.addCleanup(yama.stop)
        self.hesap, self.kayit, self.ayarlar, self.olaylar = Hesap(), KasaKaydi(), Ayarlar(), []
        self.ana = self.hesap.olustur(SIFRE)
        self.nobetci = Nobetci(self.hesap, self.kayit, self.ayarlar, lambda *olay: self.olaylar.append(olay))
        self.addCleanup(self.nobetci.durdur)
        self.x = os.path.join(self.tmp, "x")
        yaz(os.path.join(self.x, "a.txt"))
        self.kayit.acildi("yok", self.x, kalici=False)

    def bekle(self, kosul, sure=5):
        bitis = time.monotonic() + sure
        while not kosul():
            self.assertLess(time.monotonic(), bitis, self.olaylar)
            time.sleep(0.01)

    def olay_bekle(self, ad):
        self.bekle(lambda: any(o[0] == ad for o in self.olaylar))
        return next(o for o in self.olaylar if o[0] == ad)

    def test_kapaninca_kilitler(self):
        self.nobetci.ekle(self.x, self.ana)
        self.kullanim = Kullanim.KULLANIMDA
        time.sleep(0.3)
        self.assertEqual(kasa.durum(self.x), "acik")
        self.kullanim = Kullanim.BELIRSIZ
        time.sleep(0.3)
        self.assertEqual(kasa.durum(self.x), "acik")
        self.kullanim = Kullanim.KAPANDI
        self.assertEqual(self.olay_bekle("kilitlendi"), ("kilitlendi", self.x, []))
        self.assertEqual(kasa.durum(self.x), "kilitli")
        self.assertEqual(self.kayit.mevcut(), ([self.kasasi(self.x)], []))
        self.assertEqual(self.nobetci.ogeler(), [])

    def test_kapaninca_kilitleme_kapatilabilir(self):
        self.ayarlar.yaz("kapaninca_kilitle", False)
        self.kullanim = Kullanim.KAPANDI
        self.nobetci.ekle(self.x, self.ana)
        time.sleep(0.4)
        self.assertEqual(kasa.durum(self.x), "acik")

    def test_kisa_kapanma_kilitlemez(self):
        with mock.patch.dict(nb.KAPANMA_BEKLEMESI, {True: 0.6}):
            self.nobetci.ekle(self.x, self.ana)
            self.kullanim = Kullanim.KAPANDI
            time.sleep(0.2)
            self.kullanim = Kullanim.KULLANIMDA
            time.sleep(0.7)
        self.assertEqual(kasa.durum(self.x), "acik")

    def test_suresi_dolunca_kilitler_ve_mesgulse_yeniden_dener(self):
        with mock.patch.dict(nb.TUTULURKEN_BEKLEME, {True: 0.2}):
            with open(os.path.join(self.x, "a.txt"), "rb"):
                self.nobetci.ekle(self.x, self.ana)
                self.nobetci.oge(self.x).bitis = time.time() - 1
                self.assertIn("açık", self.olay_bekle("kilitlenemedi")[2])
                self.assertEqual(kasa.durum(self.x), "acik")
            self.olay_bekle("kilitlendi")
        self.assertEqual(kasa.durum(self.x), "kilitli")

    def _mesgul_dosya(self):
        y = yaz(os.path.join(self.tmp, "b.txt"))
        self.kayit.acildi("yok", y, kalici=False)
        f = open(y, "rb")
        self.addCleanup(f.close)
        self.nobetci.ekle(y, self.ana)
        self.nobetci.kilitle([y])
        self.assertIn("açık", self.olay_bekle("kilitlenemedi")[2])
        return y, f

    def test_elle_istenen_mesgul_dosya_bosalinca_kilitlenir(self):
        y, f = self._mesgul_dosya()
        time.sleep(0.3)
        self.assertTrue(os.path.exists(y))
        f.close()
        self.olay_bekle("kilitlendi")
        self.assertTrue(os.path.exists(y + kasa.UZANTI))

    def test_kaydederken_bir_an_birakilan_dosya_kilitlenmez(self):
        with mock.patch.dict(nb.KAPANMA_BEKLEMESI, {False: 0.6}):
            y, f = self._mesgul_dosya()
            f.close()
            time.sleep(0.2)
            with open(y, "rb"):
                time.sleep(0.6)
                self.assertTrue(os.path.exists(y))
                self.assertFalse(self.nobetci.oge(y).kilitleniyor)
            self.olay_bekle("kilitlendi")

    def test_sure_uzatilinca_bekleyen_istek_dusur(self):
        y, f = self._mesgul_dosya()
        self.nobetci.sure_ver(y, 30)
        f.close()
        time.sleep(0.5)
        self.assertTrue(os.path.exists(y))

    def test_kapanista_dosyayi_birakan_program_beklenir(self):
        y = yaz(os.path.join(self.tmp, "b.txt"))
        self.kayit.acildi("yok", y, kalici=False)
        for hedef in (self.x, y):
            self.nobetci.ekle(hedef, self.ana)
        f = open(y, "rb")
        self.addCleanup(f.close)
        with mock.patch.object(nb, "KAPANIS_ARASI", 0.01), mock.patch.object(nb, "KAPANIS_DENEMESI", 1):
            self.nobetci.bitene_kadar_kilitle()
        self.assertEqual([oge.hedef for oge in self.nobetci.ogeler()], [y])
        self.assertEqual(self.kayit.mevcut(), ([self.kasasi(self.x)], [y]))
        with mock.patch.object(nb.time, "sleep", side_effect=lambda sn: f.close() if sn == nb.KAPANIS_ARASI else None):
            self.nobetci.bitene_kadar_kilitle()
        self.assertEqual((self.nobetci.ogeler(), self.nobetci.mesgul_mu()), ([], False))
        self.assertTrue(os.path.exists(y + kasa.UZANTI))

    def test_kapanista_kucukten_buyuge_kilitlenir(self):
        """Windows süreyi büyük öğede keserse aynı klasördeki küçükler çoktan kilitlenmiş olmalı."""
        buyuk, kucuk = (yaz(os.path.join(self.tmp, ad), bytes(boy)) for ad, boy in (("buyuk.bin", 900_000), ("kucuk.txt", 3)))
        kalabalik = os.path.join(self.tmp, "kalabalik")
        for ad in ("1", "2", "3"):
            yaz(os.path.join(kalabalik, ad), b"")
        yaz(os.path.join(self.x, "b.bin"), bytes(5000))
        for hedef in (kalabalik, buyuk, self.x, kucuk):
            self.nobetci.ekle(hedef, self.ana)
        with mock.patch.object(nb, "SAYILACAK_DOSYA", 2):
            self.nobetci.bitene_kadar_kilitle()
        self.assertEqual([hedef for olay, hedef, _ in self.olaylar if olay == "kilitlendi"], [kucuk, self.x, buyuk, kalabalik])

    def test_kapanista_kesilince_kucukler_kilitli_kalir(self):
        buyuk, kucuk = (yaz(os.path.join(self.tmp, ad), bytes(boy)) for ad, boy in (("buyuk.bin", 900_000), ("kucuk.txt", 3)))
        for hedef in (buyuk, kucuk):
            self.kayit.acildi("yok", hedef, kalici=False)
            self.nobetci.ekle(hedef, self.ana)
        asil = kasa.kilitle

        def kes(hedef, *digerleri):
            if hedef == buyuk:
                raise SystemExit
            return asil(hedef, *digerleri)
        with mock.patch.object(kasa, "kilitle", side_effect=kes), self.assertRaises(SystemExit):
            self.nobetci.bitene_kadar_kilitle()
        self.assertEqual(self.kayit.mevcut(), ([kucuk + kasa.UZANTI], [self.x, buyuk]))

    def test_bir_ogedeki_hata_izlemeyi_durdurmaz(self):
        y = os.path.join(self.tmp, "yok.txt")
        self.nobetci.ekle(y, self.ana)
        with mock.patch.object(nb, "KAYBOLMA_BEKLEMESI", 0), mock.patch.object(kasa, "kurtar", side_effect=KilitHatasi("bozuk")):
            self.bekle(lambda: not self.nobetci.oge(y))
            self.nobetci.ekle(self.x, self.ana)
            self.kullanim = Kullanim.KAPANDI
            self.olay_bekle("kilitlendi")

    def test_oge_acikken_degisen_sifre_kullanilir(self):
        self.nobetci.ekle(self.x, self.ana)
        self.hesap.sifre_degistir(self.ana, YENI)
        self.nobetci.kilitle()
        self.olay_bekle("kilitlendi")
        self.assertTrue(SifreDeneyici(YENI).anahtarlar(self.kasasi(self.x)))
        self.assertEqual(kasa.baslik_oku(self.kasasi(self.x)).yuvalar, self.hesap.yuvalar())

    def test_birakilan_ve_silinen_oge(self):
        self.nobetci.ekle(self.x, self.ana)
        self.nobetci.birak(self.x)
        self.kullanim = Kullanim.KAPANDI
        time.sleep(0.3)
        self.assertEqual(kasa.durum(self.x), "acik")
        self.kullanim = Kullanim.BEKLIYOR
        dosya = yaz(os.path.join(self.tmp, "b.txt"))
        self.nobetci.ekle(dosya, self.ana)
        with mock.patch.object(nb, "KAYBOLMA_BEKLEMESI", 0.3):
            os.rename(dosya, dosya + ".tmp")
            time.sleep(0.1)
            os.rename(dosya + ".tmp", dosya)
            time.sleep(0.4)
            self.assertEqual(self.olaylar, [])
            os.remove(dosya)
            self.assertEqual(self.olay_bekle("kayboldu"), ("kayboldu", dosya, False))

    def test_tasinan_dosyanin_sifreli_kopyasi_geri_konur(self):
        dosya = yaz(os.path.join(self.tmp, "b.txt"))
        kasa.kilitle(dosya, self.ana)
        hedef, saklanan = kasa.gecici_ac(dosya + kasa.UZANTI, self.ana)
        with mock.patch.object(nb, "KAYBOLMA_BEKLEMESI", 0):
            self.nobetci.ekle(hedef, self.ana, saklanan)
            os.remove(dosya)
            self.assertEqual(self.olay_bekle("kayboldu"), ("kayboldu", dosya, True))
        self.assertEqual(self.kayit.mevcut()[0], [dosya + kasa.UZANTI])

    def test_yedek(self):
        klasor = os.path.join(self.tmp, "yedekler")
        self.ayarlar.yaz("yedek_klasoru", klasor)
        for tur in range(3):
            self.olaylar.clear()
            self.nobetci.ekle(self.x, self.ana)
            self.nobetci.kilitle([self.x])
            self.olay_bekle("kilitlendi")
            self.bekle(lambda: len(os.listdir(klasor) if os.path.isdir(klasor) else []) == min(tur + 1, 2))
            self.bekle(lambda: not [ad for ad in os.listdir(klasor) if ad.endswith(".yeni")])
            if tur < 2:
                kasa.kilidi_ac(self.kasasi(self.x), self.ana)
        yol = yedek.yedek_yolu(self.kasasi(self.x), klasor)
        kasa.denetle(yol, self.ana)
        self.assertEqual(kasa.kilidi_ac(yol, self.ana), os.path.dirname(yol))
        self.assertEqual(icerik(klasor)["a.txt"], b"veri")
        self.ayarlar.yaz("yedek_klasoru", os.path.join(self.x, kasa.KASA_ADI, "olmaz"))
        self.assertIn("yazılamadı", yedek.yedekle(self.kasasi(self.x), self.ayarlar))


    def test_ad_gizleme(self):
        self.ayarlar.yaz("ad_gizle", True)
        klasor = os.path.join(self.tmp, "yedekler")
        self.ayarlar.yaz("yedek_klasoru", klasor)
        dosya = yaz(os.path.join(self.tmp, "ayri", "maaş bordrosu.pdf"), b"maas")
        adlar = set()
        for _ in range(2):
            self.olaylar.clear()
            self.nobetci.ekle(dosya, self.ana)
            self.nobetci.kilitle([dosya])
            self.olay_bekle("kilitlendi")
            (ad,) = os.listdir(os.path.dirname(dosya))
            adlar.add(ad)
            gizli = os.path.join(os.path.dirname(dosya), ad)
            self.assertRegex(ad, r"^kilitli-[0-9a-f]{8}\.kilit$")
            self.assertEqual((self.kayit.mevcut()[0], self.kayit.gercek_ad(gizli)), ([gizli], "maaş bordrosu.pdf"))
            hedef, _ = kasa.gecici_ac(gizli, self.ana)
            self.kayit.acildi(gizli, hedef, kalici=False)
            self.assertEqual((hedef, self.kayit.gercek_ad(gizli)), (dosya, None))
        self.assertEqual(len(adlar), 1)
        self.assertFalse([ad for ad in os.listdir(klasor) if "maaş" in ad])
        self.assertEqual(len(os.listdir(klasor)), 2)


class TekKopyaTestleri(GeciciOrtam):
    KOD = """
import sys, time
from kilitkasa.tek_kopya import TekKopya
gelen = []
kopya = TekKopya()
if kopya.ilet_ya_da_ustlen({"komut": "ac", "yollar": [sys.argv[1]]}, lambda k, y: gelen.append(y[0])):
    bitis = time.monotonic() + 8
    while len(gelen) < 5 and time.monotonic() < bitis: time.sleep(.01)
    print("ANA|" + sys.argv[1] + "|" + "|".join(gelen))
    assert kopya.birak(lambda: True)
"""

    def test_ayni_anda_baslayanlardan_biri_ana_olur(self):
        surecler = [subprocess.Popen([sys.executable, "-B", "-X", "utf8", "-c", self.KOD, f"yol ğ{i}"], encoding="utf-8",
                                     stdout=subprocess.PIPE) for i in range(6)]
        ciktilar = [c for c in (s.communicate(timeout=30)[0].strip() for s in surecler) if c]
        self.assertEqual(len(ciktilar), 1)
        self.assertEqual(sorted(ciktilar[0].split("|")[1:]), [f"yol ğ{i}" for i in range(6)])
