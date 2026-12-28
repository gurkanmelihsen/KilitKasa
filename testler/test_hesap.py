import json
import os
from unittest import mock

from kilitaraci import hesap as hs, kasa
from kilitaraci.hatalar import KilitHatasi, YanlisSifre
from kilitaraci.hesap import AnahtarDeneyici, Hesap, KurtarmaDeneyici, SifreDeneyici
from kilitaraci.sifreleme import SCRYPT, AnaAnahtar, EskiBaslik, kurtarma_coz, kurtarma_metni, scrypt_turet

from .ortak import SIFRE, GeciciOrtam, oku, ornek, yaz

YENI = "bambaska-bir-cumle"
SORULAR = [("İlk evcil hayvanın?", "Karabaş"), ("Doğduğun mahalle?", "Işıklar Mah."), ("İlk öğretmenin?", "Ayşe Gül")]


def acar_mi(yol, sifre, hesap=None):
    try:
        anahtar = SifreDeneyici(sifre, hesap).anahtarlar(yol)[0]
    except YanlisSifre:
        return False
    kasa.denetle(yol, anahtar)
    return True


class HesapTestleri(GeciciOrtam):
    def setUp(self):
        super().setUp()
        self.hesap = Hesap()

    def kilitli_dosya(self, ana, ad="a.txt"):
        yol = yaz(os.path.join(self.tmp, "dosyalar", ad), b"icerik")
        kasa.kilitle(yol, ana)
        return yol + kasa.UZANTI

    def baska_bilgisayar(self):
        return mock.patch.dict(os.environ, KILITARACI_VERI=os.path.join(self.tmp, "_baska"))

    def test_kurma_ve_acma(self):
        self.assertFalse(self.hesap.var_mi())
        ana = self.hesap.olustur(SIFRE)
        self.assertEqual(self.hesap.ac(SIFRE).ham, ana.ham)
        with self.assertRaises(YanlisSifre):
            self.hesap.ac("yanlis-sifre")
        ham = oku(self.hesap.yol)
        self.assertNotIn(SIFRE.encode(), ham)
        self.assertNotIn(ana.ham.hex().encode(), ham)
        self.assertNotIn(repr(ana.ham), repr(ana))

    def test_sifre_degisince_icerik_yeniden_yazilmaz(self):
        ana = self.hesap.olustur(SIFRE)
        yol = self.kilitli_dosya(ana)
        once, tarih = oku(yol), os.stat(yol).st_mtime_ns
        yeni = self.hesap.sifre_degistir(ana, YENI)
        self.assertTrue(kasa.yuvalari_yenile(yol, yeni.yuvalar))
        self.assertFalse(kasa.yuvalari_yenile(yol, yeni.yuvalar))
        sonra = oku(yol)
        self.assertEqual((len(once), once[-200:], tarih), (len(sonra), sonra[-200:], os.stat(yol).st_mtime_ns))
        self.assertTrue(acar_mi(yol, YENI))
        self.assertFalse(acar_mi(yol, SIFRE))
        with self.baska_bilgisayar():
            self.assertTrue(acar_mi(yol, YENI))
            self.assertFalse(acar_mi(yol, SIFRE))

    def test_guncellenmemis_kasa_yeni_sifreyle_de_acilir(self):
        ana = self.hesap.olustur(SIFRE)
        yol = self.kilitli_dosya(ana)
        self.hesap.sifre_degistir(ana, YENI)
        self.assertTrue(acar_mi(yol, YENI))
        self.assertTrue(acar_mi(yol, SIFRE))

    def test_oge_acikken_sifre_degisirse_yeni_sifreyle_kilitlenir(self):
        eski = self.hesap.olustur(SIFRE)
        self.hesap.sifre_degistir(eski, YENI)
        yol = self.kilitli_dosya(self.hesap.guncel(eski))
        self.assertTrue(acar_mi(yol, YENI))
        self.assertFalse(acar_mi(yol, SIFRE))

    def test_yuva_yazimi_yarida_kesilirse_kasa_acilir(self):
        ana = self.hesap.olustur(SIFRE)
        yeni = ana.sifre_degistir(YENI)
        for kesilen in range(3):
            with self.subTest(kesilen=kesilen):
                yol = self.kilitli_dosya(ana, f"{kesilen}.txt")
                saglam = oku(yol)
                kayitlar = []
                with mock.patch.object(kasa, "_diske_indir", lambda f: (f.flush(), kayitlar.append(oku(yol)))):
                    kasa.yuvalari_yenile(yol, yeni.yuvalar)
                durum = [saglam, *kayitlar][kesilen]
                fark = next((i for i, (a, b) in enumerate(zip(durum, kayitlar[-1])) if a != b), 60)
                yaz(yol, durum[:fark + 40] + os.urandom(20) + durum[fark + 60:] if kesilen < 2 else durum)
                with self.baska_bilgisayar():
                    self.assertTrue(acar_mi(yol, SIFRE) or acar_mi(yol, YENI))

    def test_kurtarma_anahtari(self):
        ana = self.hesap.olustur(SIFRE)
        self.assertFalse(self.hesap.kurtarma_var_mi())
        with self.assertRaises(YanlisSifre):
            self.hesap.kurtarmayla_ac(kurtarma_metni(bytes(15)))
        ana, metin = self.hesap.kurtarma_uret(ana)
        self.assertRegex(metin, r"^([0-9A-Z]{5}-){4}[0-9A-Z]{5}$")
        self.assertNotIn(metin.encode(), oku(self.hesap.yol))
        self.assertEqual(self.hesap.kurtarmayla_ac(metin.lower().replace("-", " ")).ham, ana.ham)
        yol = self.kilitli_dosya(ana)
        yeni = self.hesap.sifre_degistir(self.hesap.kurtarmayla_ac(metin), YENI)
        self.assertEqual(self.hesap.ac(YENI).ham, ana.ham)
        self.assertEqual(self.hesap.kurtarmayla_ac(metin).ham, yeni.ham)
        with self.baska_bilgisayar():
            self.assertFalse(Hesap().var_mi())
            kasa.denetle(yol, KurtarmaDeneyici(metin).anahtarlar(yol)[0])

    def test_kurtarma_metni_yazim_hatasini_yakalar(self):
        for ham in (bytes(15), b"\xff" * 15, bytes(range(15))):
            metin = kurtarma_metni(ham)
            self.assertEqual(kurtarma_coz(metin.replace("0", "o").replace("1", "l")), ham)
            for sira in (0, 7, 28):
                bozuk = metin[:sira] + ("A" if metin[sira] != "A" else "B") + metin[sira + 1:]
                with self.subTest(bozuk), self.assertRaises(YanlisSifre):
                    kurtarma_coz(bozuk)
        with self.assertRaises(YanlisSifre):
            kurtarma_coz("KISA")

    def test_guvenlik_sorulari(self):
        ana, metin = self.hesap.kurtarma_uret(self.hesap.olustur(SIFRE))
        ana = self.hesap.sorulari_kur(ana, SORULAR)
        self.assertEqual(self.hesap.sorular(), [soru for soru, _ in SORULAR])
        ham = oku(self.hesap.yol).lower()
        self.assertNotIn("karabas".encode(), ham)
        self.assertEqual(self.hesap.sorularla_ac([" karabas ", "ISIKLAR mah", "ayşegül"]).ham, ana.ham)
        with self.assertRaises(YanlisSifre):
            self.hesap.sorularla_ac(["karabaş", "ışıklar", "ayşegül"])
        self.hesap.sifre_degistir(self.hesap.sorularla_ac([c for _, c in SORULAR]), YENI)
        self.assertEqual(self.hesap.sorularla_ac([c for _, c in SORULAR]).ham, ana.ham)
        self.assertEqual(self.hesap.kurtarmayla_ac(metin).ham, ana.ham)
        self.hesap.sorulari_kaldir()
        self.assertEqual(self.hesap.sorular(), [])
        self.assertTrue(self.hesap.dogru_mu(YENI))

    def test_sorular_kasaya_yazilmaz_ve_hesaba_baglidir(self):
        ana = self.hesap.olustur(SIFRE)
        once = len(oku(self.kilitli_dosya(ana, "1.txt")))
        ana = self.hesap.sorulari_kur(ana, SORULAR)
        self.assertEqual(len(oku(self.kilitli_dosya(ana, "2.txt"))), once)
        with mock.patch.object(hs.win, "hesaptan_coz", side_effect=OSError), self.assertRaisesRegex(KilitHatasi, "Windows"):
            self.hesap.sorularla_ac([c for _, c in SORULAR])

    def test_zayif_sorular_reddedilir(self):
        ana = self.hesap.olustur(SIFRE)
        for sorular in (SORULAR[:2], [SORULAR[0]] * 3, [*SORULAR[:2], ("Kısa?", "a!")],
                        [*SORULAR[:2], ("Aynı cevap?", "KARABAŞ")]):
            with self.subTest(sorular), self.assertRaises(KilitHatasi):
                self.hesap.sorulari_kur(ana, sorular)

    def test_sifirlama_eskisini_silmez(self):
        yol = self.kilitli_dosya(self.hesap.olustur(SIFRE))
        self.hesap.olustur(YENI)
        self.assertFalse(self.hesap.dogru_mu(SIFRE))
        self.assertTrue(self.hesap.dogru_mu(YENI))
        self.assertEqual(len([ad for ad in os.listdir(os.path.dirname(self.hesap.yol)) if ".eski-" in ad]), 1)
        self.assertTrue(acar_mi(yol, SIFRE))
        self.assertFalse(acar_mi(yol, YENI))

    def test_surum1_kaydi_ilk_giriste_gecer_ve_eski_arac_okuyabilir(self):
        tuz = os.urandom(16)
        yaz(self.hesap.yol, json.dumps({"surum": 1, "tuz": tuz.hex(), "params": [10, 8, 1],
                                        "dogrulayici": Hesap._ozet(scrypt_turet(SIFRE, tuz, (10, 8, 1)))}).encode())
        self.assertIsNone(self.hesap.yuvalar())
        self.assertFalse(self.hesap.dogru_mu("yanlis-sifre"))
        ana = self.hesap.ac(SIFRE)
        self.assertEqual(self.hesap.ac(SIFRE).ham, ana.ham)
        for sifre in (SIFRE, YENI):
            kayit = json.loads(oku(self.hesap.yol))
            anahtar = scrypt_turet(sifre, bytes.fromhex(kayit["tuz"]), tuple(kayit["params"]))
            self.assertEqual(Hesap._ozet(anahtar), kayit["dogrulayici"])
            self.hesap.sifre_degistir(ana, YENI)

    def test_bozuk_kayit_sessizce_sifirlanmaz(self):
        for ham in (b"{bozuk", b"[]", b'{"dogrulayici": 1}', b'{"dogrulayici": "x", "yuvalar": "zz", "kimlik": "00"}'):
            with self.subTest(ham), self.assertRaises(KilitHatasi):
                yaz(self.hesap.yol, ham)
                self.assertTrue(self.hesap.var_mi())
                self.hesap.dogru_mu("x")
            self.assertIsNone(self.hesap.yuvalar())
            self.assertEqual(oku(self.hesap.yol), ham)

    def test_surum1_kasasi_ana_anahtara_gecer(self):
        yol = os.path.join(self.tmp, "eski", kasa.KASA_ADI)
        yaz(yol, oku(ornek("v1_klasor.kilit")))
        ana = self.hesap.olustur("ornek-sifre")
        acan, kilitleyen = SifreDeneyici("ornek-sifre").anahtarlar(yol)
        self.assertEqual(kilitleyen.ham, ana.ham)
        kasa.yeniden_sifrele(yol, acan, kilitleyen)
        self.assertNotIsInstance(kasa.baslik_oku(yol), EskiBaslik)
        self.assertTrue(acar_mi(yol, "ornek-sifre"))
        yaz(yol, oku(ornek("v1_klasor.kilit")))
        self.hesap.olustur(YENI)
        self.assertNotEqual(SifreDeneyici("ornek-sifre").anahtarlar(yol)[1].kimlik, self.hesap.yuvalar().kimlik)

    def test_toplu_acmada_scrypt_bir_kez_calisir(self):
        ana = self.hesap.olustur(SIFRE)
        kasalar = [self.kilitli_dosya(ana, f"{i}.txt") for i in range(5)]
        with mock.patch.object(hs, "scrypt_turet", side_effect=scrypt_turet) as sayac:
            deneyici = SifreDeneyici(SIFRE)
            for yol in kasalar:
                deneyici.anahtarlar(yol)
        self.assertEqual(sayac.call_count, 1)
        with self.assertRaises(YanlisSifre):
            AnahtarDeneyici(AnaAnahtar.uret(SIFRE)).anahtarlar(kasalar[0])

    def test_gercek_scrypt_parametreleri(self):
        self.durdur_hizli_scrypt()
        self.assertEqual(self.hesap.olustur(SIFRE).yuvalar.sifre_tuzu[1], (17, 8, 1))
        self.assertTrue(self.hesap.dogru_mu(SIFRE))
        self.assertEqual(SCRYPT, (17, 8, 1))
