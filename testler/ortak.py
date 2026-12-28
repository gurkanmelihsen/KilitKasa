"""Testlerin ortak zemini: her test geçici klasörde, kullanıcı verisinden yalıtılmış çalışır."""
import os
import stat
import tempfile
import time
import unittest
from unittest import mock

from kilitaraci import dil, kasa, windows as win
from kilitaraci.sifreleme import AnaAnahtar

HIZLI = (10, 8, 1)
SIFRE = "deneme-sifre"

# Testler Türkçe metinlere bakar; Windows'un dili başka olan bilgisayarda da geçmeliler.
dil.sec("tr")


def yaz(yol, veri=b"veri"):
    os.makedirs(os.path.dirname(win.uzun_yol(yol)), exist_ok=True)
    with open(win.uzun_yol(yol), "wb") as f:
        f.write(veri)
    return yol


def oku(yol):
    with open(win.uzun_yol(yol), "rb") as f:
        return f.read()


def ornek(ad):
    return os.path.join(os.path.dirname(__file__), "ornekler", ad)


def icerik(kok):
    return {ad: kayit[0] for ad, kayit in agac(kok).items()}


def agac(kok):
    """İçerik, tarih ve özelliklerin karşılaştırılabilir özeti."""
    sonuc = {}
    for dizin, klasorler, dosyalar in os.walk(kok):
        for ad in klasorler + dosyalar:
            yol = os.path.join(dizin, ad)
            st = os.stat(yol)
            sonuc[os.path.relpath(yol, kok)] = (oku(yol) if os.path.isfile(yol) else None, st.st_birthtime_ns,
                                                st.st_mtime_ns, st.st_file_attributes & 0x7)
    return sonuc


def tarih_ver(yol, yil):
    ns = int(time.mktime((yil, 3, 14, 10, 30, 0, 0, 0, -1))) * 10 ** 9
    win.zaman_yaz(yol, ns, ns + 10 ** 9, ns + 2 * 10 ** 9)


class GeciciOrtam(unittest.TestCase):
    def setUp(self):
        dil.sec("tr")
        self.tmp = tempfile.mkdtemp(prefix="kilit_test_")
        self.addCleanup(self._temizle)
        self._scrypt = [mock.patch("kilitaraci.sifreleme.SCRYPT", HIZLI), mock.patch("kilitaraci.hesap.SORU_SCRYPT", HIZLI)]
        for yama in (mock.patch.dict(os.environ, KILITARACI_VERI=os.path.join(self.tmp, "_veri")),
                     mock.patch.object(kasa, "yasak_mi", lambda yol: None), *self._scrypt):
            yama.start()
            self.addCleanup(yama.stop)
        self.k = AnaAnahtar.uret(SIFRE)

    def durdur_hizli_scrypt(self):
        for yama in self._scrypt:
            yama.stop()

    def _temizle(self):
        self.assertEqual(win.sil(win.uzun_yol(self.tmp)), [])

    def ornek_klasor(self):
        x = os.path.join(self.tmp, "Ekran Görüntüleri", "x")
        yollar = [yaz(os.path.join(x, "görüntü 1.png"), b"\x89PNG" + os.urandom(2_500_000)),
                  yaz(os.path.join(x, "alt klasör", "not ğüşıöç.txt"), b"gizli not"),
                  yaz(os.path.join(x, "salt_okunur.txt")), yaz(os.path.join(x, "gizli.txt"))]
        os.makedirs(os.path.join(x, "alt klasör", "boş"))
        for yol in yollar + [os.path.join(x, "alt klasör", "boş"), os.path.join(x, "alt klasör")]:
            tarih_ver(yol, 2019)
        win.ozellik_yaz(yollar[2], win.SALT_OKUNUR)
        win.ozellik_yaz(yollar[3], win.GIZLI)
        tarih_ver(x, 2018)
        return x

    @staticmethod
    def kasasi(klasor):
        return os.path.join(klasor, kasa.KASA_ADI)
