"""Çevirilerin eksiksiz olduğunu ve seçilen dilin her yere yansıdığını denetler."""
import ast
import os
import string
import unittest
from unittest import mock

import kilitkasa
from kilitkasa import dil, kabuk, uygulama
from kilitkasa.depo import Ayarlar
from kilitkasa.hatalar import KilitHatasi
from kilitkasa.ingilizce import METINLER

from .ortak import GeciciOrtam

KAYNAK = os.path.dirname(kilitkasa.__file__)
CEVIRENLER = {"cevir", "isaret", "KilitHatasi", "YanlisSifre", "Kullanimda", "Degisti", "Iptal"}
TURKCE_HARFLER = set("çğıöşüÇĞİÖŞÜ")
# Diskteki ad, dilin kendi adı ve şifre tahmininde kullanılan kalıplar çevrilmez.
CEVRILMEYENLER = {"'yı kaldır", "KİLİTLİ.kilit", "Türkçe", "şifre", "[a-zçğıöşü]", "[A-ZÇĞİÖŞÜ]", "İ", "ı", "*●• "}


def _moduller():
    for dizin, _, adlar in os.walk(KAYNAK):
        for ad in adlar:
            if ad.endswith(".py") and ad != "ingilizce.py":
                with open(os.path.join(dizin, ad), encoding="utf-8") as f:
                    yield ad, ast.parse(f.read())


def _cevrilenler(agac):
    """Çeviriden geçen metin düğümleri."""
    for dugum in ast.walk(agac):
        if isinstance(dugum, ast.Call) and isinstance(dugum.func, ast.Name) and dugum.func.id in CEVIRENLER and dugum.args:
            yield dugum.args[0]


def _yerler(metin):
    return {ad for _, ad, _, _ in string.Formatter().parse(metin) if ad}


class CeviriTestleri(unittest.TestCase):
    def test_her_metnin_ingilizcesi_var(self):
        kullanilan = {d.value for _, agac in _moduller() for d in _cevrilenler(agac) if isinstance(d, ast.Constant)}
        self.assertEqual(sorted(kullanilan - set(METINLER)), [])
        self.assertEqual(sorted(set(METINLER) - kullanilan), [])

    def test_cevrilmeden_yazilmis_metin_yok(self):
        for ad, agac in _moduller():
            haric = {id(d) for d in _cevrilenler(agac)}
            haric |= {id(d.body[0].value) for d in ast.walk(agac) if isinstance(d, (ast.Module, ast.ClassDef, ast.FunctionDef))
                      and d.body and isinstance(d.body[0], ast.Expr)}
            haric |= {id(d.value) for sinif in ast.walk(agac) if isinstance(sinif, ast.ClassDef) and sinif.name == "Kullanim"
                      for d in sinif.body if isinstance(d, ast.Assign)}
            for d in ast.walk(agac):
                if isinstance(d, ast.Constant) and isinstance(d.value, str) and id(d) not in haric:
                    with self.subTest(dosya=ad, satir=d.lineno, metin=d.value):
                        self.assertTrue(d.value in CEVRILMEYENLER or d.value in METINLER or not TURKCE_HARFLER & set(d.value))

    def test_dil_secilmeden_once_cevrilen_metin_yok(self):
        """Modül ve sınıf düzeyi ile varsayılan argümanlar içe aktarılırken çalışır; o an dil henüz belli değildir."""
        for ad, agac in _moduller():
            islevler = [d for d in ast.walk(agac) if isinstance(d, (ast.FunctionDef, ast.Lambda))]
            govdede = {id(alt) for f in islevler for g in (f.body if isinstance(f.body, list) else [f.body]) for alt in ast.walk(g)}
            varsayilan = {id(alt) for f in islevler for v in (*f.args.defaults, *f.args.kw_defaults) if v for alt in ast.walk(v)}
            for d in ast.walk(agac):
                if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == "cevir":
                    with self.subTest(dosya=ad, satir=d.lineno):
                        self.assertTrue(id(d) in govdede and id(d) not in varsayilan)

    def test_degerler_iki_dilde_ayni_yerlere_konur(self):
        for turkce, ingilizce in METINLER.items():
            for karsilik in ingilizce if isinstance(ingilizce, tuple) else (ingilizce,):
                with self.subTest(turkce):
                    self.assertEqual(_yerler(karsilik), _yerler(turkce))
                    self.assertFalse(TURKCE_HARFLER & set(karsilik))
            if isinstance(ingilizce, tuple):
                self.assertIn("adet", _yerler(turkce))


class DilSecimiTestleri(GeciciOrtam):
    def setUp(self):
        super().setUp()
        self.addCleanup(dil.sec, "tr")

    def test_cogul_ve_deger(self):
        dil.sec("en")
        self.assertEqual([dil.cevir("{adet} öğe", adet=n) for n in (1, 3)], ["1 item", "3 items"])
        dil.sec("tr")
        self.assertEqual([dil.cevir("{adet} öğe", adet=n) for n in (1, 3)], ["1 öğe", "3 öğe"])

    def test_bilinmeyen_metin_ve_suslu_parantez_bozulmaz(self):
        dil.sec("en")
        self.assertEqual(dil.cevir(r"C:\{a}\b"), r"C:\{a}\b")
        self.assertEqual(str(KilitHatasi("Bulunamadı:\n{yol}", yol=r"C:\{a}")), "Not found:\nC:\\{a}")

    def test_hata_gosterildigi_andaki_dilde_yazilir(self):
        hata = KilitHatasi("Kasa bozuk.")
        self.assertEqual(str(hata), "Kasa bozuk.")
        dil.sec("en")
        self.assertEqual(str(hata), "The vault is damaged.")

    def test_secilmemisse_windows_dili(self):
        for windows_dili, beklenen in ((0x41F, "tr"), (0x409, "en"), (0x407, "en")):
            with mock.patch("ctypes.windll.kernel32.GetUserDefaultUILanguage", return_value=windows_dili, create=True):
                for ayar in ("", "bozuk"):
                    dil.sec(ayar)
                    self.assertEqual(dil.secili(), beklenen)

    def test_program_kayitli_dille_baslar(self):
        Ayarlar().yaz("dil", "en")
        with mock.patch.object(uygulama, "_calistir"):
            uygulama.main([])
        self.assertEqual(dil.secili(), "en")

    def test_sag_tik_menusu_secili_dilde_kurulur(self):
        etiketler = {}
        dil.sec("en")
        with mock.patch.object(kabuk, "_yaz", lambda yol, degerler: etiketler.update({yol: degerler.get("MUIVerb")})), \
                mock.patch.object(kabuk.win, "kabuga_bildir"):
            kabuk.SagTikMenusu().kur()
        self.assertEqual({e for e in etiketler.values() if e}, {"Encrypt", "Lock / Unlock", "Open", "Remove lock"})
