import hashlib
import io
import os
import shutil
import tarfile
import unittest
from unittest import mock

from kilitkasa import kasa, windows as win
from kilitkasa.hatalar import Degisti, Iptal, KilitHatasi, Kullanimda, YanlisSifre
from kilitkasa.sifreleme import BASLIK_BOY, ETIKET, PARCA, TUR_DOSYA, AnaAnahtar, Baslik, SifreliYazici, parcalari_coz

from .ortak import SIFRE, GeciciOrtam, agac, icerik, oku, ornek, tarih_ver, yaz


def kullanici_icerigi(kok):
    """Kenarda duran şifreli kopya dışındaki her şey; başka bir geçici artık kalırsa görünür."""
    return {ad: v for ad, v in icerik(kok).items() if not ad.startswith(".kilit-sakla-")}


class Coktu(BaseException):
    """Sürecin ansızın sonlanmasını taklit eder."""


class KlasorTestleri(GeciciOrtam):
    def test_gidis_donus_tarih_ve_ozellikler(self):
        x = self.ornek_klasor()
        once, kok = agac(x), win.bilgi_al(os.stat(x))
        self.assertEqual(kasa.kilitle(x, self.k), [])
        self.assertEqual(sorted(os.listdir(x)), sorted([kasa.KASA_ADI, "desktop.ini"]))
        self.assertEqual(kasa.durum(x), "kilitli")
        ham = oku(self.kasasi(x))
        self.assertNotIn(b"gizli not", ham)
        self.assertNotIn("görüntü".encode(), ham)
        self.assertEqual(kasa.kilidi_ac(self.kasasi(x), self.k), x)
        self.assertEqual(agac(x), once)
        sonra = win.bilgi_al(os.stat(x))
        self.assertEqual((sonra[0], sonra[2], sonra[3]), (kok[0], kok[2], kok[3]))

    def test_yanlis_sifre_hicbir_seyi_degistirmez(self):
        x = self.ornek_klasor()
        kasa.kilitle(x, self.k)
        once = icerik(x)
        with self.assertRaises(YanlisSifre):
            kasa.kilidi_ac(self.kasasi(x), AnaAnahtar.uret(SIFRE))
        self.assertEqual(icerik(x), once)

    def test_bozuk_ve_kesik_kasa_acilmaz(self):
        x = self.ornek_klasor()
        kasa.kilitle(x, self.k)
        saglam = oku(self.kasasi(x))
        bozuk = bytearray(saglam)
        bozuk[BASLIK_BOY + 4 + PARCA + 100] ^= 1
        for ad, veri in (("bozuk", bytes(bozuk)), ("kesik", saglam[:BASLIK_BOY + 4 + PARCA + 16])):
            with self.subTest(ad), self.assertRaises(KilitHatasi):
                yaz(self.kasasi(x), veri)
                kasa.kilidi_ac(self.kasasi(x), self.k)
            self.assertEqual(sorted(os.listdir(x)), sorted([kasa.KASA_ADI, "desktop.ini"]))

    def test_acik_dosya_varken_kilitlemez(self):
        x = self.ornek_klasor()
        once = agac(x)
        with open(os.path.join(x, "alt klasör", "not ğüşıöç.txt"), "rb"), self.assertRaises(Kullanimda):
            kasa.kilitle(x, self.k)
        self.assertEqual(agac(x), once)

    def test_sonradan_eklenen_dosya_ezilmez(self):
        x = self.ornek_klasor()
        kasa.kilitle(x, self.k)
        yaz(os.path.join(x, "görüntü 1.png"), b"yeni")
        self.assertEqual(kasa.durum(x), "kilitli_ekli")
        kasa.kilidi_ac(self.kasasi(x), self.k)
        self.assertEqual(oku(os.path.join(x, "görüntü 1.png")), b"yeni")
        self.assertIn("görüntü 1 (2).png", os.listdir(x))

    def test_kullanicinin_desktop_ini_dosyasi_korunur(self):
        x = os.path.join(self.tmp, "bos")
        yaz(os.path.join(x, "desktop.ini"), b"[.ShellClassInfo]")
        kasa.kilitle(x, self.k)
        self.assertTrue(kasa.KlasorSimgesi(x).bizim_mi())
        kasa.kilidi_ac(self.kasasi(x), self.k)
        self.assertEqual(icerik(x), {"desktop.ini": b"[.ShellClassInfo]"})

    def test_gecici_ada_benzeyen_kullanici_dosyasi_da_kilitlenir(self):
        x = os.path.join(self.tmp, "x")
        yaz(os.path.join(x, ".kilit-notlarim.txt"))
        kasa.kilitle(x, self.k)
        self.assertNotIn(".kilit-notlarim.txt", os.listdir(x))

    def test_260_karakterden_uzun_yol(self):
        x = os.path.join(self.tmp, "x")
        uzun = os.path.join(x, "k" * 120, "m" * 120, "dosya.txt")
        yaz(uzun, b"uzun")
        self.assertGreater(len(uzun), 260)
        kasa.kilitle(x, self.k)
        kasa.kilidi_ac(self.kasasi(x), self.k)
        self.assertEqual(oku(uzun), b"uzun")


class KilitlerkenDegisme(GeciciOrtam):
    def _degistirerek_kilitle(self, degisiklik):
        x = self.ornek_klasor()
        yapildi = []

        def ilerleme(oran):
            if oran > 0.5 and not yapildi:
                yapildi.append(degisiklik(x))
        with self.assertRaises(Degisti):
            kasa.kilitle(x, self.k, ilerleme)
        self.assertTrue(yapildi)
        self.assertFalse(os.path.exists(self.kasasi(x)))
        self.assertFalse([ad for ad in os.listdir(x) if ad.startswith(".kilit-")])
        return x

    def test_alt_klasore_eklenen_dosya_kaybolmaz(self):
        x = self._degistirerek_kilitle(lambda x: yaz(os.path.join(x, "alt klasör", "yeni.png"), b"yeni"))
        self.assertEqual(oku(os.path.join(x, "alt klasör", "yeni.png")), b"yeni")

    def test_yeniden_kaydedilen_dosya_kaybolmaz(self):
        x = self._degistirerek_kilitle(lambda x: yaz(os.path.join(x, "alt klasör", "not ğüşıöç.txt"), b"SON HALI"))
        self.assertEqual(oku(os.path.join(x, "alt klasör", "not ğüşıöç.txt")), b"SON HALI")

    def test_iptal(self):
        x = self.ornek_klasor()
        once = agac(x)
        with self.assertRaises(Iptal):
            kasa.kilitle(x, self.k, mock.Mock(side_effect=Iptal))
        self.assertEqual(agac(x), once)
        kasa.kilitle(x, self.k)
        with self.assertRaises(Iptal):
            kasa.kilidi_ac(self.kasasi(x), self.k, mock.Mock(side_effect=Iptal))
        self.assertEqual(kasa.durum(x), "kilitli")

    def test_mesgul_dosya_icerik_sifrelenmeden_anlasilir(self):
        x = self.ornek_klasor()
        once = agac(x)
        with open(os.path.join(x, "alt klasör", "not ğüşıöç.txt"), "rb"), mock.patch.object(win.time, "sleep"), \
                mock.patch.object(kasa.Kilitleme, "_yaz") as yaz_, self.assertRaises(Kullanimda):
            kasa.kilitle(x, self.k)
        yaz_.assert_not_called()
        self.assertEqual(agac(x), once)

    def test_kasa_yerine_konamazsa_geri_alinir(self):
        x = self.ornek_klasor()
        once, gercek = agac(x), os.rename

        def tasi(eski, yeni):
            if yeni.endswith(kasa.KASA_ADI):
                raise PermissionError(13, "mesgul", None, 32)
            gercek(eski, yeni)
        with mock.patch.object(kasa.os, "rename", tasi), mock.patch.object(win.time, "sleep"), \
                self.assertRaises(Kullanimda):
            kasa.kilitle(x, self.k)
        self.assertEqual(agac(x), once)

    def test_yer_yoksa_baslamaz(self):
        x = self.ornek_klasor()
        with mock.patch.object(kasa.shutil, "disk_usage", return_value=mock.Mock(free=1000)), \
                self.assertRaisesRegex(KilitHatasi, "boş yer"):
            kasa.kilitle(x, self.k)


class KesintiTestleri(GeciciOrtam):
    """Taşıma ve silme adımlarının her birinde süreç ölürse içerik eksiksiz kalmalı."""

    def _kesintiyle(self, islem, sira):
        sayac = iter(range(1000))

        def kes(gercek):
            def sarili(*a, **k):
                if next(sayac) == sira:
                    raise Coktu
                return gercek(*a, **k)
            return sarili
        yamalar = [mock.patch.object(kasa.os, ad, kes(getattr(os, ad))) for ad in ("rename", "replace", "remove")]
        # Ölen süreç arkasını toplayamaz: temizlik ve geri alma adımları da çalışmamalı.
        yamalar += [mock.patch.object(kasa.Kilitleme, "_geri_al", lambda *a: None)]
        gercek_sil = win.sil
        coktu = []

        def sil(yol):
            import sys
            return [] if isinstance(sys.exc_info()[1], Coktu) else gercek_sil(yol)
        yamalar.append(mock.patch.object(win, "sil", sil))
        for y in yamalar:
            y.start()
        try:
            islem()
        except Coktu:
            coktu.append(True)
        finally:
            for y in yamalar:
                y.stop()
        return bool(coktu)

    def _hepsini_dene(self, hazirla, islem, kontrol):
        kesilen = 0
        for sira in range(60):
            with self.subTest(sira=sira):
                yol = hazirla(sira)
                if not self._kesintiyle(lambda: islem(yol), sira):
                    self.assertGreater(kesilen, 2)
                    return
                kesilen += 1
                kontrol(yol)
        self.fail("işlem hiç tamamlanmadı")

    def _klasor(self, sira):
        x = os.path.join(self.tmp, f"k{sira}")
        for ad in ("a.txt", "b.txt", "alt/c.txt"):
            yaz(os.path.join(x, *ad.split("/")), ad.encode())
        return x

    BEKLENEN = {"a.txt": b"a.txt", "b.txt": b"b.txt", "alt": None, os.path.join("alt", "c.txt"): b"alt/c.txt"}

    def _tam_mi(self, x):
        kasa.kurtar(x)
        if kasa.durum(x) != "acik":
            self.assertEqual(kasa.durum(x), "kilitli")
            kasa.kilidi_ac(self.kasasi(x), self.k)
        self.assertEqual(kullanici_icerigi(x), self.BEKLENEN)

    def test_kilitleme_kesilirse(self):
        self._hepsini_dene(self._klasor, lambda x: kasa.kilitle(x, self.k), self._tam_mi)

    def test_acma_kesilirse(self):
        def hazirla(sira):
            x = self._klasor(sira)
            kasa.kilitle(x, self.k)
            return x
        self._hepsini_dene(hazirla, lambda x: kasa.kilidi_ac(self.kasasi(x), self.k), self._tam_mi)

    def test_kurtarma_ayni_adli_yeni_dosyayi_ve_orijinali_korur(self):
        x = os.path.join(self.tmp, "x")
        yaz(os.path.join(x, ".kilit-sil-0a1b2c3d", "rapor.txt"), b"ORIJINAL")
        yaz(os.path.join(x, "rapor.txt"), b"sonradan")
        kasa.kurtar(x)
        self.assertEqual(icerik(x), {"rapor.txt": b"sonradan", "rapor (2).txt": b"ORIJINAL"})

    def test_kasasi_kaybolmus_yarim_acma_silinmez(self):
        x = os.path.join(self.tmp, "x")
        yaz(os.path.join(x, ".kilit-ac-0a1b2c3d", "icerik", "a.txt"), b"tek kopya")
        kasa.kurtar(x)
        self.assertEqual(oku(os.path.join(x, "KilitKasa kurtarılan", "icerik", "a.txt")), b"tek kopya")


    def _ac_ve_degistir(self, sira, degisiklik):
        x = self._klasor(sira)
        kasa.kilitle(x, self.k)
        self.saklanan = kasa.gecici_ac(self.kasasi(x), self.k)[1]
        degisiklik(x)
        return x

    def test_hizli_kilitleme_kesilirse(self):
        self._hepsini_dene(lambda sira: self._ac_ve_degistir(sira, lambda x: None),
                           lambda x: kasa.kilitle(x, self.k, saklanan=self.saklanan), self._tam_mi)

    def test_degisen_icerigin_kilitlenmesi_kesilirse(self):
        def kontrol(x):
            kasa.kurtar(x)
            if kasa.durum(x) != "acik":
                kasa.kilidi_ac(self.kasasi(x), self.k)
            self.assertEqual(kullanici_icerigi(x), {**self.BEKLENEN, "a.txt": b"YENI"})
        self._hepsini_dene(lambda sira: self._ac_ve_degistir(sira, lambda x: yaz(os.path.join(x, "a.txt"), b"YENI")),
                           lambda x: kasa.kilitle(x, self.k, saklanan=self.saklanan), kontrol)

    def test_gecici_acma_kesilirse(self):
        def hazirla(sira):
            x = self._klasor(sira)
            kasa.kilitle(x, self.k)
            return x
        self._hepsini_dene(hazirla, lambda x: kasa.gecici_ac(self.kasasi(x), self.k), self._tam_mi)

    def test_tek_dosyanin_gecici_acilmasi_kesilirse(self):
        def hazirla(sira):
            dosya = yaz(os.path.join(self.tmp, f"d{sira}", "a.txt"), b"icerik")
            kasa.kilitle(dosya, self.k)
            return dosya + kasa.UZANTI

        def kontrol(kasa_yolu):
            dizin, dosya = os.path.split(kasa_yolu.removesuffix(kasa.UZANTI))
            for _ in range(2):
                kasa.kurtar(dizin)
                self.assertIn(set(kullanici_icerigi(dizin)), ({"a.txt"}, {"a.txt.kilit"}))
            if not os.path.exists(kasa_yolu):
                self.assertEqual(oku(os.path.join(dizin, dosya)), b"icerik")
                os.remove(os.path.join(dizin, dosya))
                kasa.kurtar(dizin)
            self.assertEqual(oku(kasa.kilidi_ac(kasa_yolu, self.k)), b"icerik")
        self._hepsini_dene(hazirla, lambda yol: kasa.gecici_ac(yol, self.k), kontrol)


class SifreliAkisTestleri(GeciciOrtam):
    def yazilan(self, veri, adim):
        """(yazılan kasa, döndürülen özet)"""
        f = io.BytesIO()
        with SifreliYazici(f, self.k, Baslik.yeni(TUR_DOSYA, self.k)) as yazici:
            for i in range(0, len(veri), adim):
                yazici.write(veri[i:i + adim])
            self.assertEqual(yazici.tell(), len(veri))
            ozet = yazici.bitir()
        return f.getvalue(), ozet

    def test_parca_sinirlari_ve_ozet_yazma_boyundan_etkilenmez(self):
        kaynak = os.urandom(2 * PARCA + 1)
        for boy, parcalar in ((0, [0]), (PARCA - 1, [PARCA - 1]), (PARCA, [PARCA]), (PARCA + 1, [PARCA, 1]),
                              (2 * PARCA, [PARCA] * 2), (2 * PARCA + 1, [PARCA, PARCA, 1])):
            for adim in (4096 + 7, PARCA, 3 * PARCA):
                with self.subTest(boy=boy, adim=adim):
                    ham, ozet = self.yazilan(kaynak[:boy], adim)
                    self.assertEqual(len(ham), BASLIK_BOY + sum(4 + n + ETIKET for n in parcalar))
                    f = io.BytesIO(ham)
                    cozulen = list(parcalari_coz(f, self.k, Baslik.oku(f)))
                    self.assertEqual([len(p) for p in cozulen], parcalar)
                    self.assertEqual(b"".join(cozulen), kaynak[:boy])
                    self.assertEqual(ozet, hashlib.sha256(kaynak[:boy]).digest())

    def test_diskteki_icerik_farkliysa_orijinal_silinmez(self):
        y = yaz(os.path.join(self.tmp, "a.bin"), os.urandom(3 * PARCA))
        once = oku(y)

        def farkli_ozet(yazici):
            asil_bitir(yazici)
            return hashlib.sha256(b"baska").digest()
        asil_bitir = SifreliYazici.bitir
        with mock.patch.object(SifreliYazici, "bitir", farkli_ozet), self.assertRaisesRegex(KilitHatasi, "doğrulanamadı"):
            kasa.kilitle(y, self.k)
        self.assertEqual((os.listdir(self.tmp), oku(y)), (["a.bin"], once))

    def test_diskte_bozulan_kasa_yerine_konmaz(self):
        y = yaz(os.path.join(self.tmp, "a.bin"), os.urandom(3 * PARCA))
        once, asil = oku(y), kasa._diske_indir

        def bozarak(f):
            asil(f)
            with open(f.name, "r+b") as g:
                g.seek(BASLIK_BOY + 2 * PARCA)
                g.write(b"bozuk")
        with mock.patch.object(kasa, "_diske_indir", bozarak), self.assertRaises(KilitHatasi):
            kasa.kilitle(y, self.k)
        self.assertEqual((os.listdir(self.tmp), oku(y)), (["a.bin"], once))


class SaklananKopyaTestleri(GeciciOrtam):
    """Geçici açılan kasanın kenarda duran kopyası ve hızlı yeniden kilitleme."""

    def setUp(self):
        super().setUp()
        self.x = self.ornek_klasor()
        self.once = agac(self.x)
        kasa.kilitle(self.x, self.k)
        self.kasa = self.kasasi(self.x)
        self.hedef, self.saklanan = kasa.gecici_ac(self.kasa, self.k)
        self.sifreleme = mock.patch.object(kasa, "SifreliYazici", side_effect=kasa.SifreliYazici)
        self.sayac = self.sifreleme.start()
        self.addCleanup(self.sifreleme.stop)

    def sakli_adlar(self, dizin=None):
        return [ad for ad in os.listdir(dizin or self.x) if ad.startswith(".kilit-")]

    def kilitle(self, anahtar=None):
        kasa.kilitle(self.x, anahtar or self.k, saklanan=self.saklanan)
        self.assertEqual(sorted(os.listdir(self.x)), sorted([kasa.KASA_ADI, "desktop.ini"]))

    def test_degismeyen_icerik_yeniden_sifrelenmez(self):
        self.assertEqual((self.hedef, kasa.durum(self.x), len(self.sakli_adlar())), (self.x, "acik", 1))
        for yol in (os.path.join(self.x, "görüntü 1.png"), os.path.join(self.x, "gizli.txt")):
            oku(yol)
        self.kilitle()
        self.assertEqual(self.sayac.call_count, 0)
        self.assertEqual(kasa.durum(self.x), "kilitli")
        kasa.kilidi_ac(self.kasa, self.k)
        self.assertEqual(agac(self.x), self.once)
        self.assertEqual(self.sakli_adlar(), [])

    def test_her_tur_degisiklik_yeniden_sifreletir(self):
        gizlice = os.path.join(self.x, "gizli.txt")

        def tarihi_geri_alarak():
            bilgi = win.bilgi_al(os.stat(gizlice))
            win.ozellik_yaz(gizlice, win.NORMAL)
            yaz(gizlice, b"VERI")
            win.bilgi_uygula(gizlice, bilgi)
        for degisiklik in (tarihi_geri_alarak, lambda: yaz(os.path.join(self.x, "yeni.txt"), b"yeni"),
                           lambda: os.remove(os.path.join(self.x, "alt klasör", "not ğüşıöç.txt")),
                           lambda: os.rename(os.path.join(self.x, "yeni.txt"), os.path.join(self.x, "adı değişti.txt")),
                           lambda: os.mkdir(os.path.join(self.x, "alt klasör", "boş 2"))):
            degisiklik()
            beklenen = kullanici_icerigi(self.x)
            self.sayac.reset_mock()
            self.kilitle()
            self.assertEqual(self.sayac.call_count, 1)
            self.saklanan = kasa.gecici_ac(self.kasa, self.k)[1]
            self.assertEqual(kullanici_icerigi(self.x), beklenen)

    def test_guncel_sifreyle_kapanir(self):
        yeni = self.k.sifre_degistir("yepyeni-sifre")
        self.kilitle(yeni)
        self.assertEqual((self.sayac.call_count, kasa.baslik_oku(self.kasa).yuvalar), (0, yeni.yuvalar))

    def test_baska_ana_anahtarla_yeniden_sifrelenir(self):
        baska = AnaAnahtar.uret(SIFRE)
        self.kilitle(baska)
        self.assertEqual(self.sayac.call_count, 1)
        kasa.denetle(self.kasa, baska)

    def test_bozulmus_kopya_kullanilmaz(self):
        ham = bytearray(oku(self.saklanan.yol))
        ham[-1] ^= 1
        win.ozellik_yaz(self.saklanan.yol, win.NORMAL)
        yaz(self.saklanan.yol, bytes(ham))
        self.kilitle()
        self.assertEqual(self.sayac.call_count, 1)
        kasa.denetle(self.kasa, self.k)

    def test_yer_darsa_eski_kopyadan_vazgecer(self):
        yaz(os.path.join(self.x, "yeni.txt"))
        gercek = shutil.disk_usage(self.tmp)
        with mock.patch.object(kasa.shutil, "disk_usage",
                               lambda _: mock.Mock(free=1000) if self.sakli_adlar() == [os.path.basename(self.saklanan.yol)]
                               else gercek):
            self.kilitle()

    def test_kilitsiz_birakinca_kopya_silinir(self):
        kasa.saklananlari_sil(self.x)
        self.assertEqual(agac(self.x), self.once)

    def test_icini_bosaltan_kullaniciya_eski_icerik_donmez(self):
        for ad in os.listdir(self.x):
            if not ad.startswith(".kilit-"):
                win.sil(os.path.join(self.x, ad))
        self.kilitle()
        kasa.kilidi_ac(self.kasa, self.k)
        self.assertEqual(os.listdir(self.x), [])

    def test_tasinan_dosyanin_kasasi_geri_konur(self):
        dizin = os.path.join(self.tmp, "tek")
        p = yaz(os.path.join(dizin, "a.txt"), b"tek")
        kasa.kilitle(p, self.k)
        kasa.gecici_ac(p + kasa.UZANTI, self.k)
        kasa.kurtar(dizin)
        self.assertEqual(len(self.sakli_adlar(dizin)), 1)
        os.rename(p, os.path.join(self.tmp, "baska.txt"))
        kasa.kurtar(dizin)
        self.assertEqual(os.listdir(dizin), ["a.txt.kilit"])
        self.assertEqual(oku(kasa.kilidi_ac(p + kasa.UZANTI, self.k)), b"tek")


class DosyaTestleri(GeciciOrtam):
    def test_parca_siniri_ve_bos_dosya(self):
        for boyut in (0, 1, PARCA, PARCA + 1):
            with self.subTest(boyut=boyut):
                dizin = os.path.join(self.tmp, str(boyut))
                p = yaz(os.path.join(dizin, "foto.png"), os.urandom(boyut))
                tarih_ver(p, 2020)
                once = agac(dizin)
                kasa.kilitle(p, self.k)
                self.assertEqual(os.listdir(dizin), ["foto.png.kilit"])
                with self.assertRaises(KilitHatasi):
                    kasa.kilitle(p + kasa.UZANTI, self.k)
                self.assertEqual(kasa.kilidi_ac(p + kasa.UZANTI, self.k), p)
                self.assertEqual(agac(dizin), once)

    def test_yeniden_sifreleme_icerigi_korur(self):
        x = self.ornek_klasor()
        once = agac(x)
        kasa.kilitle(x, self.k)
        yeni = AnaAnahtar.uret("yepyeni-sifre")
        kasa.yeniden_sifrele(self.kasasi(x), self.k, yeni)
        with self.assertRaises(YanlisSifre):
            kasa.kilidi_ac(self.kasasi(x), self.k)
        kasa.kilidi_ac(self.kasasi(x), yeni)
        self.assertEqual(agac(x), once)

    def test_denetim_bozulmayi_bulur(self):
        p = yaz(os.path.join(self.tmp, "a.bin"), os.urandom(3 * PARCA))
        kasa.kilitle(p, self.k)
        k = p + kasa.UZANTI
        oranlar = []
        kasa.denetle(k, self.k, oranlar.append)
        self.assertAlmostEqual(oranlar[-1], 1, delta=0.01)
        ham = bytearray(oku(k))
        ham[-1] ^= 1
        yaz(k, bytes(ham))
        with self.assertRaises(KilitHatasi):
            kasa.denetle(k, self.k)

    def test_v1_kasasi_acilir(self):
        x = os.path.join(self.tmp, "eski")
        os.mkdir(x)
        shutil.copyfile(ornek("v1_klasor.kilit"), self.kasasi(x))
        with self.assertRaises(YanlisSifre):
            kasa.eski_anahtar(self.kasasi(x), "yanlis")
        kasa.kilidi_ac(self.kasasi(x), kasa.eski_anahtar(self.kasasi(x), "ornek-sifre"))
        self.assertEqual(icerik(x), {"a.txt": b"bag", "b.txt": b"bag", "alt klasör": None,
                                     os.path.join("alt klasör", "boş"): None,
                                     os.path.join("alt klasör", "not ğüşıöç.txt"): "v1 içeriği".encode()})

    def test_kasa_disina_yazan_yollar_reddedilir(self):
        for ad in ("icerik/../kacak.txt", "../kacak.txt", "icerik/C:/kacak.txt", "icerik/a\\..\\b", "icerik/"):
            with self.subTest(ad), self.assertRaises(KilitHatasi):
                kasa.Acma(self.tmp, self.k)._uye_yaz(None, tarfile.TarInfo(ad), self.tmp)


if __name__ == "__main__":
    unittest.main()
