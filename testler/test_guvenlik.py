"""Bulunan açıkların ve veri kaybı yollarının geri gelmediğini denetler."""
import json
import msvcrt
import os
import shutil
import subprocess
import sys
from unittest import mock

from kilitaraci import kasa, uygulama, windows as win, yedek
from kilitaraci.arayuz import islem
from kilitaraci.depo import Ayarlar, KasaKaydi
from kilitaraci.hatalar import Degisti, KilitHatasi, Kullanimda
from kilitaraci.hesap import Hesap, KurtarmaDeneyici, SifreDeneyici
from kilitaraci.kilitleme import Kilitleyici
from kilitaraci.sifreleme import AnaAnahtar, Yuvalar

from .ortak import SIFRE, GeciciOrtam, icerik, oku, yaz

SALDIRGAN = "saldirganin-sifresi"
INDIRILDI = b"[ZoneTransfer]\r\nZoneId=3\r\n"


class AnahtarTaklidiTestleri(GeciciOrtam):
    """Kimlik her kasanın başında açıkta durur; onu kopyalayan kasa hesabın yerine geçememeli."""

    def setUp(self):
        super().setUp()
        self.hesap = Hesap()
        self.ana = self.hesap.olustur(SIFRE)
        bos = Yuvalar(self.ana.kimlik, bytes(len(self.ana.yuvalar.sifre)))
        self.sahte, self.kurtarma = AnaAnahtar(os.urandom(32), bos).sifre_degistir(SALDIRGAN).kurtarma_uret()
        self.yol = yaz(os.path.join(self.tmp, "fatura.txt"))
        kasa.kilitle(self.yol, self.sahte)
        self.kasa = self.yol + kasa.UZANTI

    def test_taklit_kasa_acilmaz(self):
        for deneyici in (SifreDeneyici(SALDIRGAN), KurtarmaDeneyici(self.kurtarma)):
            with self.assertRaisesRegex(KilitHatasi, "taklit"):
                deneyici.anahtarlar(self.kasa)

    def test_taklit_anahtar_hesabin_yuvalarini_almaz(self):
        self.assertFalse(self.hesap.benim_mi(self.sahte))
        self.assertIs(self.hesap.guncel(self.sahte), self.sahte)

    def test_damgasiz_eski_kayit_ilk_giriste_damgalanir(self):
        kayit = json.loads(oku(self.hesap.yol))
        damga = kayit.pop("damga")
        for giris in (lambda: self.hesap.ac(SIFRE), self._kasa_ac):
            yaz(self.hesap.yol, json.dumps(kayit).encode())
            giris()
            self.assertEqual(json.loads(oku(self.hesap.yol))["damga"], damga)

    def _kasa_ac(self):
        yol = yaz(os.path.join(self.tmp, "benim.txt"))
        kasa.kilitle(yol, self.ana)
        SifreDeneyici(SIFRE).anahtarlar(yol + kasa.UZANTI)


class YabanciKasaTestleri(GeciciOrtam):
    def test_asiri_bellek_isteyen_kasa_reddedilir(self):
        for params in ((22, 32, 1), (17, 8, 16)):
            yuva = bytes(params) + self.k.yuvalar.sifre[3:]
            with self.assertRaises(KilitHatasi):
                Yuvalar(self.k.kimlik, yuva).sifre_tuzu
        self.assertTrue(self.k.yuvalar.sifre_tuzu)

    def test_kendiliginden_calistirilacak_turler(self):
        for ad in ("a.exe", "a.HTA", "a.msi", "a.reg", "a.jar", "a.iso", "a.msix", "a.lnk", "a.hta."):
            self.assertTrue(islem.calistirilir_mi(ad), ad)
        for ad in ("a.txt", "a.pdf", "a.docx", "a.png", "a.mp4", "adsiz"):
            self.assertFalse(islem.calistirilir_mi(ad), ad)

    def test_calisilan_klasordeki_sahte_explorer_calismaz(self):
        sahte = os.path.join(self.tmp, "explorer.exe")
        shutil.copy(os.path.join(os.environ["SystemRoot"], "System32", "where.exe"), sahte)
        hedef = yaz(os.path.join(self.tmp, "kurulum.exe"))
        with mock.patch.object(islem.subprocess, "Popen") as popen:
            islem.hedefi_goster(hedef)
        program = popen.call_args.args[0].split('"')[1]
        self.assertTrue(os.path.isabs(program) and os.path.exists(program))

    def test_program_dosyanin_klasorunde_beklemez(self):
        kod = ("import os, sys; from unittest import mock; from kilitaraci import uygulama; "
               "from kilitaraci.arayuz import merkez; merkez.Merkez = mock.Mock(); "
               "uygulama._arayuzu_calistir(None, []); print(os.getcwd() == os.path.expanduser('~'))")
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cikti = subprocess.run([sys.executable, "-B", "-c", kod], cwd=self.tmp, env=dict(os.environ, PYTHONPATH=kok),
                               capture_output=True, text=True, timeout=30)
        self.assertEqual(cikti.stdout.strip(), "True", cikti.stderr)


class EkAkisTestleri(GeciciOrtam):
    """NTFS ek akışları: kullanıcının verisi olabilir, indirilme işareti de burada durur."""

    def test_ek_akislar_ve_tarih_geri_gelir(self):
        x = self.ornek_klasor()
        dosya, alt = os.path.join(x, "gizli.txt"), os.path.join(x, "alt klasör")
        yaz(dosya + ":Zone.Identifier", INDIRILDI)
        yaz(alt + ":not ğü", b"klasorun notu")
        tarih = os.stat(dosya).st_mtime_ns
        kasa.kilitle(x, self.k)
        kasa.kilidi_ac(self.kasasi(x), self.k)
        self.assertEqual((oku(dosya + ":Zone.Identifier"), oku(alt + ":not ğü")), (INDIRILDI, b"klasorun notu"))
        self.assertEqual(os.stat(dosya).st_mtime_ns, tarih)
        self.assertEqual(win.ek_akislar(win.uzun_yol(os.path.join(x, "görüntü 1.png"))), {})

    def test_indirilen_kasanin_isareti_iceri_gecer(self):
        x = self.ornek_klasor()
        kasa.kilitle(x, self.k)
        yaz(self.kasasi(x) + ":Zone.Identifier", INDIRILDI)
        kasa.kilidi_ac(self.kasasi(x), self.k)
        self.assertEqual(oku(os.path.join(x, "alt klasör", "not ğüşıöç.txt") + ":Zone.Identifier"), INDIRILDI)

    def test_buyuk_akis_sessizce_kaybolmaz(self):
        dosya = yaz(os.path.join(self.tmp, "a.txt"), b"icerik")
        yaz(dosya + ":buyuk", bytes(kasa.AKIS_SINIRI + 1))
        with self.assertRaisesRegex(KilitHatasi, "buyuk"):
            kasa.kilitle(dosya, self.k)
        self.assertEqual((oku(dosya), sorted(os.listdir(self.tmp))), (b"icerik", ["a.txt"]))

    def test_akis_adi_disari_yazamaz(self):
        for ad in ("", "..\\kacak", "a:b"):
            with self.assertRaises(KilitHatasi):
                kasa._akislari_yaz(os.path.join(self.tmp, "a.txt"), {ad: ""})


class DiskDurumuTestleri(GeciciOrtam):
    def test_degisimi_damgalamayan_diskte_hizli_kilit_yok(self):
        dosya = yaz(os.path.join(self.tmp, "a.txt"), b"AAAA")
        self.assertTrue(win.degisimi_damgalar_mi(win.uzun_yol(self.tmp)))
        with mock.patch.object(win, "degisimi_damgalar_mi", lambda _: False), \
                mock.patch.object(win, "degisim_damgasi", lambda _: 0):
            kasa.kilitle(dosya, self.k)
            _, saklanan = kasa.gecici_ac(dosya + kasa.UZANTI, self.k)
            st = os.stat(dosya)
            yaz(dosya, b"BBBB")
            os.utime(dosya, ns=(st.st_atime_ns, st.st_mtime_ns))
            kasa.kilitle(dosya, self.k, saklanan=saklanan)
        self.assertEqual(os.listdir(self.tmp), ["a.txt.kilit"])
        self.assertEqual(oku(kasa.kilidi_ac(dosya + kasa.UZANTI, self.k)), b"BBBB")

    def test_disaridaki_sabit_bag_bildirilir(self):
        x = os.path.join(self.tmp, "x")
        dosya, disarida = yaz(os.path.join(x, "a.txt")), os.path.join(self.tmp, "aynı dosya.txt")
        os.link(dosya, os.path.join(x, "içerideki.txt"))
        self.assertEqual(kasa.kilitle(x, self.k), [])
        kasa.kilidi_ac(self.kasasi(x), self.k)
        os.link(dosya, disarida)
        with mock.patch.object(win, "sabit_baglar", lambda yol: [os.path.realpath(win.kisa_yol(yol)), disarida]):
            self.assertEqual(kasa.kilitle(x, self.k), [disarida])
        self.assertIn(disarida, islem.sifresiz_kalanlar([disarida]))

    def test_yeri_bilinmeyen_sabit_bag_da_bildirilir(self):
        dosya = yaz(os.path.join(self.tmp, "x", "a.txt"))
        os.link(dosya, os.path.join(self.tmp, "eş.txt"))
        with mock.patch.object(win, "sabit_baglar", lambda _: []):
            (uyari,) = kasa.kilitle(dosya, self.k)
        self.assertIn("a.txt", uyari)

    def test_hazirlanmis_yarim_is_baska_klasore_dokunamaz(self):
        kurban = yaz(os.path.join(self.tmp, "a", "kurban.txt"))
        kasa.kilitle(kurban, self.k)
        kurban += kasa.UZANTI
        iyi = {"kasa": kurban, "baslik": kasa.baslik_oku(kurban).ham.hex(), "tur": "dosya", "kok": None}
        for sira, kayit in enumerate((iyi, {**iyi, "kasa": r"..\a\kurban.txt.kilit"}, {"tur": 1}, [], {**iyi, "kok": [1]})):
            dizin = os.path.join(self.tmp, f"b{sira}")
            hedef = yaz(os.path.join(dizin, "b.txt"))
            sahne = os.path.join(dizin, ".kilit-ac-12345678")
            yaz(os.path.join(sahne, "icerik", "z.txt"))
            yaz(os.path.join(sahne, kasa.TAMAM_ADI), json.dumps(kayit).encode())
            kasa.kilitle(hedef, self.k)
            self.assertTrue(os.path.exists(kurban))
            self.assertTrue(os.path.exists(hedef + kasa.UZANTI))


class YarimIsTestleri(GeciciOrtam):
    """Bilgisayar işlem ortasında kapanınca kalan iş bir sonraki açılışta tamamlanır ve liste gerçeği gösterir."""

    def setUp(self):
        super().setUp()
        self.kayit = KasaKaydi()
        self.kilitleyici = Kilitleyici(Hesap(), self.kayit, Ayarlar())
        self.dosya = yaz(os.path.join(self.tmp, "d", "a.txt"), b"icerik")
        self.kilitleyici.kilitle(self.dosya, self.k)
        self.kasa = self.dosya + kasa.UZANTI

    def test_yarim_acilis_tamamlanip_acik_gorunur(self):
        with mock.patch.object(kasa, "_yerlestir", side_effect=SystemExit), mock.patch.object(win, "sil", lambda _: []), \
                self.assertRaises(SystemExit):
            kasa.gecici_ac(self.kasa, self.k)
        self.assertEqual(len(os.listdir(os.path.dirname(self.dosya))), 2)
        self.kilitleyici.yarim_kalanlari_topla()
        self.assertEqual(self.kayit.mevcut(), ([], [self.dosya]))
        self.assertEqual(oku(self.dosya), b"icerik")

    def test_yarim_kilitleme_kilitli_gorunur(self):
        kasa.gecici_ac(self.kasa, self.k)
        self.kayit.acildi(self.kasa, self.dosya, kalici=False)
        kasa.kilitle(self.dosya, self.k)
        self.kilitleyici.yarim_kalanlari_topla()
        self.assertEqual(self.kayit.mevcut(), ([self.kasa], []))

    def test_saglam_durum_degismez(self):
        acik = os.path.join(self.tmp, "x")
        yaz(os.path.join(acik, "b.txt"))
        self.kayit.acildi("yok", acik, kalici=False)
        self.kayit.ekle([r"Q:\takili-degil\a.kilit"])
        once = self.kayit.oku()
        self.kilitleyici.yarim_kalanlari_topla()
        self.assertEqual(self.kayit.oku(), once)


class KayipYoluTestleri(GeciciOrtam):
    """Dosyanın sessizce yok olabildiği durumlar."""

    def setUp(self):
        super().setUp()
        self.dizin = os.path.join(self.tmp, "d")
        self.dosya = yaz(os.path.join(self.dizin, "a.txt"), b"yeni surum")
        self.kasa = self.dosya + kasa.UZANTI

    def _yazmaya_ac(self):
        """Dosyayı silinmesine de izin vererek açar; Java, Rust ve Git Bash programları böyle yapar."""
        yazma_hakki, var_olani_ac = 0x40000000, 3
        tutamac = win._k32.CreateFileW(self.dosya, yazma_hakki, 7, None, var_olani_ac, 0, None)
        return os.fdopen(msvcrt.open_osfhandle(tutamac, 0), "wb")

    def _yarida_kes(self, adim):
        """Belirtilen hedefe taşıma anında süreç ölmüş gibi durur; arkasını toplayan adımlar da çalışmaz."""
        gercek = os.rename

        def tasi(eski, yeni):
            if adim(yeni):
                raise SystemExit
            gercek(eski, yeni)
        return mock.patch.multiple(kasa.os, rename=tasi), mock.patch.object(win, "sil", lambda _: []), \
            mock.patch.object(kasa.Kilitleme, "_geri_al", lambda *_: None), self.assertRaises(SystemExit)

    def _kilitlemeyi_yarida_kes(self):
        a, b, c, d = self._yarida_kes(lambda yeni: yeni.endswith("a.txt" + kasa.UZANTI))
        with a, b, c, d:
            kasa.kilitle(self.dosya, self.k)
        self.assertFalse(os.path.exists(self.dosya))

    def test_hala_yazan_program_varken_kilitlenmez(self):
        with mock.patch.object(win.time, "sleep"), self._yazmaya_ac() as f:
            with self.assertRaises(Kullanimda):
                kasa.kilitle(self.dosya, self.k)
            f.write(b"sonradan yazilan")
        self.assertEqual(icerik(self.dizin), {"a.txt": b"sonradan yazilan"})
        kasa.kilitle(self.dosya, self.k)
        self.assertEqual(os.listdir(self.dizin), ["a.txt" + kasa.UZANTI])

    def test_kilitlenirken_gelen_kasa_ezilmez(self):
        gercek = kasa.Kilitleme._degismedi_mi

        def araya_gir(*a):
            gercek(*a)
            yaz(self.kasa, b"baskasinin kasasi")
        with mock.patch.object(kasa.Kilitleme, "_degismedi_mi", staticmethod(araya_gir)), self.assertRaises(Degisti):
            kasa.kilitle(self.dosya, self.k)
        self.assertEqual(icerik(self.dizin), {"a.txt": b"yeni surum", "a.txt.kilit": b"baskasinin kasasi"})

    def test_kesintiden_sonra_elle_konan_yedek_orijinali_sildirmez(self):
        self._kilitlemeyi_yarida_kes()
        yaz(self.kasa, b"eski yedek")
        kasa.kurtar(self.dizin)
        self.assertEqual(icerik(self.dizin), {"a.txt": b"yeni surum", "a.txt.kilit": b"eski yedek"})

    def test_kesintiden_sonra_silinen_dosyanin_kasasi_korunur(self):
        kasa.kilitle(self.dosya, self.k)
        a, b, c, d = self._yarida_kes(lambda yeni: ".kilit-sakla-" in yeni)
        with a, b, c, d:
            kasa.gecici_ac(self.kasa, self.k)
        os.remove(self.dosya)
        kasa.kurtar(self.dizin)
        self.assertEqual(os.listdir(self.dizin), ["a.txt" + kasa.UZANTI])
        self.assertEqual(oku(kasa.kilidi_ac(self.kasa, self.k)), b"yeni surum")

    def test_kapanista_kesilen_kilitleme_oturum_acilisinda_toplanir(self):
        KasaKaydi().acildi(self.kasa, self.dosya, kalici=False)
        self._kilitlemeyi_yarida_kes()
        with mock.patch.object(uygulama, "_arayuzu_calistir") as arayuz:
            self.assertEqual(uygulama.main(["hatirlat"]), 0)
        arayuz.assert_called_once()
        self.assertEqual(icerik(self.dizin), {"a.txt": b"yeni surum"})


class YedekTestleri(GeciciOrtam):
    def test_bastan_sifrelenince_eski_anahtarli_yedek_kalmaz(self):
        ayarlar, klasor = Ayarlar(), os.path.join(self.tmp, "yedekler")
        ayarlar.yaz("yedek_klasoru", klasor)
        dosyalar = [yaz(os.path.join(self.tmp, "d", ad)) + kasa.UZANTI for ad in ("a.txt", "b.txt")]
        for yol in dosyalar:
            kasa.kilitle(yol.removesuffix(kasa.UZANTI), self.k)
            self.assertIsNone(yedek.yedekle(yol, ayarlar))
            self.assertIsNone(yedek.yedekle(yol, ayarlar))
        self.assertEqual(len(os.listdir(klasor)), 4)
        kasa.yeniden_sifrele(dosyalar[0], self.k, AnaAnahtar.uret("yepyeni-sifre"))
        self.assertIsNone(yedek.eskisini_birakma(dosyalar[0], ayarlar))
        kalan = yedek.anahtari_tasiyanlar(self.k.kimlik, ayarlar)
        self.assertEqual((len(kalan), {ad[0] for ad in kalan}), (2, {"b"}))
