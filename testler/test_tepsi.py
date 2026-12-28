"""Kapanışı, Windows'un gönderdiği iletileri simgenin gizli penceresine göndererek taklit eder; simge gösterilmez."""
import ctypes
import os
import threading
import time
from ctypes import wintypes
from unittest import mock

from kilitaraci import kasa
from kilitaraci.arayuz import tepsi as tp
from kilitaraci.depo import Ayarlar, KasaKaydi
from kilitaraci.hesap import Hesap
from kilitaraci.nobetci import Nobetci

from .ortak import SIFRE, GeciciOrtam, yaz

SORU, SON = 0x0011, 0x0016
_u32 = ctypes.WinDLL("user32")
_u32.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t, wintypes.UINT,
                                     wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
_u32.ShutdownBlockReasonQuery.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]


class KapanisTestleri(GeciciOrtam):
    def setUp(self):
        super().setUp()
        self.neden, self.kilitle = "1 açık öğe kilitleniyor.", mock.Mock()
        self.tepsi = tp.Tepsi("", lambda ad: None, lambda: self.neden, lambda: self.kilitle())
        self.addCleanup(self.tepsi.kapat)

    def gonder(self, mesaj, w=0, sure_ms=10_000):
        """İletinin cevabı; süre içinde cevap gelmezse None."""
        cevap, bekleyemezse_don = ctypes.c_size_t(), 0x2
        geldi = _u32.SendMessageTimeoutW(self.tepsi.tutamac, mesaj, w, 0, bekleyemezse_don, sure_ms, ctypes.byref(cevap))
        return cevap.value if geldi else None

    def gosterilen(self):
        metin, boy = ctypes.create_unicode_buffer(256), wintypes.DWORD(256)
        return metin.value if _u32.ShutdownBlockReasonQuery(self.tepsi.tutamac, metin, ctypes.byref(boy)) else ""

    def test_once_neden_gosterilir_sonra_kilitlenir(self):
        self.assertEqual(self.gonder(SORU), 1)
        self.kilitle.assert_not_called()
        self.assertEqual(self.gosterilen(), self.neden)
        self.assertEqual(self.gonder(SON, 1), 0)
        self.kilitle.assert_called_once_with()
        self.assertEqual(self.gosterilen(), "")

    def test_vazgecilen_kapanis_kilitlemez(self):
        self.gonder(SORU)
        self.gonder(SON, 0)
        self.kilitle.assert_not_called()
        self.assertEqual(self.gosterilen(), "")

    def test_kilitlenecek_oge_yoksa_kapanis_bekletilmez(self):
        self.neden = ""
        self.assertEqual(self.gonder(SORU), 1)
        self.assertEqual(self.gosterilen(), "")

    def test_hata_kapanisi_engellemez(self):
        self.neden = 55
        self.kilitle.side_effect = OSError
        self.assertEqual((self.gonder(SORU), self.gonder(SON, 1)), (1, 0))

    def test_oge_kilitlenmeden_cevap_donmez(self):
        hesap, kayit = Hesap(), KasaKaydi()
        nobetci = Nobetci(hesap, kayit, Ayarlar(), lambda *_: None)
        self.addCleanup(nobetci.durdur)
        dosya = yaz(os.path.join(self.tmp, "a.txt"))
        nobetci.ekle(dosya, hesap.olustur(SIFRE))
        gercek, birak = kasa.kilitle, threading.Event()

        def yavas(*a):
            birak.wait(5)
            return gercek(*a)
        self.kilitle.side_effect = nobetci.bitene_kadar_kilitle
        with mock.patch.object(kasa, "kilitle", yavas):
            self.gonder(SORU)
            self.assertIsNone(self.gonder(SON, 1, sure_ms=300))
            birak.set()
            bitis = time.monotonic() + 5
            while self.gosterilen():
                self.assertLess(time.monotonic(), bitis)
                time.sleep(0.01)
        self.assertEqual(kayit.mevcut(), ([dosya + kasa.UZANTI], []))
