"""Yeni sürüm denetimi: kapalıyken ağa çıkmaz, bozuk yanıtta sessiz kalır, bulduğunu gösterir."""
import io
import json
import time
import urllib.error
from unittest import mock

from kilitaraci import SURUM, surum_denetimi as sd
from kilitaraci.arayuz import ana, ayarlar

from .test_arayuz import ArayuzOrtami

AG = "urllib.request.urlopen"


def yanit(veri):
    return io.BytesIO(veri if isinstance(veri, bytes) else json.dumps(veri).encode())


class SurumDenetimiTestleri(ArayuzOrtami):
    def setUp(self):
        super().setUp()
        self.denetim = self.merkez.surum_denetimi

    def _ana_pencere(self, sayfa="kasalar"):
        self.ac(None)
        self.pencere.sayfa_ac(sayfa)
        self.dondur()

    def test_kapaliyken_aga_cikilmaz(self):
        with mock.patch(AG) as ag:
            self._ana_pencere()
            self.denetim.denetle()
            self.denetim.ayarla(True)
            self.denetim.ayarla(False)
            self.denetim.denetle()
        ag.assert_not_called()

    def test_acikken_gunde_bir_sorar_ve_kapatinca_unutur(self):
        self.denetim.ayarla(True)
        with mock.patch(AG, side_effect=lambda *a, **k: yanit({"tag_name": "v99.0.0"})) as ag:
            self.denetim.denetle()
            self.denetim.denetle()
            self.assertEqual((ag.call_count, self.denetim.yeni_surum()), (1, "99.0.0"))
            self.merkez.ayarlar.yaz("son_denetim", int(time.time()) - 90000)
            self.denetim.denetle()
            self.assertEqual(ag.call_count, 2)
        istek = ag.call_args.args[0]
        self.assertEqual((istek.full_url, istek.data, istek.get_header("User-agent")), (sd._ADRES, None, "KilitAraci"))
        self.denetim.ayarla(False)
        self.assertEqual(self.denetim.yeni_surum(), "")

    def test_sorarken_kapatilirsa_sonuc_yazilmaz(self):
        self.denetim.ayarla(True)

        def kapat(*_, **__):
            self.denetim.ayarla(False)
            return yanit({"tag_name": "v99.0.0"})
        with mock.patch(AG, side_effect=kapat):
            self.denetim.denetle()
        self.assertEqual(self.merkez.ayarlar.oku()["yeni_surum"], "")

    def test_ayni_eski_ya_da_bozuk_surum_haber_verilmez(self):
        for veri in ({"tag_name": "v" + SURUM}, {"tag_name": "v1.0.0"}, {"tag_name": "v9.9"}, {"tag_name": "https://kotu.ornek"},
                     {"tag_name": 99}, {}, [], b"<html>", b"\xff\xfe\x00"):
            with self.subTest(veri), mock.patch(AG, return_value=yanit(veri)):
                self.denetim.ayarla(True)
                self.denetim.denetle()
                self.assertEqual(self.denetim.yeni_surum(), "")

    def test_baglanti_yoksa_sessizce_gecer_ve_yeniden_dener(self):
        self.denetim.ayarla(True)
        for hata in (urllib.error.URLError("yok"), TimeoutError(), ConnectionResetError()):
            with self.subTest(hata), mock.patch(AG, side_effect=hata):
                self.denetim.denetle()
                self.assertTrue(self.denetim.zamani_mi())

    def test_ayardan_acilinca_ana_pencerede_haber_verilir(self):
        with mock.patch(AG, side_effect=lambda *a, **k: yanit({"tag_name": "v99.0.0"})), \
                mock.patch.object(ayarlar, "sayfayi_ac") as ayardan, mock.patch.object(ana, "sayfayi_ac") as anadan:
            self._ana_pencere("ayarlar")
            self.gorunur("Yeni sürümleri otomatik denetle")
            self.bas("Sayfayı aç")
            ayardan.assert_called_once()
            self.pencere._govde._surum_denetimi_degisti(True)
            self.bekle(lambda: self.pencere.yeni_surum)
            self.pencere.sayfa_ac("kasalar")
            self.gorunur("Yeni sürüm hazır: 99.0.0")
            self.bas("İndirme sayfası")
            anadan.assert_called_once()
            self.pencere._govde.yenile()
            self.denetim.ayarla(False)
            self.pencere.surumu_denetle()
            self.pencere._govde.yenile()
        self.assertNotIn("Yeni sürüm hazır", self.metinler())
