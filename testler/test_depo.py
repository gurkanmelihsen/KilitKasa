import os
from unittest import mock

from kilitkasa import depo
from kilitkasa.depo import Ayarlar, KasaKaydi
from kilitkasa.yasaklar import uygulama_klasoru, yasak_mi

from .ortak import GeciciOrtam, oku, yaz


class DepoTestleri(GeciciOrtam):
    def test_bozuk_ayar_varsayilana_doner(self):
        ayarlar = Ayarlar()
        for ham in (b"{bozuk", b"[]", b'{"otomatik_dk": "metin"}'):
            yaz(ayarlar.yol, ham)
            self.assertEqual(ayarlar.oku(), Ayarlar.varsayilan)
        ayarlar.yaz("otomatik_dk", 15)
        self.assertEqual(ayarlar.oku()["otomatik_dk"], 15)

    def test_eski_addaki_veri_yeni_ada_tasinir(self):
        eski, yeni = (os.path.join(self.tmp, ad) for ad in ("KilitAraci", "KilitKasa"))
        with mock.patch.dict(os.environ, APPDATA=self.tmp):
            depo.eski_veriyi_tasi()
            del os.environ["KILITKASA_VERI"]
            self.assertEqual(depo.veri_klasoru(), yeni)
            yaz(os.path.join(eski, "ana_sifre.json"), b"sifre")
            self.assertEqual(depo.veri_klasoru(), eski)
            with mock.patch.object(depo.win, "sabirla", side_effect=PermissionError):
                depo.eski_veriyi_tasi()
            self.assertEqual(depo.veri_klasoru(), eski)
            depo.eski_veriyi_tasi()
            self.assertEqual((depo.veri_klasoru(), os.path.exists(eski)), (yeni, False))
            yaz(os.path.join(eski, "ana_sifre.json"), b"baska")
            depo.eski_veriyi_tasi()
            self.assertEqual(oku(os.path.join(yeni, "ana_sifre.json")), b"sifre")
            self.assertTrue(os.path.exists(eski))

    def test_kasa_kaydi_dongusu(self):
        kayit = KasaKaydi()
        hedef = yaz(os.path.join(self.tmp, "a.txt"))
        kasa = yaz(os.path.join(self.tmp, "a.txt.kilit"))
        kayit.kilitlendi(hedef, kasa)
        kayit.kilitlendi(hedef, kasa.upper())
        self.assertEqual(len(kayit.oku()["kilitli"]), 1)
        kayit.acildi(kasa, hedef, kalici=False)
        self.assertEqual(kayit.mevcut(), ([], [hedef]))
        kayit.acigi_unut(hedef)
        self.assertEqual(kayit.mevcut(), ([], []))

    def test_kilitlenme_zamani(self):
        kayit = KasaKaydi()
        hedef, kasa = (os.path.join(self.tmp, ad) for ad in ("a.txt", "a.txt.kilit"))
        self.assertEqual(kayit.kilitlenme_zamanlari(), {})
        with mock.patch.object(depo.time, "time", return_value=1903.7):
            kayit.kilitlendi(hedef, kasa)
        kayit.ekle([kasa])
        self.assertEqual(kayit.kilitlenme_zamanlari(), {os.path.normcase(kasa): 1903})
        kayit.kilitlendi(hedef, kasa, zamani_belli=False)
        self.assertEqual(kayit.kilitlenme_zamanlari(), {})
        for birak in (lambda: kayit.unut(kasa), lambda: kayit.acildi(kasa, hedef, kalici=True)):
            kayit.kilitlendi(hedef, kasa)
            birak()
            self.assertEqual(kayit.oku()["zamanlar"], {})
        kayit.guncelle(lambda veri: veri["zamanlar"].update({os.path.normcase(kasa): "bozuk"}))
        self.assertEqual(kayit.kilitlenme_zamanlari(), {})

    def test_yasak_yerler(self):
        profil = os.environ["USERPROFILE"]
        for yol in ("C:\\", os.environ["SystemRoot"], os.path.join(os.environ["ProgramFiles"], "x"), profil,
                    os.path.join(profil, "AppData", "Local"), uygulama_klasoru(), os.path.dirname(uygulama_klasoru())):
            with self.subTest(yol):
                self.assertTrue(yasak_mi(yol))
        self.assertIsNone(yasak_mi(os.path.join(profil, "Pictures", "Screenshots", "x")))
