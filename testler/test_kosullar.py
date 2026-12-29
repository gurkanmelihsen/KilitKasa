"""Koşullar ve gizlilik metni onaylanmadan program kullanılamaz; onaylandıktan sonra yeniden sorulmaz."""
from unittest import mock

from kilitkasa import dil
from kilitkasa.arayuz import ayarlar, tema as t
from kilitkasa.arayuz.kosullar import KOSUL_SURUMU, METINLER, metni_oku

from .test_arayuz import ArayuzOrtami

KABUL = "Kabul et ve devam et"


class KosulTestleri(ArayuzOrtami):
    def setUp(self):
        super().setUp()
        self.merkez.ayarlar.yaz("kosul_surumu", KOSUL_SURUMU - 1)

    def _dugme(self, metin):
        sira = [self.pencere]
        while sira:
            w = sira.pop()
            if isinstance(w, t.ctk.CTkButton) and w.cget("text") == metin:
                return w
            sira += w.winfo_children()
        return None

    def _onayla(self):
        self._isaretle()
        self.bas("Sıradaki metne geç")
        self._isaretle()
        self.bas(KABUL)

    def _isaretle(self):
        self._kutu().toggle()

    def _kutu(self):
        kutu, = [w for w in self.pencere._govde._alan.ic.winfo_children() if isinstance(w, t.ctk.CTkCheckBox)]
        return kutu

    def test_metinler_iki_dilde_ayni_bolumlere_sahip(self):
        self.addCleanup(dil.sec, "tr")
        for ad in METINLER.values():
            turler = []
            for kod in ("tr", "en"):
                dil.sec(kod)
                parcalar = metni_oku(ad)
                self.assertTrue(all(yazi.strip() and "\n" not in yazi for _, yazi in parcalar))
                turler.append([tur for tur, _ in parcalar])
            self.assertEqual(turler[0], turler[1])
            self.assertGreater(turler[0].count("baslik"), 5)

    def test_iki_onay_da_verilmeden_gecilmez_ve_bir_kez_sorulur(self):
        self.ac(None)
        self.assertEqual(self.pencere.title(), "Koşullar ve gizlilik - KilitKasa")
        self.gorunur("Garanti verilmez")
        self.assertIsNone(self._dugme("Geri") if self.pencere._ayar_dugmesi.winfo_manager() else None)
        self.bas(KABUL)
        self.gorunur("Garanti verilmez")
        self._isaretle()
        self.assertIsNone(self._dugme(KABUL))
        self.bas("Sıradaki metne geç")
        self.gorunur("İnternete ne gider?")
        self.bas(KABUL)
        self.assertEqual(self.pencere._sayfa, "kosullar")
        self._isaretle()
        self.pencere._govde.goster("kosullar")
        self.assertTrue(self._kutu().get())
        self._isaretle()
        self.bas(KABUL)
        self.assertEqual(self.pencere._sayfa, "kosullar")
        self._isaretle()
        self.bas(KABUL)
        self.gorunur("burası kullanım kılavuzu")
        self.bas("Kılavuzu geç")
        self.gorunur("üç adım")
        self.ac(None)
        self.gorunur("üç adım")

    def test_kilavuz_bitirilmeden_kapatilirsa_yeniden_gelir(self):
        self.ac(None)
        self._onayla()
        self.gorunur("burası kullanım kılavuzu")
        self.ac(None)
        self.gorunur("burası kullanım kılavuzu")

    def test_kutu_metnin_sonunda_ve_ilk_bakista_gorunmez(self):
        self.ac(None)
        self.pencere.goster()
        for ad in METINLER.values():
            self.pencere._govde.goster(ad)
            t.kok().update()
            alan, kutu = self.pencere._govde._alan, self._kutu()
            self.assertIs(alan.ic.pack_slaves()[-1], kutu)
            alt = alan.winfo_rooty() + alan.winfo_height()
            self.assertGreater(kutu.winfo_rooty(), alt)
            alan.git(9e9)
            t.kok().update()
            self.assertLess(kutu.winfo_rooty() + kutu.winfo_height(), alt)

    def test_onaydan_once_internete_cikilmaz(self):
        self.merkez.surum_denetimi.ayarla(True)
        with mock.patch.object(self.merkez.surum_denetimi, "denetle") as denetle:
            self.ac(None)
            denetle.assert_not_called()
            self._onayla()
            self.dondur()
            denetle.assert_called_once()

    def test_onay_bekleyen_istek_sonra_acilir(self):
        self.ac("klasor", self.x)
        self.assertIs(self.pencere, self.merkez.ana_pencere)
        ana = self.pencere
        self._onayla()
        self.gorunur("burası kullanım kılavuzu")
        self.assertEqual(t.kok().pencereler(), [ana])
        self.bas("Kılavuzu geç")
        self.assertFalse(ana.yasiyor_mu())
        self.pencere, = t.kok().pencereler()
        self.dondur()
        self.gorunur("Ana şifreni belirle")

    def test_kabul_etmeyince_kapanir_ve_istek_unutulur(self):
        self.ac("klasor", self.x)
        self.bas("Kabul etmiyorum, çık")
        self.assertEqual(t.kok().pencereler(), [])
        self.assertTrue(self.merkez.onay_gerekli_mi())
        self.ac(None)
        self._onayla()
        self.bas("Kılavuzu geç")
        self.assertEqual(t.kok().pencereler(), [self.pencere])

    def test_acik_oge_varken_araya_girmez(self):
        self.merkez.kayit.acildi("yok", self.x, kalici=False)
        self.ac(None)
        self.assertNotEqual(self.pencere._sayfa, "kosullar")
        self.merkez.kayit.acigi_unut(self.x)
        self.assertIs(self.merkez.istek("klasor", [self.x]), self.pencere)
        self.gorunur("Kullanım koşulları")

    def test_onaylamadan_da_kaldirilabilir(self):
        self.pencere = self.merkez.istek("programi-kaldir")
        self.assertIsNot(self.pencere, self.merkez.ana_pencere)
        self.dondur()

    def test_ayarlardan_yeniden_okunur(self):
        self.merkez.ayarlar.yaz("kosul_surumu", KOSUL_SURUMU)
        self.ac(None)
        self.pencere.sayfa_ac("ayarlar")
        self.bas("Oku")
        self.gorunur("Garanti verilmez")
        self.assertIsNone(self._dugme(KABUL))
        self.assertFalse(self.pencere._govde.onaylar)
        self.bas("Geri")
        self.assertEqual(self.pencere._sayfa, "ayarlar")
        with mock.patch.object(ayarlar, "bildirimi_ac") as bildir:
            self.pencere._govde.yenile()
            self.bas("Yaz…")
        bildir.assert_called_once()
        with mock.patch.object(ayarlar.os.path, "exists", return_value=True), mock.patch.object(ayarlar.os, "startfile") as ac:
            self.pencere._govde.yenile()
            self.bas("Lisanslar")
        self.assertTrue(ac.call_args.args[0].endswith("LISANSLAR.txt"))
