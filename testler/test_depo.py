import os

from kilitaraci.depo import Ayarlar, KasaKaydi
from kilitaraci.yasaklar import uygulama_klasoru, yasak_mi

from .ortak import GeciciOrtam, yaz


class DepoTestleri(GeciciOrtam):
    def test_bozuk_ayar_varsayilana_doner(self):
        ayarlar = Ayarlar()
        for ham in (b"{bozuk", b"[]", b'{"otomatik_dk": "metin"}'):
            yaz(ayarlar.yol, ham)
            self.assertEqual(ayarlar.oku(), Ayarlar.varsayilan)
        ayarlar.yaz("otomatik_dk", 15)
        self.assertEqual(ayarlar.oku()["otomatik_dk"], 15)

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

    def test_yasak_yerler(self):
        profil = os.environ["USERPROFILE"]
        for yol in ("C:\\", os.environ["SystemRoot"], os.path.join(os.environ["ProgramFiles"], "x"), profil,
                    os.path.join(profil, "AppData", "Local"), uygulama_klasoru(), os.path.dirname(uygulama_klasoru())):
            with self.subTest(yol):
                self.assertTrue(yasak_mi(yol))
        self.assertIsNone(yasak_mi(os.path.join(profil, "Pictures", "Screenshots", "x")))
